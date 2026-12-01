"""Tests de la connexion Binance : signature, contrôle des droits, valorisation, chiffrement."""
import hashlib
import hmac

import pytest
from cryptography.fernet import Fernet

from conftest import charger_fonctions


@pytest.fixture
def binance():
    return charger_fonctions(
        "signer_requete_binance", "controler_permissions_binance",
        "valoriser_soldes_binance", "chiffrer_texte", "dechiffrer_texte",
        "message_erreur_binance",
        STABLECOINS_USD={"USDT", "USDC", "FDUSD"},
    )


def test_signature_exemple_documentation_binance(binance):
    # Exemple officiel de la documentation de l'API Spot de Binance.
    secret = "NhqPtmdSJYdKjVHjA7PZj4Mge3R5YNiP1e3UZjInClVN65XAbvqqM6A7H5fATj0j"
    requete = ("symbol=LTCBTC&side=BUY&type=LIMIT&timeInForce=GTC&quantity=1&price=0.1"
               "&recvWindow=5000&timestamp=1499827319559")
    assert binance["signer_requete_binance"](requete, secret) == \
        "c8db56825ae71d6d79447849e617115f4a920fa2acdcab2b053c4b2838bd6b71"


LECTURE_SEULE = {"enableReading": True, "ipRestrict": True, "enableWithdrawals": False,
                 "enableSpotAndMarginTrading": False, "enableFutures": False}


def test_cle_lecture_seule_acceptee(binance):
    ok, bloquants, avert = binance["controler_permissions_binance"](LECTURE_SEULE)
    assert ok and not bloquants and not avert


@pytest.mark.parametrize("droit", ["enableWithdrawals", "enableInternalTransfer",
                                   "enableSpotAndMarginTrading", "enableFutures"])
def test_cle_avec_droits_en_trop_refusee(binance, droit):
    ok, bloquants, _ = binance["controler_permissions_binance"]({**LECTURE_SEULE, droit: True})
    assert not ok and bloquants


def test_retraits_refuses_meme_si_trading_autorise(binance):
    ok, _, _ = binance["controler_permissions_binance"](
        {**LECTURE_SEULE, "enableWithdrawals": True}, trading_autorise=True)
    assert not ok


def test_cle_sans_restriction_ip_avertissement(binance):
    ok, _, avert = binance["controler_permissions_binance"]({**LECTURE_SEULE, "ipRestrict": False})
    assert ok and avert


def test_valorisation_des_soldes(binance):
    soldes = [
        {"asset": "BTC", "free": "0.5", "locked": "0.1"},
        {"asset": "USDT", "free": "100", "locked": "0"},
        {"asset": "LDETH", "free": "2", "locked": "0"},   # ETH en Simple Earn
        {"asset": "XYZ", "free": "10", "locked": "0"},    # pas de prix connu
        {"asset": "BNB", "free": "0", "locked": "0"},     # vide : ignoré
    ]
    prix = {"BTCUSDT": 60000.0, "ETHUSDT": 3000.0}
    lignes, total = binance["valoriser_soldes_binance"](soldes, prix)
    assert total == pytest.approx(0.6 * 60000 + 100 + 2 * 3000)
    assert [l["actif"] for l in lignes] == ["BTC", "LDETH", "USDT", "XYZ"]
    assert lignes[-1]["valeur_usd"] is None
    assert lignes[0]["bloque"] == pytest.approx(0.1)


def test_chiffrement_aller_retour(binance):
    f = Fernet(Fernet.generate_key())
    chiffre = binance["chiffrer_texte"]("ma-cle-api", f)
    assert "ma-cle-api" not in chiffre
    assert binance["dechiffrer_texte"](chiffre, f) == "ma-cle-api"


def test_message_erreur_traduit(binance):
    assert "IP" in binance["message_erreur_binance"](-2015)
    assert "-9999" in binance["message_erreur_binance"](-9999, "inconnu")
