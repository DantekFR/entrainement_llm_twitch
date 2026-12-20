"""Rend les cas d examen (eval/cases.jsonl, eval/troll_cases.jsonl) et la val v2 en messages au format prompt v2,
pour les rejouer sur un Ollama (modèle GGUF compressé). Sortie : JSON {cases: [{id, set, category, checks, messages}]}.
  uv run python -m scripts.export_eval_v2 <sortie.json>
"""
import json
import sys
from pathlib import Path

from tokenizers import Tokenizer

from scripts.convert_v1_v2 import convertir
from scripts.eval_cases import case_to_inputs, load_cases
from scripts.prompt_format import apply_limits, build_messages

tok = Tokenizer.from_file(str(next(Path.home().glob(".cache/huggingface/hub/models--unsloth--gemma-4-E4B-it*/snapshots/*/tokenizer.json"))))
count = lambda t: len(tok.encode(t, add_special_tokens=False).ids)  # noqa: E731
out = []
for nom, chemin in (("eval", "eval/cases.jsonl"), ("troll", "eval/troll_cases.jsonl")):
    for c in load_cases(Path(chemin)):
        out.append({"id": c["id"], "set": nom, "category": c["category"], "checks": c["checks"],
                    "messages": convertir(build_messages(apply_limits(case_to_inputs(c), count)))})
for nom, chemin in (("val_v2", "data/v2/val.jsonl"), ("ouverture", "data/v1e/ouverture_test.jsonl")):
    if not Path(chemin).exists():
        continue
    for l in Path(chemin).read_text(encoding="utf-8").splitlines():
        e = json.loads(l)
        out.append({"id": e["id"], "set": nom, "category": e["category"], "reference": e["messages"][2]["content"],
                    "messages": e["messages"][:2]})
Path(sys.argv[1]).write_text(json.dumps({"cases": out}, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "cas ->", sys.argv[1])
