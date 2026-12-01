"""Surveillance automatique (surveillance_alertes.py) sur une base de TEST."""
import json
import os
import sys
from pathlib import Path

import pytest

from conftest import serie_prix

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL non défini")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
EMAIL = "surveillance@test.local"


@pytest.fixture
def base(monkeypatch):
    """Base initialisée par l'application, avec un utilisateur équipé d'un téléphone."""
    import psycopg
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("DATABASE_URL", URL)
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["DATABASE_URL"] = URL
    at.run()  # crée les tables
    prefs = {"enabled": True, "threshold": 0, "min_quality": 0, "min_confidence": "Faible",
             "assets": ["Bitcoin (BTC)"], "buy_strong": True, "buy": True, "sell": True}
    with psycopg.connect(URL) as conn, conn.cursor() as cur:
        for table in ("push_tokens", "user_state", "users"):
            cur.execute(f"DELETE FROM {table} WHERE email = %s", (EMAIL,))
        cur.execute("DELETE FROM app_settings WHERE cle IN ('alertes_auto', 'gratuit_alertes_auto', 'surveillance_dernier_passage')")
        cur.execute("INSERT INTO users (email, password_hash, premium, created_at) VALUES (%s, 'x', false, '2026-01-01')", (EMAIL,))
        cur.execute("INSERT INTO push_tokens (token, email, created_at, updated_at) VALUES ('jeton-test-surveillance', %s, '', '')", (EMAIL,))
        cur.execute("INSERT INTO user_state (email, cle, valeur, updated_at) VALUES (%s, 'notification_preferences', %s, '')",
                    (EMAIL, json.dumps(prefs)))
    return psycopg


def _charge(envois, tendance):
    import surveillance_alertes as s
    app, st = s.charger_app()
    donnees = serie_prix(n=300, tendance=tendance, bruit=0.4)
    app["charger_donnees"] = lambda *a, **k: donnees.copy()
    app["envoyer_push"] = lambda email, titre, message: envois.append((email, titre)) or 1
    return s, app, st


def _notifications(psycopg):
    with psycopg.connect(URL) as conn, conn.cursor() as cur:
        cur.execute("SELECT valeur FROM user_state WHERE email = %s AND cle = 'notifications'", (EMAIL,))
        ligne = cur.fetchone()
    return json.loads(ligne[0]) if ligne else []


def test_alerte_enregistree_dans_le_compte(base):
    envois = []
    s, app, st = _charge(envois, tendance=0.6)
    nb = s.surveiller(charge=(app, st))
    notifs = _notifications(base)
    assert nb >= 1
    assert notifs and notifs[-1]["actif"] == "Bitcoin (BTC)"
    # Deuxième passage avec les mêmes données : pas de doublon (anti-spam de l'application)
    s.surveiller(charge=(app, st))
    assert len(_notifications(base)) == len(notifs)
    with base.connect(URL) as conn, conn.cursor() as cur:
        cur.execute("SELECT valeur FROM app_settings WHERE cle = 'surveillance_dernier_passage'")
        assert "1 utilisateur(s)" in cur.fetchone()[0]


def test_reglage_comptes_gratuits_respecte(base):
    with base.connect(URL) as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO app_settings (cle, valeur, updated_at) VALUES ('gratuit_alertes_auto', '0', '')")
    s, app, st = _charge([], tendance=0.6)
    assert s.surveiller(charge=(app, st)) == 0
    assert _notifications(base) == []
