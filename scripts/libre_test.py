"""Test de discussion libre (20/12) : 8 questions jeux/dev/tech jamais vues à l'entraînement, sur des contextes de
la val. Le modèle doit répondre vraiment (pas « je ne sais pas »), en une ou deux phrases.
Sortie : data/v2/libre_test.jsonl (catégorie « libre », référence vide) pour scripts/eval_val_v2.py --val."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from exemples_v2 import remplacer_message  # noqa: E402

QUESTIONS = [
    "c'est quoi ton jeu de plateforme préféré ?",
    "pourquoi Tetris est aussi addictif ?",
    "tu conseilles quoi comme jeu narratif ?",
    "c'est quoi la différence entre Python et Rust en gros ?",
    "à quoi ça sert un compilateur ?",
    "c'est mieux de jouer à la manette ou au clavier souris ?",
    "pourquoi on dit que Dark Souls a inventé un genre ?",
    "tu connais une astuce pour mieux débugger ?",
]
rng = random.Random(2012)
val = [json.loads(l) for l in Path("data/v2/val.jsonl").read_text(encoding="utf-8").splitlines()]
bases = [e for e in val if e["category"] in ("bavardage", "live", "fait_present")]
out = []
for i, q in enumerate(QUESTIONS):
    b = rng.choice(bases)
    out.append({"id": f"libre-test-{i:02d}", "category": "libre", "messages": remplacer_message(b["messages"], q) + [
        {"role": "assistant", "content": ""}]})
Path("data/v2/libre_test.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in out) + "\n", encoding="utf-8")
print(len(out), "questions")
