"""Tests des règles de comptes : mots de passe, Premium, portefeuille démo."""
import hashlib
from datetime import datetime, timedelta

import bcrypt
import pytest

from conftest import charger_fonctions


@pytest.fixture
def comptes():
    return charger_fonctions(
        "hash_password", "hash_password_legacy", "verify_password",
        "_date_ou_none", "premium_actif", "_normaliser_portefeuille",
        bcrypt=bcrypt,
    )


def test_mot_de_passe_bcrypt(comptes):
    h = comptes["hash_password"]("secret1")
    assert h.startswith("$2")
    assert h != comptes["hash_password"]("secret1"), "chaque hachage doit avoir son propre sel"
    assert comptes["verify_password"]("secret1", h) == (True, False)
    assert comptes["verify_password"]("mauvais", h) == (False, False)


def test_ancien_hachage_accepte_puis_a_migrer(comptes):
    ancien = hashlib.sha256(b"secret1").hexdigest()
    assert comptes["verify_password"]("secret1", ancien) == (True, True)
    assert comptes["verify_password"]("mauvais", ancien) == (False, False)


def test_hachage_absent(comptes):
    assert comptes["verify_password"]("x", None) == (False, False)
    assert comptes["verify_password"]("x", "") == (False, False)


@pytest.mark.parametrize("utilisateur, attendu", [
    (None, False),
    ({"premium": False}, False),
    ({"premium": True, "premium_until": None}, True),  # ancien Premium sans date
    ({"premium": True, "premium_until": (datetime.now() + timedelta(days=5)).isoformat()}, True),
    ({"premium": True, "premium_until": (datetime.now() - timedelta(days=1)).isoformat()}, False),
])
def test_premium_actif(comptes, utilisateur, attendu):
    assert comptes["premium_actif"](utilisateur) is attendu


def test_portefeuille_ancien_format_converti(comptes):
    resultat = comptes["_normaliser_portefeuille"]({"Bitcoin (BTC)": 2, "Vide": 0})
    assert resultat == {"Bitcoin (BTC)": {"qty": 2.0, "pru": 0.0, "cat": None}}


def test_portefeuille_nouveau_format_conserve(comptes):
    pos = {"Or (XAU)": {"qty": 1.5, "pru": 2000.0, "cat": "Matières Premières"}}
    assert comptes["_normaliser_portefeuille"](pos) == pos
