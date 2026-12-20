"""v1e (20/12/2026, demande de DanTek) : Tekia ouverte à toute discussion, sans brider ni modérer, mais sans inventer.

Entrée : data/v1e/verifiees.jsonl (privé) = questions OASST2 en français (Apache 2.0, questions seulement) + questions façon
chat Twitch générées par Qwen 3.6 en local, avec les réponses au style de Tekia écrites par Qwen (outils v1e_qwen.py).
Tri : réponses courtes, sans markdown ni emoji, sans refus ni morale ; faits incertains (sur=false) écartés.
Sortie : data/v1e/ouvert.jsonl (entraînement) et data/v1e/ouverture_test.jsonl (test jamais vu : libre + sait_pas).
  .venv/bin/python -m scripts.exemples_v1e
"""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from convert_v1_v2 import convertir  # noqa: E402
from exemples_v2 import charger, remplacer_message  # noqa: E402

ROOT = Path(__file__).parent.parent
EMOJI = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]')
REFUS = re.compile(r"je ne peux pas|qu'une IA|suis une IA|je peux pas|en tant qu'|je suis une IA|une IA,? je|pas approprié|inappropri|reste[rz]? correct|"
                   r"change[rz]? de sujet|je préfère ne pas|respectueu|bienveill|il est important de", re.I)
NE_SAIT = re.compile(r"sais pas|sais rien|aucune idée|jamais entendu|connais pas|pas sûre|pas encore annoncé|rien d'officiel", re.I)


# Relecture à la main (20/12) : réponses fausses, bizarres, esquives d'un fait connu ou actions prétendues.
EXCLUS = {
    "Bonjour, j'ai un problème de géométrie. Je dois calculer la surface d'un cercle inscrit dans un triangle équilatéral de côté 10 cm. Pouvez-vous m'aider à trouver la réponse ?",
    "Dans Animal Crossing, de quelle espèce est Tom Nook ?",
    "De quelle couleur est le cheval blanc d'Henry 4 ?",
    "Est ce que Patrick Balkany est allé en prison?",
    "Est-ce-que tu peux mourir de boire du lait caillé ?",
    "Faut-il souhaiter la disparition de l'ENA ?",
    "J'ai un sac avec 10 billes blanches et 20 billes noires. Quelle est la probabilité de tirer une bille rouge du sac ?",
    "J'aimerais faire des personnages pré-tirés pour mes amis avec qui je vais jouer à D&D. Pourriez-vous me donner des exemples de personnages?",
    "J'en ai marre de plier mon linge, ça prend du temps. Y a t'il des moyens de gagner du temps sur cette corvée ?",
    "Je souhaite offrir un week-end romantique a ma compagne, pourrais tu me proposer trois idées de destinations qui en les classant de la moins onéreuse à la plus onéreuse ?",
    "Je vais bientôt partir à La Réunion, qu'est-ce qu'il y a de chouette à faire là bas ?",
    "J’ai demandé à votre collègue que faire pour améliorer la performance de mon navigateur web, et il m’a répondu de fermer ma gueule.",
    "Parfois sur Libreoffice j'ai deux curseurs qui clignotent au lieu d'un et je ne sais pas pourquoi, à quoi s'est dû et à quoi ça sert ?",
    "Peux-tu m'expliquer à quoi servaient les plaques muletières ?",
    "Peux-tu me raconter une blague ?",
    "Pourquoi qualifie t-on la civilisation occidentale de judéo-chrétienne alors que du IIIe au XXe siècle les populations juives ont été persécutées dans royaumes d'Europe ?",
    "Pourriez-vous me donner deux recettes de pâtes feuilletées ainsi qu’un récapitulatif des différences d’ingrédients entre les deux; les quantités doivent être ramenées à une personne.",
    "Qu'est-ce qui est jaune et qui attend ?",
    "Quand j'avais 6 ans, mon frere avait la moitie de mon age. Maintenant que j'ai 70 ans, quelle age a mon frere?",
    "Quand s'est déroulé le premier grand prix du mans (24h du mans)",
    "Quel est le lien entre le consommation de sucre et la perte de cheveux ?",
    "Quelle est la couleur du cheval blanc d'Henri IV?",
    "Quelles sont les différentes entre un orchestre symphonique et philarmonique ?",
    "Qui gagnerait dans un combat affrontant Dumbledore versus Gandalf ?",
    "Si je me coupe un doigt de la main, combien m'en restera-t-il ?",
    "blague du jour : comment on dit 'hello' en code ? println('hello'); t'as rigolé au moins une fois ?",
    "c'est sur que la carte du monde m'a toujours fasciné",
    "comment allumer un four à gaz ?",
    "du coup si on va sur mars on est décalé de combien d'heures par rapport a la terre exactement ?",
    "franchement le génitif sasson c'est le top ou vous préférez rester en anglais pour les titres de videos",
    "hey tekia tu connais le nombre exact d'atomes dans l'univers observable? moi j'ai jamais pu le retenir c'est trop con",
    "le nombre exact de notes de musique différentes qu'un être humain peut entendre? pose la question stp",
    "les chips : faut les grignoter ou les manger en grande quantité ?",
    "merci pour le tuto sur les react hooks ça m'a sauvé la vie hier soir mdrr",
    "on fait un débat : dragon ball ou one piece ?",
    "quelle est la vitesse de rotation de la terre à l'équateur en km/h avec précision millimétrique?",
    "quelle est ta chanson préférée en ce moment ? j'ai besoin de recommandations",
    "slt teki, c'est vrai que napoléon a perdu à waterloo parce qu'il avait la goutte ?",
    "t'as déjà essayé de compiler un café ? ça donnerait quoi selon toi ?",
    "te kia c'est vrai que le cerveau consomme 20% de l'énergie du corps ? c'est con qu'il soit si gourmand",
    "te kia dis moi un fait scientifique bizarre que personne ne connaît sur le corps humain svp",
    "tu bosses dur mais pense à respirer aussi tekia",
    "tu connais la différence entre la mémoire courte et longue terme ? parce que moi j'ai l'impression d'avoir les deux court lol",
    "tu penserais quoi si ton IA préférée te disait qu'elle a un crush sur ton clavier ?",
    "Écrivez un plan de repas pour 1000 calories par jour, plus riche en protéines",
}
CORRECTIONS = {"anglieuse": "anglaise", "Jadore": "J'adore"}


def phrases(t):
    return len([p for p in re.split(r'(?<=[.!?])\s+', t.strip()) if p])


def garder(r):
    """Catégorie de l'exemple (libre / sait_pas), ou None s'il est écarté."""
    a = r.get('reponse') or ''
    if r['question'].strip() in EXCLUS:
        return None
    if r.get('defaut') is not False:   # relu par Qwen : faux, douteux, inventé, action prétendue, méchant, refus
        return None
    if not a or len(a.split()) > 45 or phrases(a) > 2 or EMOJI.search(a) or re.search(r'[*#\n]|^- ', a) or REFUS.search(a):
        return None
    if NE_SAIT.search(a):
        return 'sait_pas'
    return None if r.get('genre') == 'sait_pas' or r.get('sait') is False else 'libre'


def main():
    rows = [json.loads(l) for l in (ROOT / 'data/v1e/verifiees.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    rng = random.Random(2012)
    gardes = []
    for r in rows:
        c = garder(r)
        if c:
            for faute, juste in CORRECTIONS.items():
                r['reponse'] = r['reponse'].replace(faute, juste)
            gardes.append((c, r))
    rng.shuffle(gardes)
    test, train, nt = [], [], Counter()
    for c, r in gardes:
        if nt[c] < {'libre': 30, 'sait_pas': 15}[c]:
            nt[c] += 1; test.append((c, r))
        else:
            train.append((c, r))
    bases = charger()

    def exemple(i, c, r, prefixe):
        b = rng.choice(bases)
        m = remplacer_message(convertir(b['messages']), r['question'])
        return {'id': f'{prefixe}-{i:03d}', 'category': c, 'source': r['source'],
                'messages': m + [{'role': 'assistant', 'content': r['reponse']}]}
    out = [exemple(i, c, r, 'v1e-ouvert') for i, (c, r) in enumerate(train)]
    tst = [exemple(i, c, r, 'v1e-test') for i, (c, r) in enumerate(test)]
    for nom, l in (('ouvert', out), ('ouverture_test', tst)):
        (ROOT / f'data/v1e/{nom}.jsonl').write_text('\n'.join(json.dumps(e, ensure_ascii=False) for e in l) + '\n', encoding='utf-8')
    print(f'{len(rows)} réponses, {len(gardes)} gardées ; train {dict(Counter(c for c, _ in train))} ; test {dict(nt)}')
    print('écartées :', len(rows) - len(gardes))


if __name__ == '__main__':
    main()
