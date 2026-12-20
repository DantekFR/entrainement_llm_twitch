"""Assemble le dataset v2 (19/12/2026) : seed + corrections du live (data/live/, privées) + exemples écrits pour les
règles v2 (data/v2/extra.jsonl), tout au format prompt v2.

- conversion v1 -> v2 sans perte (scripts/convert_v1_v2.py) ;
- règle v2 « sinon, dis que tu ne sais pas » : réponses reformulées (scripts/reformulations_v2.py) ;
- règle v2 « emotes : seulement celles de la chaîne, une au plus » : emojis retirés des réponses, 2e emote retirée ;
- validation : la val du seed + 2 exemples de chaque nouvelle catégorie ;
- garde-fou : aucun message de l'éval (eval/cases.jsonl) dans le dataset.
Sortie : data/v2/train.jsonl, data/v2/val.jsonl (ignorés par git : ils contiennent le vrai chat).
  uv run python -m scripts.assemble_v2
"""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from convert_v1_v2 import convertir  # noqa: E402
from reformulations_v2 import REFORMULATIONS  # noqa: E402

ROOT = Path(__file__).parent.parent
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")


def lire(path):
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def emotes_chaine(system):
    bloc = system.split("[EMOTES DE LA CHAÎNE]\n")[-1].split("\n\n")[0]
    return re.findall(r"^- (\S+) :", bloc, re.M)


def nettoyer_reponse(reponse, emotes):
    r = EMOJI.sub("", reponse)
    vus = 0
    for mot in re.findall(r"\S+", r):
        if mot.strip(".,!?;:") in emotes:
            vus += 1
            if vus > 1:
                r = r.replace(" " + mot, "", 1)
    return " ".join(r.split()).strip()


def preparer(ex, deja_v2=False):
    m = ex["messages"] if deja_v2 else convertir(ex["messages"])
    a = nettoyer_reponse(REFORMULATIONS.get(ex["id"], m[2]["content"]), emotes_chaine(m[0]["content"]))
    out = {"id": ex["id"], "category": ex["category"], "messages": m[:2] + [{"role": "assistant", "content": a}]}
    return out, a != m[2]["content"]


def main():
    seed_train, seed_val = lire(ROOT / "data/seed/train.jsonl"), lire(ROOT / "data/seed/val.jsonl")
    live = [e for f in sorted((ROOT / "data/live").glob("*.jsonl")) for e in lire(f)]
    extra = lire(ROOT / "data/v2/extra.jsonl")
    retouches = 0
    train, val = [], []
    for liste, dest, v2 in ((seed_train, train, False), (live, train, False), (seed_val, val, False)):
        for e in liste:
            o, t = preparer(e, v2); retouches += t; dest.append(o)
    rng = random.Random(42)
    for cat in ("incomprehensible", "recherche"):   # 2 de chaque nouvelle règle en validation (contrôle eval_val_v2)
        g = [e for e in extra if e["category"] == cat and not e["id"].startswith("v2-incomp-b")]; rng.shuffle(g)
        val += [preparer(e, True)[0] for e in g[:2]]
    dans_val = {e["id"] for e in val}
    train += [preparer(e, True)[0] for e in extra if e["id"] not in dans_val]   # tout le reste de extra.jsonl
    ouvert = ROOT / "data/v1e/ouvert.jsonl"   # v1e : discussion ouverte (scripts/exemples_v1e.py)
    if ouvert.exists():
        train += [preparer(e, True)[0] for e in lire(ouvert)]
    ids = Counter(e["id"] for e in train + val)
    assert max(ids.values()) == 1, [i for i, n in ids.items() if n > 1]
    eval_msgs = {c["inputs"]["message"].strip().casefold() for c in lire(ROOT / "eval/cases.jsonl")}
    for e in train + val:
        msg = e["messages"][1]["content"].rsplit("\n\n", 1)[1].split("\n", 1)[1].strip().casefold()
        assert msg not in eval_msgs, f"fuite de l'éval : {e['id']}"
    rng.shuffle(train)
    sortie = ROOT / "data/v2"; sortie.mkdir(parents=True, exist_ok=True)
    for nom, l in (("train", train), ("val", val)):
        (sortie / f"{nom}.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in l) + "\n", encoding="utf-8")
    print(f"train {len(train)}, val {len(val)} ; réponses retouchées (emojis/emotes) : {retouches} ; dont live : {len(live)}")
    print("catégories train :", dict(Counter(e["category"] for e in train)))
    print("catégories val :", dict(Counter(e["category"] for e in val)))


if __name__ == "__main__":
    main()
