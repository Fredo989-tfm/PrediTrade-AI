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


class _ReponseBinance:
    def __init__(self, donnees, code=200):
        self._donnees, self.status_code = donnees, code

    def json(self):
        return self._donnees


def _faux_binance(restrictions):
    def get(url, *args, **kwargs):
        if "/sapi/v1/account/apiRestrictions" in url:
            return _ReponseBinance(restrictions)
        if "/api/v3/account" in url:
            return _ReponseBinance({"balances": [
                {"asset": "BTC", "free": "0.5", "locked": "0"},
                {"asset": "USDT", "free": "250", "locked": "0"},
            ]})
        if "/api/v3/ticker/price" in url:
            return _ReponseBinance([{"symbol": "BTCUSDT", "price": "60000"}])
        raise AssertionError(f"Appel inattendu : {url}")
    return get


def test_connexion_binance(monkeypatch):
    import psycopg
    import requests
    from cryptography.fernet import Fernet

    lecture_seule = {"enableReading": True, "ipRestrict": True, "enableWithdrawals": False,
                     "enableSpotAndMarginTrading": False}
    email = "binance@preditrade.local"
    with psycopg.connect(URL) as conn:
        conn.execute(
            "INSERT INTO users (email, password_hash, premium, created_at) "
            "VALUES (%s, 'x', false, 'now') ON CONFLICT (email) DO NOTHING", (email,))
        conn.execute("DELETE FROM platform_connections WHERE email = %s", (email,)) if conn.execute(
            "SELECT to_regclass('platform_connections')").fetchone()[0] else None

    at = _app()
    at.secrets["BINANCE_CLE_CHIFFREMENT"] = Fernet.generate_key().decode()
    at.run()
    at.session_state["logged_in"] = True
    at.session_state["user_email"] = email
    at.run()
    at.button(key="nav_🔗 Connexions aux plateformes").click().run()

    # Une clé qui autorise les retraits est refusée et n'est pas enregistrée.
    monkeypatch.setattr(requests, "get", _faux_binance({**lecture_seule, "enableWithdrawals": True}))
    at.text_input[0].input("CLE-API-TEST")
    at.text_input[1].input("SECRET-TEST")
    at.button[[b.label for b in at.button].index("Connecter Binance")].click().run()
    assert not at.exception
    assert any("retraits" in e.value for e in at.error)
    with psycopg.connect(URL) as conn:
        assert conn.execute("SELECT count(*) FROM platform_connections WHERE email = %s",
                            (email,)).fetchone()[0] == 0

    # Une clé en lecture seule est acceptée, chiffrée en base, et le solde s'affiche.
    monkeypatch.setattr(requests, "get", _faux_binance(lecture_seule))
    at.text_input[0].input("CLE-API-TEST")
    at.text_input[1].input("SECRET-TEST")
    at.button[[b.label for b in at.button].index("Connecter Binance")].click().run()
    assert not at.exception
    with psycopg.connect(URL) as conn:
        cle, secret = conn.execute(
            "SELECT api_key_chiffree, secret_chiffre FROM platform_connections WHERE email = %s",
            (email,)).fetchone()
    assert "CLE-API-TEST" not in cle and "SECRET-TEST" not in secret
    assert [m.value for m in at.metric][:2] == ["30 250,00 $", "2"]

    # Tableau de bord en mode réel : le solde Binance remplace « — ».
    at.button(key="nav_📊 Tableau de bord").click().run()
    at.button_group(key="entete_mode_compte").set_value("Réel").run()
    assert not at.exception
    assert any("Solde réel Binance" in m.value and "30 250,00" in m.value for m in at.markdown)

    # Déconnexion : la clé est supprimée de la base.
    at.button(key="nav_🔗 Connexions aux plateformes").click().run()
    at.button(key="binance_deconnecter").click().run()
    with psycopg.connect(URL) as conn:
        assert conn.execute("SELECT count(*) FROM platform_connections WHERE email = %s",
                            (email,)).fetchone()[0] == 0
