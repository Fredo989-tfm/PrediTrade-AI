"""Paiements CamPay (Mobile Money) et suivi des transactions."""
import streamlit as st
from datetime import datetime

from preditrade.base_de_donnees import get_db_connection
from preditrade.reglages import prolonger_premium, reglage_int


try:
    from campay.sdk import Client as CamPayClient
    CAMPAY_USERNAME=st.secrets.get("CAMPAY_USERNAME","").strip(); CAMPAY_PASSWORD=st.secrets.get("CAMPAY_PASSWORD","").strip(); CAMPAY_ENV=st.secrets.get("CAMPAY_ENV","DEV").strip().upper()
    if CAMPAY_ENV not in ["DEV","PROD"]: CAMPAY_ENV="DEV"
    if CAMPAY_USERNAME and CAMPAY_PASSWORD: campay=CamPayClient({"app_username":CAMPAY_USERNAME,"app_password":CAMPAY_PASSWORD,"environment":CAMPAY_ENV}); CAMPAY_OK=True
    else: campay=None; CAMPAY_OK=False
except: campay=None; CAMPAY_OK=False; CAMPAY_ENV="DEV"

# ============================================================
# PAIEMENTS CAMPAY — SUIVI DES TRANSACTIONS
# ============================================================

CAMPAY_STATUTS_REUSSIS = ("SUCCESSFUL", "SUCCESS", "COMPLETED")

CAMPAY_STATUTS_ECHEC = ("FAILED", "CANCELLED", "EXPIRED")

def enregistrer_paiement(reference, external_reference, email, montant):
    maintenant = datetime.now().isoformat()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO payments
                (reference, external_reference, email, amount, status, created_at, updated_at)
                VALUES (%s, %s, %s, %s, 'PENDING', %s, %s)
                ON CONFLICT (reference) DO NOTHING
                """,
                (reference, external_reference, email.strip().lower(), str(montant), maintenant, maintenant)
            )

def paiements_en_attente(email):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT reference, amount, created_at FROM payments
                WHERE email = %s AND status = 'PENDING'
                ORDER BY created_at DESC
                """,
                (email.strip().lower(),)
            )
            return cur.fetchall()

def mettre_a_jour_paiement(reference, statut):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE payments SET status = %s, updated_at = %s WHERE reference = %s",
                (statut, datetime.now().isoformat(), reference)
            )

def verifier_paiement(reference, email):
    """Interroge CamPay et active le Premium si le paiement est confirmé.

    Retourne le statut CamPay normalisé : SUCCESSFUL, FAILED ou PENDING.
    """
    if not campay:
        return "PENDING"
    try:
        res = campay.get_transaction_status({"reference": reference})
    except Exception as e:
        print(f"Erreur statut CamPay {reference} : {e}")
        return "PENDING"

    statut = str(res.get("status", "")).upper() if isinstance(res, dict) else ""

    if statut in CAMPAY_STATUTS_REUSSIS:
        mettre_a_jour_paiement(reference, "SUCCESSFUL")
        nouvelle_fin = prolonger_premium(email, reglage_int("premium_duree_jours"))
        if st.session_state.get("user_email", "").strip().lower() == email.strip().lower():
            st.session_state.is_premium = True
            st.session_state.premium_until = nouvelle_fin
        return "SUCCESSFUL"

    if statut in CAMPAY_STATUTS_ECHEC:
        mettre_a_jour_paiement(reference, "FAILED")
        return "FAILED"

    return "PENDING"

def verifier_paiements_en_attente(email):
    """Vérifie tous les paiements encore en attente d'un utilisateur."""
    if not email or not campay:
        return False
    premium_active = False
    try:
        for reference, _montant, _date in paiements_en_attente(email):
            if verifier_paiement(reference, email) == "SUCCESSFUL":
                premium_active = True
    except Exception as e:
        print(f"Erreur vérification des paiements : {e}")
    return premium_active
