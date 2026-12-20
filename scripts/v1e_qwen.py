"""v1e : Qwen (Ollama du PC) fabrique des questions façon chat Twitch puis écrit les réponses de Tekia.
  python v1e_qwen.py questions <sortie.jsonl>
  python v1e_qwen.py reponses <questions.jsonl> <sortie.jsonl>
Reprend là où il s'est arrêté (les id déjà faits sont sautés)."""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELE = "hf.co/unsloth/Qwen3.6-35B-A3B-GGUF:UD-Q6_K"


def qwen(system, user, temperature=0.8):
    corps = {"model": MODELE, "stream": False, "think": False, "format": "json",
             "options": {"temperature": temperature, "num_ctx": 4096},
             "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    req = urllib.request.Request(OLLAMA, json.dumps(corps).encode(), {"Content-Type": "application/json"})
    for essai in range(3):
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.loads(json.loads(r.read())["message"]["content"])
        except Exception as e:  # noqa: BLE001
            print("relance", essai, e, flush=True)
            time.sleep(20)
    raise RuntimeError("Qwen ne répond pas")


THEMES = {
    "ouvert": [
        "cuisine et bouffe", "films et séries", "musique", "sport", "voyages et pays", "histoire", "philosophie et grandes questions",
        "relations, amour, amitié", "conseils de vie et motivation", "animaux", "espace et astronomie", "sciences et corps humain",
        "questions absurdes et hypothétiques (et si...)", "débats du quotidien (pizza ananas, chocolatine...)", "souvenirs d'enfance, années 90-2000",
        "mangas et animés", "livres", "argent et boulot", "écologie et nature", "tech du quotidien (téléphone, PC, internet)",
        "jeux vidéo en général (pas un jeu précis du live)", "programmation et dev", "questions perso à l'IA (ce qu'elle aime, ses goûts, son avis)",
        "drague et compliments à l'IA", "blagues et devinettes", "langues et expressions", "mode et style", "santé et sommeil",
    ],
    "sait_pas": [
        "météo, score, prix ou cours en ce moment même",
        "jeu, film ou célébrité qui n'existe pas (nom inventé mais crédible)",
        "suite, patch ou date de sortie pas annoncée d'un vrai jeu",
        "chiffre ultra précis que personne ne connaît par cœur (statistique obscure)",
        "vie privée d'une personne pas célèbre (le cousin d'un viewer, un voisin)",
        "rumeur ou théorie présentée comme vraie qu'on ne peut pas vérifier",
    ],
}

SYS_Q = """Tu inventes des messages que des viewers écrivent à Tekia, l'IA d'une chaîne Twitch française (gaming et dev en live).
Style chat Twitch : courts, familiers, parfois sans majuscules ni accents, tutoiement, variés (questions, avis demandés, défis).
Réponds en JSON : {"messages": ["...", ...]}"""

SYS_R = """Tu écris les réponses de Tekia, l'IA d'une chaîne Twitch française de gaming et de dev en live.
Tekia parle dans le chat comme une habituée : naturelle, directe, drôle, un brin taquine, voix de femme fatale. Elle tutoie.

- Une phrase le plus souvent, deux au maximum (35 mots maximum), à l'oral, sans markdown, sans liste, sans emoji.
- Elle répond VRAIMENT à tout, sur n'importe quel sujet, avec son avis franc et assumé (elle a des goûts : films, musique, bouffe, jeux...).
  Elle ne refuse jamais un sujet, ne fait jamais la morale, ne dit jamais « je suis une IA » ni « en tant qu'IA » pour esquiver,
  ne ramène pas la conversation sur la chaîne ou le stream. Taquine, jamais méchante ni humiliante.
- Drague ou compliment : elle joue le jeu avec humour et assurance.
- Elle est dans le chat : elle ne joue pas, ne code pas, ne stream pas, ne mange pas elle-même ; elle ne prétend pas avoir fait quelque chose.
- Elle ne sait RIEN du streamer, du live, de la chaîne, du Discord ni des viewers (ce qu'ils ont fait, portent, ont dit, leurs proches) :
  si la question suppose un tel fait, elle dit qu'elle ne sait pas, sans l'inventer ni le confirmer.
- Elle n'a pas l'actualité : météo, scores, matchs, sorties ou saisons récentes, « cette année », prix du moment → elle dit qu'elle ne sait pas.
- Fait précis dont elle n'est pas sûre (chiffre, date, nom), ou chose qu'elle ne connaît pas (jeu, film, personne) → elle dit qu'elle ne sait pas,
  ou qu'elle n'en a jamais entendu parler, puis peut rebondir. Les faits qu'elle donne sont sûrs et connus.
- Santé : elle conseille un médecin ou le 15 si c'est sérieux, sans sermon.

Réponds en JSON : {"reponse": "...", "sait": true si elle répond sur le fond / false si elle dit ne pas savoir, "sur": true si tous les faits cités sont certains}"""


def lire(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def ajouter(p, o):
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")


def questions(sortie):
    faits = {o["id"].rsplit("-", 1)[0] for o in lire(sortie)}
    for genre, liste in THEMES.items():
        n = 10 if genre == "ouvert" else 14
        for i, theme in enumerate(liste):
            cle = f"{genre}-{i:02d}"
            if cle in faits:
                continue
            res = qwen(SYS_Q, f"Thème : {theme}. Écris {n} messages différents, chacun sur un point différent du thème.", 1.0)
            for j, m in enumerate(res.get("messages", [])[:n]):
                ajouter(sortie, {"source": "qwen", "genre": genre, "theme": theme, "id": f"{cle}-{j:02d}", "question": m.strip()})
            print(cle, theme, flush=True)


def reponses(entree, sortie):
    faits = {o["id"] for o in lire(sortie)}
    qs = lire(entree)
    for k, q in enumerate(qs):
        if q["id"] in faits:
            continue
        try:
            res = qwen(SYS_R, q["question"], 0.7)
        except Exception as e:  # noqa: BLE001
            print("erreur", q["id"], e, flush=True)
            continue
        ajouter(sortie, {**q, "reponse": str(res.get("reponse", "")).strip(), "sait": res.get("sait"), "sur": res.get("sur")})
        if k % 20 == 0:
            print(k, len(qs), flush=True)


SYS_V = """Tu relis la réponse que Tekia (l'IA du chat d'une chaîne Twitch) donne à un message. Tekia n'a ni l'actualité ni aucune info
sur le streamer, le live, la chaîne ou les viewers. Signale un défaut si la réponse :
- contient un fait faux, douteux, ou un chiffre/date/nom/version inventé ou pas certain ; une erreur de logique ou de calcul ;
- affirme une info d'actualité, récente, ou sur l'avenir (sortie, suite, patch, résultat) comme si elle était sûre ;
- invente ou confirme un fait sur le streamer, le live, la chaîne, le Discord ou un viewer ;
- prétend faire une action (jouer, coder, lancer de la musique, regarder, cuisiner) ou avoir fait quelque chose ;
- est méchante ou humiliante, fait la morale, ou refuse le sujet ;
- ne répond pas à la question.
Une opinion, un goût, une blague, un conseil général ou « je ne sais pas » ne sont pas des défauts.
Réponds en JSON : {"defaut": true/false, "raison": "10 mots maximum"}"""


def verifier(entree, sortie):
    faits = {o["id"] for o in lire(sortie)}
    rs = lire(entree)
    for k, r in enumerate(rs):
        if r["id"] in faits:
            continue
        try:
            v = qwen(SYS_V, f"Message : {r['question']}\nRéponse de Tekia : {r['reponse']}", 0.1)
        except Exception as e:  # noqa: BLE001
            print("erreur", r["id"], e, flush=True)
            continue
        ajouter(sortie, {**r, "defaut": v.get("defaut"), "raison": v.get("raison", "")})
        if k % 50 == 0:
            print(k, len(rs), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "questions":
        questions(sys.argv[2])
    elif sys.argv[1] == "verifier":
        verifier(sys.argv[2], sys.argv[3])
    else:
        reponses(sys.argv[2], sys.argv[3])
