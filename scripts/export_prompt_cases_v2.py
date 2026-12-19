"""Exporte les cas de parité du prompt v2 pour le bot (tests/fixtures/prompt_v2_cases.json du bot).

  python scripts/export_prompt_cases_v2.py <prompt_v1_cases.json du bot> <tokenizer.json> <sortie.json>

Reprend les entrées des cas v1 (mêmes situations), ajoute un long live (historique coupé par paquets), des réponses
récentes et un bloc [RECHERCHE], puis rend les messages avec apply_limits et le tokenizer de Ministral 3.
"""
import json
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from tokenizers import Tokenizer

sys.path.insert(0, str(Path(__file__).parent))
import prompt_format_v2 as p  # noqa: E402

source, tok_path, sortie = map(Path, sys.argv[1:4])
tok = Tokenizer.from_file(str(tok_path))
count = lambda t: len(tok.encode(t, add_special_tokens=False).ids)  # noqa: E731


def to_inputs(raw: dict) -> p.PromptInputs:
    raw = dict(raw)
    raw["now"] = datetime.fromisoformat(raw["now"])
    if raw.get("stream_start"):
        raw["stream_start"] = datetime.fromisoformat(raw["stream_start"])
    raw["profiles"] = [p.ViewerProfile(x["name"], x["status"], date.fromisoformat(x["followed_at"]),
                                       date.fromisoformat(x["last_seen"]) if x.get("last_seen") else None,
                                       x.get("summary", "")) for x in raw["profiles"]]
    for k in ("history", "replies"):
        raw[k] = [p.ChatMessage(m["author"], m["status"], m["text"], datetime.fromisoformat(m["sent_at"]))
                  for m in raw.get(k, [])]
    return p.PromptInputs(**raw)


cases = []
for c in json.loads(source.read_text(encoding="utf-8"))["cases"]:
    cases.append({"id": c["id"], "inputs": c["inputs"]})
base = dict(cases[0]["inputs"])
start = datetime.fromisoformat(base["now"]) - timedelta(hours=2)
long_hist = [{"author": f"viewer{i % 17}", "status": "follower", "text": f"message {i} : on parle du live et de Rust",
              "sent_at": (start + timedelta(seconds=20 * i)).isoformat()} for i in range(330)]
cases.append({"id": "v2_long_live", "inputs": {**base, "history": long_hist, "stream_start": start.isoformat()}})
cases.append({"id": "v2_reponses_recherche", "inputs": {**base, "replies": [
    {"author": base["bot_name"], "status": "bot", "text": f"@{base['author']} réponse {i}",
     "sent_at": base["now"]} for i in range(5)], "search": ["Baldur's Gate 3 est sorti en 2023 (Larian Studios)."] * 3}})
for c in cases:
    inp = p.apply_limits(to_inputs(c["inputs"]), count)
    c["messages"] = p.build_messages(inp)
commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                        cwd=Path(__file__).parent).stdout.strip()
sortie.write_text(json.dumps({"source": f"entrainement_llm_twitch@{commit}", "prompt_format": "v2", "cases": cases},
                             ensure_ascii=False, indent=1), encoding="utf-8")
print(len(cases), "cas ->", sortie)
