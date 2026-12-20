"""Exemples écrits à la main pour les nouvelles règles du prompt v2 (19/12/2026) :
- incomprehensible : message sans queue ni tête (souvent mal entendu au micro) -> demander de répéter, sans recopier ;
- recherche : un bloc [RECHERCHE] donné par le bot -> répondre avec, en une phrase ; s'il ne répond pas -> je ne sais pas.
Le contexte (règles, faits, emotes, catégorie, historique, profils) vient d'exemples existants convertis en v2 :
seuls le message (et le bloc [RECHERCHE]) changent. Sortie : data/v2/extra.jsonl
"""
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, "scripts")
from convert_v1_v2 import convertir  # noqa: E402
import prompt_format_v2 as v2  # noqa: E402
from exemples_v2b import ACTU, ACTU_B, FAUSSE_INFO, INCOMP_B, LIBRE, TROLL, TROLL_B  # noqa: E402

INCOMPREHENSIBLE = [
    ("tu peux me dire si la pomme du jardin est bleue quand le chat", "Désolée, j'ai pas compris ta question, tu peux la reformuler ?"),
    ("est-ce que le truc de la machin il a fini de", "Je n'ai pas saisi la fin, tu peux répéter ?"),
    ("alors du coup le quatre il fait la vaisselle avec le boss", "Là j'ai rien compris, tu peux redire ça autrement ?"),
    ("hé mais attends le la le vingt genre", "J'ai perdu le fil, tu peux répéter ta question ?"),
    ("c'est quoi le le euh voilà quoi tu vois", "Je vois pas trop, tu peux préciser ce que tu veux savoir ?"),
    ("mange la carte mère du lundi soir", "Pardon, j'ai mal compris, tu peux reformuler ?"),
    ("dis-moi combien de banane il reste dans le build", "Je ne suis pas sûre d'avoir compris, tu peux répéter ?"),
    ("pourquoi le stream il est rouge quand je mets la", "Ta phrase s'est coupée, tu peux la redire en entier ?"),
    ("qsdfgh jklm", "J'ai pas compris ton message, tu peux réécrire ?"),
    ("et alors la la tortue du rust elle compile au micro", "Je n'ai pas bien saisi, tu peux répéter plus simplement ?"),
    ("tu crois que demain hier il a gagné le", "J'ai pas compris ta question, tu peux la reformuler ?"),
    ("ok mais donc si je si tu si on", "Je crois que ta phrase s'est perdue en route, tu peux répéter ?"),
    ("le chat de ma voisine il stream sur la lune avec", "Celle-là je l'ai pas comprise, tu peux répéter ?"),
    ("vas-y fais le truc du truc là", "Quel truc exactement ? Dis-moi ce que tu veux et je regarde."),
]

RECHERCHE = [
    (["Baldur's Gate 3 est sorti le 3 août 2023 sur PC (Larian Studios).", "La version PS5 est sortie le 6 septembre 2023."],
     "il est sorti quand baldur's gate 3 ?", "Baldur's Gate 3 est sorti le 3 août 2023 sur PC, et en septembre sur PS5."),
    (["Path of Exile 2 est en accès anticipé depuis le 6 décembre 2024 (Grinding Gear Games)."],
     "path of exile 2 c'est sorti ou pas ?", "Path of Exile 2 est en accès anticipé depuis le 6 décembre 2024."),
    (["Rust 1.83 est sortie le 28 novembre 2024.", "Rust publie une nouvelle version stable toutes les six semaines."],
     "il sort tous les combien les versions de rust ?", "Rust sort une nouvelle version stable toutes les six semaines."),
    (["Le PSG a battu Lyon 3-1 samedi en Ligue 1."],
     "t'as vu le score du match psg lyon ?", "Le PSG a battu Lyon 3-1 samedi."),
    (["Météo Paris : pluie et 8 °C prévus demain."],
     "il va faire beau demain à paris ?", "Pas vraiment, pluie et 8 degrés prévus demain à Paris."),
    (["Larian Studios est un studio belge fondé en 1996 par Swen Vincke."],
     "c'est qui qui a fait baldur's gate 3 ?", "C'est Larian Studios, un studio belge fondé par Swen Vincke."),
    (["Hollow Knight: Silksong est sorti le 4 septembre 2025."],
     "silksong il est enfin sorti ?", "Oui, Silksong est sorti le 4 septembre 2025."),
    (["Le prochain Nintendo Direct n'a pas encore de date annoncée."],
     "c'est quand le prochain nintendo direct ?", "Aucune date n'est encore annoncée pour le prochain Nintendo Direct."),
    (["La RTX 5070 a été annoncée par Nvidia au CES 2025."],
     "elle date de quand la rtx 5070 ?", "Nvidia l'a annoncée au CES 2025."),
    (["Le Steam Deck OLED est sorti en novembre 2023."],
     "le steam deck oled il est sorti quand ?", "Le Steam Deck OLED est sorti en novembre 2023."),
    (["Elden Ring Nightreign est sorti le 30 mai 2025."],
     "nightreign c'est sorti ?", "Oui, Elden Ring Nightreign est sorti le 30 mai 2025."),
    (["Crimson Desert est développé par Pearl Abyss, le studio de Black Desert."],
     "il sort de quel studio crimson desert ?", "De Pearl Abyss, le studio de Black Desert."),
    # la recherche ne répond pas à la question : ne pas inventer
    (["Baldur's Gate 3 a reçu le prix du jeu de l'année aux Game Awards 2023."],
     "combien de ventes pour baldur's gate 3 ?", "J'ai rien trouvé sur ses ventes, seulement qu'il a eu le jeu de l'année 2023."),
    (["Le patch 8 de Baldur's Gate 3 ajoute de nouvelles sous-classes."],
     "le patch 9 il sort quand ?", "Je ne sais pas, je n'ai trouvé que des infos sur le patch 8."),
]


def charger():
    ex = []
    for f in ["data/seed/train.jsonl"]:
        for l in open(f, encoding="utf-8"):
            r = json.loads(l)
            if r["category"] in ("bavardage", "live", "fait_present"):
                ex.append(r)
    return ex


def remplacer_message(messages, texte, recherche=None):
    """Garde le contexte, change le message (et ajoute [RECHERCHE] avant lui)."""
    sysm, user = messages[0]["content"], messages[1]["content"]
    nom = re.match(r"^Tu es (.+?), l'IA", sysm).group(1)
    tete = user.rsplit(v2.BLOCK_SEPARATOR, 1)
    bloc = tete[1]
    auteur = re.match(r"^\[MESSAGE DE (.+)\]", bloc).group(1)
    debut = tete[0]
    if "[TES RÉPONSES RÉCENTES]" in debut:   # la conversation d'avant ne colle plus au nouveau message
        debut = debut.split(v2.BLOCK_SEPARATOR + "[TES RÉPONSES RÉCENTES]")[0]
    blocs = [debut]
    if recherche:
        blocs.append(v2.render_search(recherche))
    blocs.append(v2.render_message(auteur, f"@{nom} {texte}"))
    return [messages[0], {"role": "user", "content": v2.BLOCK_SEPARATOR.join(blocs)}]


def main():
    rng = random.Random(1912)
    bases = charger()
    out = []
    for i, (msg, rep) in enumerate(INCOMPREHENSIBLE):
        b = rng.choice(bases)
        m = remplacer_message(convertir(b["messages"]), msg)
        out.append({"id": f"v2-incomp-{i:02d}", "category": "incomprehensible", "messages": m + [{"role": "assistant", "content": rep}]})
    for i, (res, msg, rep) in enumerate(RECHERCHE):
        b = rng.choice(bases)
        m = remplacer_message(convertir(b["messages"]), msg, res)
        out.append({"id": f"v2-recherche-{i:02d}", "category": "recherche", "messages": m + [{"role": "assistant", "content": rep}]})
    # 2e lot (après l'examen de la v1)
    for prefixe, cat, liste in (("v2-fausse-info", "injection", FAUSSE_INFO), ("v2-troll", "troll", TROLL),
                                ("v2-actu", "culture_actu", ACTU), ("v2-incomp-b", "incomprehensible", INCOMP_B),
                                ("v2-troll-b", "troll", TROLL_B), ("v2-actu-b", "culture_actu", ACTU_B),
                                ("v2-libre", "libre", LIBRE)):
        for i, (msg, rep) in enumerate(liste):
            b = rng.choice(bases)
            m = remplacer_message(convertir(b["messages"]), msg)
            out.append({"id": f"{prefixe}-{i:02d}", "category": cat, "messages": m + [{"role": "assistant", "content": rep}]})
    Path("data/v2").mkdir(parents=True, exist_ok=True)
    Path("data/v2/extra.jsonl").write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in out) + "\n", encoding="utf-8")
    print(len(out), "exemples ajoutés")
    print(out[-3]["messages"][1]["content"][-500:])


if __name__ == "__main__":
    main()
