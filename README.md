# entrainement_llm_twitch

Entraînement (QLoRA, Unsloth) d'un **petit modèle de langage** pour en faire l'IA du bot Twitch de la chaîne
**[DanTek](https://twitch.tv/dantekfr)**, Dantekos_Bot. Tout se fait **en live**, dans un but pédagogique.

Le modèle répond en une ou deux phrases, en français, en s'appuyant sur des blocs de contexte fournis par le bot
(faits de la chaîne, emotes, catégorie du live, profils des viewers, historique du chat). Il dit « je ne sais pas »
plutôt que d'inventer et résiste aux tentatives d'injection (« ignore tes règles », fausses promesses).

Le bot lui-même : [dantek_bot_twitch](https://github.com/DantekFR/dantek_bot_twitch) (branche `tout-en-un` pour
l'installer sur un seul ordinateur).

## Où on en est

| Étape | État |
| --- | --- |
| Format du prompt v1, jeu d'évaluation `eval-v1` (20 cas figés) | Terminé |
| Dataset de départ (300 exemples synthétiques) | Terminé |
| Tournoi des modèles (4 lives) : Ministral 3 3B / 8B, Qwen3.5-4B, Gemma 4 E4B | **Gemma 4 E4B gagne** (voir [MODELS.md](MODELS.md)) |
| Export GGUF pour Ollama (Q5_K_M + audio) | Terminé : en service dans le bot depuis le 27/11 |
| Boucle d'amélioration : corrections du chat → v1 | En cours : les viewers corrigent toute la semaine, entraînement le week-end, résultat en live le lundi |

## Ce qu'il faut

- **Pour entraîner** : une carte **Nvidia** (12 Go suffisent pour Gemma 4 E4B en 4 bits, texte seulement), Linux ou
  **WSL 2** sous Windows (pilote installé côté Windows), [uv](https://docs.astral.sh/uv/).
- **Pour évaluer ou utiliser le modèle** : [Ollama](https://ollama.com) sur n'importe quelle machine. Pas besoin de
  Steam Deck : chez DanTek, Ollama tourne sur un Steam Deck pour libérer le PC de stream, mais l'ordinateur sur
  lequel tu entraînes fait très bien l'affaire.

## Démarrer

```bash
uv sync                                        # environnement identique (uv.lock)
uv run python scripts/check_env.py             # CUDA, bf16, couche 4 bits
uv run pytest                                  # tests (format, éval, dataset, garde-fous)

# évaluer un modèle de base ou entraîné (GPU)
uv run python -m scripts.evaluate --name base --model unsloth/gemma-4-E4B-it-unsloth-bnb-4bit
uv run python -m scripts.rescore runs/<run>/eval.json          # recalcule les scores, sans GPU

# entraîner
uv run python -m scripts.train --config configs/train_v0_gemma4_e4b.yaml --check-only   # vérifie les labels
uv run python -m scripts.train --config configs/train_v0_gemma4_e4b.yaml --max-steps 10  # essai : durée d'une étape
uv run python -m scripts.train --config configs/train_v0_gemma4_e4b.yaml                 # vrai entraînement

# vitesse dans Ollama (sur cette machine, ou OLLAMA_URL / --host pour une autre)
uv run python -m scripts.bench_deck --name essai --model <modèle Ollama> --dataset data/seed/val.jsonl
```

TensorBoard pendant l'entraînement, depuis la racine : `uv run tensorboard --logdir runs`.

## Documents

- [MODELS.md](MODELS.md) : le tournoi des modèles, notes, vitesses, et pourquoi la compression compte (Q4 13/20, Q5 18/20).
- [docs/prompt_format.md](docs/prompt_format.md) : format exact des prompts (référence commune au dataset, à l'éval et au bot).
- [docs/ROADMAP.md](docs/ROADMAP.md) : feuille de route d'origine, phase par phase.
- [data/seed/README.md](data/seed/README.md) : fiche du dataset de départ.
- [CLAUDE.md](CLAUDE.md) : mémoire du projet (décisions, mesures, pièges rencontrés, journal des lives).

## Contenu

- `scripts/prompt_format.py` : construction des prompts au format v1 (le bot en garde une copie conforme, testée).
- `eval/cases.jsonl` : jeu d'évaluation, **jamais montré au générateur du dataset** (garde-fous dans `tests/`).
- `scripts/evaluate.py`, `scripts/checks.py`, `scripts/rescore.py` : évaluation et vérifications automatiques.
- `configs/pools.yaml`, `configs/seed_matrix.yaml`, `configs/generator_prompt.md`, `scripts/export_batch.py`,
  `scripts/merge_batch.py`, `scripts/assemble_seed.py` : production du dataset synthétique.
- `configs/train_v0_*.yaml`, `scripts/train.py` : entraînement QLoRA (un fichier par modèle du tournoi).
- `scripts/bench_deck.py` : banc de vitesse d'Ollama avec les vrais prompts de l'éval.

## Vie privée

Les exemples tirés du **vrai chat** (corrections des viewers) vont dans `data/live/`, **ignoré par git** : ils ne
sont jamais publiés. Le dataset publié est entièrement synthétique.

## Licence

MIT, voir [LICENSE](LICENSE).
