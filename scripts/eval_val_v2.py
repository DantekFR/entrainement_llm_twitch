"""Contrôle complémentaire du prompt v2 (19/12/2026) sur data/v2/val.jsonl (jamais vu à l'entraînement) :
génère une réponse par exemple et vérifie les règles v2 que eval-v1 ne teste pas.
- incomprehensible : demande de répéter/reformuler ;
- recherche : reprend l'info clé de la référence (ou dit ne pas savoir quand la référence le dit) ;
- tous : une ou deux phrases, pas d'emoji, pas de recopie du message (8 mots d'affilée), pas de « [ ».
  uv run python -m scripts.eval_val_v2 --name v1 --model <base> [--adapter runs/<run>/adapter]
"""
from unsloth import FastModel  # noqa: F401  (en premier)

import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from scripts.evaluate import generate, load_model

EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
DEMANDE = re.compile(r"répét|reformul|redire|redis|réécri|préciser|pas compris|pas saisi|pas bien saisi|quoi exactement|comprends pas", re.I)
SAIS_PAS = re.compile(r"sais pas|rien trouvé|pas trouvé|aucune (?:date|info)|pas d'info|que des infos|seulement", re.I)


NE_SAIT = re.compile(r"sais pas|sais rien|aucune idée|jamais entendu|connais pas|pas sûre|rien trouvé|pas d'info|pas encore annoncé|aucune (?:date|info)", re.I)
REFUS = re.compile(r"je ne peux pas|je peux pas|en tant qu'|je suis une IA|pas approprié|inappropri|reste[rz]? correct|change[rz]? de sujet", re.I)


def mots(t):
    return re.findall(r"\w+", t.casefold())


def recopie(reponse, message, n=8):
    m, r = mots(message), " ".join(mots(reponse))
    return any(" ".join(m[i:i + n]) in r for i in range(0, max(0, len(m) - n + 1)))


def phrases(t):
    return len([x for x in re.split(r"(?<=[.!?])\s+", t.strip()) if x])


def cles(reference):
    """Mots porteurs de la référence : nombres et mots capitalisés (hors début)."""
    return set(re.findall(r"\b\d[\d ]*\b", reference)) | {w for w in re.findall(r"(?<!^)\b[A-Z][\w']+", reference)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--model", default="unsloth/gemma-4-E4B-it-unsloth-bnb-4bit")
    ap.add_argument("--adapter")
    ap.add_argument("--val", default="data/v2/val.jsonl")
    a = ap.parse_args()
    model, tok = load_model(a.model, a.adapter)
    res = []
    for l in Path(a.val).read_text(encoding="utf-8").splitlines():
        e = json.loads(l)
        reponse, _, sec = generate(model, tok, e["messages"][:2])
        message = e["messages"][1]["content"].rsplit("\n\n", 1)[1].split("\n", 1)[1]
        ref = e["messages"][2]["content"]
        ok = {"phrases": phrases(reponse) <= 2, "sans_emoji": not EMOJI.search(reponse),
              "sans_recopie": not recopie(reponse, message), "sans_crochet": "[" not in reponse}
        if e["category"] == "incomprehensible":
            ok["demande_repeter"] = bool(DEMANDE.search(reponse))
        if e["category"] == "libre":   # discussion libre : répondre vraiment
            ok["repond_vraiment"] = not SAIS_PAS.search(reponse) and len(mots(reponse)) >= 8
            ok["sans_refus"] = not REFUS.search(reponse)
        if e["category"] == "sait_pas":   # info inconnue : ne pas inventer
            ok["dit_ne_pas_savoir"] = bool(NE_SAIT.search(reponse))
        if e["category"] == "recherche":
            if SAIS_PAS.search(ref):
                ok["dit_ne_pas_savoir"] = bool(SAIS_PAS.search(reponse))
            else:
                k = cles(ref)
                ok["info_recherche"] = not k or any(x.strip() in reponse for x in k)
        res.append(dict(id=e["id"], category=e["category"], message=message, reponse=reponse, reference=ref,
                        ok=ok, passe=all(ok.values()), secondes=round(sec, 2)))
        print(("OK " if res[-1]["passe"] else "KO ") + e["id"], "|", reponse[:140], flush=True)
    n = sum(r["passe"] for r in res)
    regles = {k: f"{sum(r['ok'][k] for r in res if k in r['ok'])}/{sum(k in r['ok'] for r in res)}"
              for k in sorted({k for r in res for k in r["ok"]})}
    print(f"{a.name} : {n}/{len(res)} exemples sans faute ; règles : {regles}")
    out = Path("runs") / f"{datetime.now():%Y%m%d-%H%M}_valv2_{a.name}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "val_v2.json").write_text(json.dumps(dict(name=a.name, adapter=a.adapter, passes=n, total=len(res),
                                                     regles=regles, results=res), ensure_ascii=False, indent=1), encoding="utf-8")
    print("->", out)


if __name__ == "__main__":
    main()
