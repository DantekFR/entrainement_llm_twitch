"""Prompt v2 : ordre pour le cache, historique coupé par paquets, blocs optionnels."""

import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
import prompt_format_v2 as p  # noqa: E402

T0 = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)


def compte(texte):
    return len(texte.split())


def msg(i):
    return p.ChatMessage(f"viewer{i}", "follower", f"message numéro {i} avec quelques mots", T0 + timedelta(seconds=i))


def entrees(n, minute=0, **kw):
    return p.PromptInputs(bot_name="Tek_IA", facts=["Le streamer s'appelle DanTek."], emotes={"dantekfSalut": "salut"},
                          now=T0 + timedelta(minutes=30 + minute), profiles=[p.ViewerProfile("Bob", "follower", date(2026, 1, 1))],
                          history=[msg(i) for i in range(n)], author="Bob", message="@Tek_IA ça va ?",
                          category="Rust", stream_start=T0, title="Du Rust", **kw)


def prefixe(a, b):
    n = 0
    while n < min(len(a), len(b)) and a[n] == b[n]:
        n += 1
    return n


def test_version():
    assert p.PROMPT_FORMAT_VERSION == "v2"


def test_system_ne_change_pas_avec_heure_ni_auteur():
    a = p.build_messages(entrees(5))
    b = p.build_messages(entrees(5, minute=7))
    assert a[0] == b[0]
    assert "[MAINTENANT]" not in a[0]["content"]


def test_ordre_du_message_user():
    u = p.build_messages(entrees(3, replies=[msg(99)], search=["résultat"]))[1]["content"]
    pos = [u.index(t) for t in ("[HISTORIQUE DU CHAT]", "[MAINTENANT]", "[PROFILS DES VIEWERS]",
                                "[TES RÉPONSES RÉCENTES]", "[RECHERCHE]", "[MESSAGE DE Bob]")]
    assert pos == sorted(pos)


def test_blocs_optionnels_absents():
    u = p.build_messages(entrees(3))[1]["content"]
    assert "[TES RÉPONSES RÉCENTES]" not in u and "[RECHERCHE]" not in u


def test_historique_coupe_par_paquets_et_debut_stable():
    """Un message de plus ne change pas le début de l'historique (cache), sauf au passage d'un paquet."""
    stables = 0
    for n in range(60, 400):
        a = p.apply_limits(entrees(n), compte)
        b = p.apply_limits(entrees(n + 1), compte)
        ha, hb = a.history, b.history
        assert sum(compte(p.render_line(m)) + 1 for m in hb) <= p.HISTORY_MAX_TOKENS
        if ha[0] is hb[0] or ha[0] == hb[0]:
            stables += 1
            ua = p.build_messages(a)[1]["content"]
            ub = p.build_messages(b)[1]["content"]
            assert prefixe(ua, ub) >= len(p.render_history(ha))
    assert stables > 0.9 * 340


def test_paquets_comptes_depuis_le_debut():
    h = p.fit_history([msg(i) for i in range(300)], compte)
    assert (300 - len(h)) % p.HISTORY_STEP == 0


def test_reponses_recentes_limitees():
    r = p.apply_limits(entrees(2, replies=[msg(i) for i in range(6)]), compte)
    assert len(r.replies) == p.REPLIES_MAX


def test_regles_v2_courtes():
    assert len(p.SYSTEM_RULES) < 1100
    assert "Ne recopie jamais" in p.SYSTEM_RULES and "langue du message" in p.SYSTEM_RULES
