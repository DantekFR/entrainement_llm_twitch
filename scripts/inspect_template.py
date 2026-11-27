"""Affiche le rendu du chat template d'un modèle sur un exemple du dataset (sans GPU)."""

import argparse
import json

from transformers import AutoTokenizer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--dataset", default="data/seed/val.jsonl")
    args = parser.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    with open(args.dataset, encoding="utf-8") as f:
        messages = json.loads(f.readline())["messages"]

    prompt = tokenizer.apply_chat_template(messages[:2], tokenize=False, add_generation_prompt=True)
    full = tokenizer.apply_chat_template(messages, tokenize=False)
    answer = messages[2]["content"]

    print("=== Début du prompt (300 car.) ===")
    print(repr(prompt[:300]))
    print("\n=== Fin du prompt (200 car.) ===")
    print(repr(prompt[-200:]))
    print("\n=== Fin de la conversation complète (200 car.) ===")
    print(repr(full[-200:]))

    print("\nBOS :", repr(tokenizer.bos_token), "| EOS :", repr(tokenizer.eos_token))
    print("Système gardé à part :", "system" in prompt[:200] or messages[0]["content"][:30] in prompt[:300])
    print("Réflexion dans le prompt :", any(t in prompt for t in ("<think>", "<|think|>", "thought")))
    print("Prompt = préfixe exact de la conversation :", full.startswith(prompt))

    rest = full[len(prompt):] if full.startswith(prompt) else ""
    if rest.startswith(answer):
        print("Suffixe après la réponse :", repr(rest[len(answer):]))
    else:
        print("ATTENTION : la réponse ne suit pas directement le prompt :", repr(rest[:120]))


if __name__ == "__main__":
    main()