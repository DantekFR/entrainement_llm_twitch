"""Convertit un exemple rendu au format v1 (messages system/user/assistant) au format v2, sans perte.

Les blocs s'écrivent pareil en v1 et v2 : seuls les règles et l'ordre changent.
- v1 system = règles v1 + faits + emotes + catégorie + [MAINTENANT] ; user = profils + historique + message.
- v2 system = règles v2 + faits + emotes + catégorie ; user = historique + [MAINTENANT] + profils
  (+ [TES RÉPONSES RÉCENTES]) + message.
- Les réponses du bot « @pseudo … » sortent de l'historique ; les 3 dernières adressées à l'auteur vont dans
  [TES RÉPONSES RÉCENTES] (comme le bot v2).
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import prompt_format as v1  # noqa: E402
import prompt_format_v2 as v2  # noqa: E402

TETE = re.compile(r"^\[([A-ZÉÈÀÇÊÎÔÛ' ]+|MESSAGE DE .+)\]$")
NOM = re.compile(r"^Tu es (.+?), l'assistant IA de cette chaîne Twitch\.")
LIGNE = re.compile(r"^\[\d\d:\d\d\] (\S+) \(([^)]*)\) : (.*)$")


def blocs(texte: str) -> list[tuple[str, str]]:
    """Découpe en (balise, bloc entier). Une partie sans balise (les règles) a la balise ''."""
    res = []
    for part in texte.split(v1.BLOCK_SEPARATOR):
        tete = part.split("\n", 1)[0]
        m = TETE.match(tete)
        if m:
            res.append((m.group(1), part))
        elif res and res[-1][0]:          # suite d'un bloc qui contenait une ligne vide
            res[-1] = (res[-1][0], res[-1][1] + v1.BLOCK_SEPARATOR + part)
        else:
            res.append(("", part if not res else res.pop()[1] + v1.BLOCK_SEPARATOR + part))
    return res


def convertir(messages: list[dict]) -> list[dict]:
    sysm, user = messages[0]["content"], messages[1]["content"]
    nom = NOM.match(sysm).group(1)
    regles_v1 = v1.SYSTEM_RULES.replace("{bot_name}", nom)
    assert sysm.startswith(regles_v1 + v1.BLOCK_SEPARATOR), "règles v1 inattendues"
    s = dict(blocs(sysm[len(regles_v1) + 2:]))
    u = blocs(user)
    assert [t for t, _ in u][:2] == ["PROFILS DES VIEWERS", "HISTORIQUE DU CHAT"] and u[2][0].startswith("MESSAGE DE "), [t for t, _ in u]
    assert list(s) == ["FAITS DE LA CHAÎNE", "EMOTES DE LA CHAÎNE", "CATÉGORIE DU LIVE", "MAINTENANT"], list(s)
    auteur = u[2][0][len("MESSAGE DE "):]
    hist_lignes = u[1][1].split("\n")[1:]
    # Dans le vrai chat, une réponse du bot commence par « @pseudo ». Les exemples synthétiques ne l'écrivent pas :
    # la réponse vise le dernier viewer qui a mentionné le bot ; sans mention avant, c'est une annonce (gardée).
    garde, reponses, vise = [], [], None
    for l in hist_lignes:
        m = LIGNE.match(l)
        if m and m.group(1) == nom:
            texte = m.group(3)
            cible = texte[1:].split(maxsplit=1)[0].rstrip(",:;.!?") if texte.startswith("@") else vise
            if cible:
                if cible.casefold() == auteur.casefold():
                    if not texte.startswith("@"):
                        l = l[:m.start(3)] + f"@{auteur} " + texte
                    reponses.append(l)
                vise = None
                continue
        elif m and f"@{nom}".casefold() in m.group(3).casefold():
            vise = m.group(1)
        garde.append(l)
    if garde == [v1.EMPTY_BLOCK]:
        garde = []
    hist = v2.render_block("HISTORIQUE DU CHAT", [l for l in garde])
    user_v2 = [hist, s["MAINTENANT"], u[0][1]]
    if reponses:
        user_v2.append(v2.render_block("TES RÉPONSES RÉCENTES", reponses[-v2.REPLIES_MAX:]))
    user_v2.append(u[2][1])
    system_v2 = v2.BLOCK_SEPARATOR.join([v2.SYSTEM_RULES.replace("{bot_name}", nom), s["FAITS DE LA CHAÎNE"],
                                         s["EMOTES DE LA CHAÎNE"], s["CATÉGORIE DU LIVE"]])
    out = [{"role": "system", "content": system_v2}, {"role": "user", "content": v2.BLOCK_SEPARATOR.join(user_v2)}]
    return out + [dict(m) for m in messages[2:]]
