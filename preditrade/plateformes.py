"""Connexion Binance en lecture seule (clés API chiffrées)."""
import streamlit as st
import requests
import hashlib
import urllib.parse
from datetime import datetime
import hmac
import time
import json

from preditrade.base_de_donnees import get_db_connection


# ============================================================
# CONNEXION BINANCE (clé API personnelle, lecture seule)
# ============================================================
BINANCE_API_HOTES = ["https://api.binance.com", "https://api-gcp.binance.com"]

STABLECOINS_USD = {"USDT", "USDC", "FDUSD", "BUSD", "TUSD", "DAI", "USDP", "USD1"}

class BinanceErreur(Exception):
    """Erreur Binance avec un message lisible pour l'utilisateur."""

def _lire_secret(nom):
    """Lit un secret dans .streamlit/secrets.toml, sinon dans les variables d'environnement."""
    try:
        valeur = st.secrets.get(nom)
        if valeur:
            return str(valeur)
    except Exception:
        pass
    import os
    return os.environ.get(nom) or None

def _chiffreur_binance():
    """Retourne l'outil de chiffrement des clés API, ou None si le secret est absent."""
    cle = _lire_secret("BINANCE_CLE_CHIFFREMENT")
    if not cle:
        return None
    from cryptography.fernet import Fernet
    return Fernet(cle.encode())

def chiffrer_texte(texte, chiffreur):
    return chiffreur.encrypt(texte.encode()).decode()

def dechiffrer_texte(texte, chiffreur):
    return chiffreur.decrypt(texte.encode()).decode()

def signer_requete_binance(requete, secret):
    """Signature HMAC-SHA256 exigée par Binance pour les requêtes privées."""
    return hmac.new(secret.encode(), requete.encode(), hashlib.sha256).hexdigest()

def message_erreur_binance(code, message=""):
    """Traduit les codes d'erreur Binance les plus courants."""
    messages = {
        -2014: "La clé API n'a pas le bon format. Vérifie que tu l'as copiée en entier.",
        -2015: "Clé API refusée : clé ou secret incorrect, clé supprimée, ou adresse IP du serveur non autorisée sur Binance.",
        -1022: "Signature refusée : la clé secrète ne correspond pas à la clé API.",
        -1021: "L'horloge du serveur n'est pas à l'heure. Réessaie dans un instant.",
        -1003: "Trop de requêtes vers Binance. Réessaie dans une minute.",
    }
    return messages.get(code) or f"Binance a refusé la demande ({code}) : {message}"

def binance_requete_signee(chemin, cle_api, secret, params=None, decalage_ms=0):
    """Appelle un point d'accès privé de Binance en lecture (GET signé)."""
    params = dict(params or {})
    params["timestamp"] = int(time.time() * 1000) + decalage_ms
    params["recvWindow"] = 10000
    requete = urllib.parse.urlencode(params)
    requete += "&signature=" + signer_requete_binance(requete, secret)
    derniere_erreur = None
    for hote in BINANCE_API_HOTES:
        try:
            r = requests.get(
                f"{hote}{chemin}?{requete}",
                headers={"X-MBX-APIKEY": cle_api},
                timeout=15,
            )
        except requests.RequestException as e:
            derniere_erreur = e
            continue
        if r.status_code == 451:
            raise BinanceErreur("Binance n'est pas accessible depuis le pays où se trouve le serveur.")
        try:
            donnees = r.json()
        except ValueError:
            raise BinanceErreur(f"Réponse inattendue de Binance (code HTTP {r.status_code}).")
        if isinstance(donnees, dict) and "code" in donnees and r.status_code >= 400:
            if donnees["code"] == -1021 and decalage_ms == 0:
                # Horloge du serveur décalée : on se cale sur l'heure de Binance et on réessaie.
                heure = requests.get(f"{hote}/api/v3/time", timeout=10).json()["serverTime"]
                return binance_requete_signee(
                    chemin, cle_api, secret, params={k: v for k, v in params.items()
                                                     if k not in ("timestamp", "recvWindow")},
                    decalage_ms=heure - int(time.time() * 1000) or 1,
                )
            raise BinanceErreur(message_erreur_binance(donnees["code"], donnees.get("msg", "")))
        return donnees
    raise BinanceErreur(f"Impossible de joindre Binance : {derniere_erreur}")

def controler_permissions_binance(restrictions, trading_autorise=False):
    """Vérifie qu'une clé API respecte les règles de PrediTrade.

    Retourne (acceptée, liste de messages bloquants, liste d'avertissements)."""
    bloquants, avertissements = [], []
    if not restrictions.get("enableReading", False):
        bloquants.append("La case « Activer la lecture » (Enable Reading) n'est pas cochée sur cette clé.")
    if restrictions.get("enableWithdrawals", False):
        bloquants.append("Cette clé autorise les retraits. Décoche « Activer les retraits » sur Binance.")
    if restrictions.get("enableInternalTransfer", False) or restrictions.get("permitsUniversalTransfer", False):
        bloquants.append("Cette clé autorise les transferts. Décoche les options de transfert sur Binance.")
    trading = any(restrictions.get(k, False) for k in (
        "enableSpotAndMarginTrading", "enableMargin", "enableFutures", "enableVanillaOptions",
        "enablePortfolioMarginTrading",
    ))
    if trading and not trading_autorise:
        bloquants.append(
            "Cette clé autorise le trading. PrediTrade n'a besoin que de la lecture : "
            "décoche « Activer le trading spot et sur marge » et les options Futures."
        )
    if not restrictions.get("ipRestrict", False):
        avertissements.append(
            "Conseil : sur Binance, limite cette clé à l'adresse IP du serveur PrediTrade "
            "pour qu'elle ne fonctionne nulle part ailleurs."
        )
    return (not bloquants), bloquants, avertissements

def valoriser_soldes_binance(soldes, prix):
    """Calcule la valeur en USD de chaque actif détenu.

    soldes : liste {"asset", "free", "locked"} renvoyée par /api/v3/account.
    prix : dictionnaire symbole -> prix (ex. {"BTCUSDT": 65000.0}).
    Retourne (lignes triées par valeur décroissante, total en USD)."""
    lignes, total = [], 0.0
    for s in soldes:
        actif = str(s.get("asset", "")).upper()
        quantite = float(s.get("free", 0) or 0) + float(s.get("locked", 0) or 0)
        if quantite <= 0:
            continue
        if actif.startswith("LD") and len(actif) > 2:
            actif_prix = actif[2:]          # actifs en Simple Earn (ex. LDBTC)
        else:
            actif_prix = actif
        if actif_prix in STABLECOINS_USD:
            prix_usd = 1.0
        else:
            prix_usd = prix.get(f"{actif_prix}USDT") or prix.get(f"{actif_prix}USDC") or prix.get(f"{actif_prix}FDUSD")
        valeur = quantite * prix_usd if prix_usd else None
        if valeur:
            total += valeur
        lignes.append({
            "actif": actif,
            "quantite": quantite,
            "bloque": float(s.get("locked", 0) or 0),
            "prix_usd": prix_usd,
            "valeur_usd": valeur,
        })
    lignes.sort(key=lambda l: l["valeur_usd"] or 0, reverse=True)
    return lignes, total

def enregistrer_connexion_plateforme(email, plateforme, cle_api, secret, permissions):
    chiffreur = _chiffreur_binance()
    if chiffreur is None:
        raise BinanceErreur("Le secret BINANCE_CLE_CHIFFREMENT n'est pas configuré sur le serveur.")
    maintenant = datetime.now().isoformat()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO platform_connections
                    (email, plateforme, api_key_chiffree, secret_chiffre, permissions, created_at, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (email, plateforme) DO UPDATE SET
                    api_key_chiffree = EXCLUDED.api_key_chiffree,
                    secret_chiffre = EXCLUDED.secret_chiffre,
                    permissions = EXCLUDED.permissions,
                    updated_at = EXCLUDED.updated_at
                """,
                (email.strip().lower(), plateforme, chiffrer_texte(cle_api, chiffreur),
                 chiffrer_texte(secret, chiffreur), json.dumps(permissions), maintenant, maintenant),
            )

def charger_connexion_plateforme(email, plateforme):
    """Retourne {"cle_api", "secret", "permissions", "depuis"} ou None."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT api_key_chiffree, secret_chiffre, permissions, created_at
                FROM platform_connections WHERE email = %s AND plateforme = %s
                """,
                (email.strip().lower(), plateforme),
            )
            ligne = cur.fetchone()
    if not ligne:
        return None
    chiffreur = _chiffreur_binance()
    if chiffreur is None:
        raise BinanceErreur("Le secret BINANCE_CLE_CHIFFREMENT n'est pas configuré sur le serveur.")
    try:
        return {
            "cle_api": dechiffrer_texte(ligne[0], chiffreur),
            "secret": dechiffrer_texte(ligne[1], chiffreur),
            "permissions": json.loads(ligne[2] or "{}"),
            "depuis": ligne[3],
        }
    except Exception:
        raise BinanceErreur(
            "Impossible de lire la clé enregistrée (le secret de chiffrement a changé). "
            "Déconnecte puis reconnecte Binance."
        )

def supprimer_connexion_plateforme(email, plateforme):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM platform_connections WHERE email = %s AND plateforme = %s",
                (email.strip().lower(), plateforme),
            )

def binance_portefeuille(cle_api, secret):
    """Soldes réels du compte Spot Binance valorisés en USD."""
    compte = binance_requete_signee("/api/v3/account", cle_api, secret, {"omitZeroBalances": "true"})
    try:
        prix = {p["symbol"]: float(p["price"]) for p in
                requests.get(f"{BINANCE_API_HOTES[0]}/api/v3/ticker/price", timeout=15).json()}
    except Exception:
        prix = {}
    lignes, total = valoriser_soldes_binance(compte.get("balances", []), prix)
    return {"lignes": lignes, "total_usd": total, "maj": datetime.now()}

def portefeuille_binance_utilisateur(email, forcer=False):
    """Portefeuille Binance de l'utilisateur connecté, gardé 60 secondes en mémoire.

    Retourne None si aucun compte Binance n'est connecté."""
    cache = st.session_state.get("_binance_cache")
    if cache and not forcer and cache.get("email") == email and \
            (datetime.now() - cache["donnees"]["maj"]).total_seconds() < 60:
        return cache["donnees"]
    connexion = charger_connexion_plateforme(email, "binance")
    if not connexion:
        st.session_state.pop("_binance_cache", None)
        return None
    donnees = binance_portefeuille(connexion["cle_api"], connexion["secret"])
    st.session_state["_binance_cache"] = {"email": email, "donnees": donnees}
    return donnees
