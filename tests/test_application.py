"""Test de démarrage : l'application s'ouvre et chaque page s'affiche sans erreur.

Nécessite une base PostgreSQL de TEST (jamais la base de production) :
    TEST_DATABASE_URL=postgresql://... python -m pytest
Sans cette variable, ces tests sont ignorés.
"""
import os
from pathlib import Path

import pytest

URL = os.environ.get("TEST_DATABASE_URL")
APP = str(Path(__file__).resolve().parent.parent / "app.py")

pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")

PAGES = [
    "📊 Tableau de bord", "⚖️ Comparaison", "💼 Portefeuille", "📚 Historique",
    "🤖 Assistant IA", "📄 Rapports", "🔔 Notifications", "👤 Mon profil", "⚙️ Paiement",
    "🔗 Connexions aux plateformes",
]


def _app():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(APP, default_timeout=120)
    at.secrets["DATABASE_URL"] = URL
    return at


def test_ecran_de_connexion():
    at = _app().run()
    assert not at.exception
    assert "Mot de passe oublié" in at.button_group(key="mode_auth").options


def test_pages_connecte():
    import psycopg
    at = _app().run()
    with psycopg.connect(URL) as conn:
        conn.execute(
            "INSERT INTO users (email, password_hash, premium, created_at) "
            "VALUES ('test@preditrade.local', 'x', false, 'now') ON CONFLICT (email) DO NOTHING"
        )
    at.session_state["logged_in"] = True
    at.session_state["user_email"] = "test@preditrade.local"
    at.run()
    for page in PAGES:
        if page == "🔔 Notifications":
            at.button(key="nav_🔔 Alertes").click().run()
            at.button_group(key="vue_radar_alertes").set_value("Notifications").run()
        else:
            at.button(key=f"nav_{page}").click().run()
        assert not at.exception, f"Erreur sur la page {page} : {at.exception[0].value}"


def test_jeton_push_enregistre_puis_supprime_a_la_deconnexion():
    import psycopg
    jeton = "jeton-de-test-" + "x" * 40
    at = _app()
    at.query_params["fcm_token"] = jeton
    at.run()
    with psycopg.connect(URL) as conn:
        conn.execute(
            "INSERT INTO users (email, password_hash, premium, created_at) "
            "VALUES ('push@preditrade.local', 'x', false, 'now') ON CONFLICT (email) DO NOTHING"
        )
    at.session_state["logged_in"] = True
    at.session_state["user_email"] = "push@preditrade.local"
    at.run()
    with psycopg.connect(URL) as conn:
        assert conn.execute("SELECT email FROM push_tokens WHERE token = %s", (jeton,)).fetchone() == (
            "push@preditrade.local",)
    [b for b in at.sidebar.button if "déconnecter" in b.label][0].click().run()
    with psycopg.connect(URL) as conn:
        assert conn.execute("SELECT count(*) FROM push_tokens WHERE token = %s", (jeton,)).fetchone()[0] == 0
