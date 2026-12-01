"""Réglages modifiables depuis l'Administration, statut Premium, quotas."""
import streamlit as st
from datetime import datetime, timedelta

from preditrade.base_de_donnees import get_db_connection


# ============================================================
# RÉGLAGES MODIFIABLES DEPUIS LE BACK-OFFICE
# ============================================================
REGLAGES_DEFAUT = {
    "premium_prix_xaf": "5000",          # Prix de l'abonnement Premium
    "premium_duree_jours": "30",         # Durée d'un abonnement payé
    "essai_jours": "3",                  # Essai Premium offert à l'inscription
    "gratuit_analyses_par_jour": "3",    # Analyses IA par jour en version gratuite
    "gratuit_assistant_ia": "1",         # Assistant IA accessible en gratuit (1 = oui)
    "gratuit_scanner": "0",              # Scanner accessible en gratuit (1 = oui)
    "alertes_auto": "1",                 # Surveillance automatique toutes les 15 min (surveillance_alertes.py)
    "gratuit_alertes_auto": "1",         # Alertes automatiques aussi pour les comptes gratuits
}

@st.cache_data(ttl=60, show_spinner=False)
def _lire_reglages_base():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT cle, valeur FROM app_settings")
            return dict(cur.fetchall())

def reglage(cle):
    """Valeur d'un réglage (base, sinon valeur par défaut)."""
    try:
        valeurs = _lire_reglages_base()
    except Exception as e:
        print(f"Erreur lecture des réglages : {e}")
        valeurs = {}
    return valeurs.get(cle, REGLAGES_DEFAUT[cle])

def reglage_int(cle):
    try:
        return int(float(reglage(cle)))
    except (TypeError, ValueError):
        return int(REGLAGES_DEFAUT[cle])

def reglage_bool(cle):
    return str(reglage(cle)).strip().lower() in ("1", "true", "oui", "yes")

def sauver_reglages(valeurs):
    maintenant = datetime.now().isoformat()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            for cle, valeur in valeurs.items():
                if cle not in REGLAGES_DEFAUT:
                    continue
                cur.execute(
                    """
                    INSERT INTO app_settings (cle, valeur, updated_at) VALUES (%s, %s, %s)
                    ON CONFLICT (cle) DO UPDATE SET valeur = EXCLUDED.valeur, updated_at = EXCLUDED.updated_at
                    """,
                    (cle, str(valeur), maintenant)
                )
    _lire_reglages_base.clear()

def _date_ou_none(valeur):
    if not valeur:
        return None
    if isinstance(valeur, datetime):
        return valeur
    try:
        return datetime.fromisoformat(str(valeur))
    except ValueError:
        return None

def premium_actif(utilisateur):
    """Premium payé et non expiré. Un ancien Premium sans date reste actif."""
    if not utilisateur or not utilisateur.get("premium"):
        return False
    fin = _date_ou_none(utilisateur.get("premium_until"))
    return fin is None or fin > datetime.now()

def prolonger_premium(email, jours):
    """Ajoute des jours de Premium à partir d'aujourd'hui, ou de la fin de l'abonnement en cours."""
    email = email.strip().lower()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT premium, premium_until FROM users WHERE email = %s", (email,))
            ligne = cur.fetchone()
            if not ligne:
                return None
            fin_actuelle = _date_ou_none(ligne[1]) if ligne[0] else None
            depart = max(datetime.now(), fin_actuelle) if fin_actuelle else datetime.now()
            nouvelle_fin = depart + timedelta(days=int(jours))
            cur.execute(
                "UPDATE users SET premium = TRUE, premium_until = %s WHERE email = %s",
                (nouvelle_fin.isoformat(), email)
            )
    return nouvelle_fin

def retirer_premium(email):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET premium = FALSE, premium_until = NULL WHERE email = %s",
                (email.strip().lower(),)
            )

def est_admin(email):
    """Admin si l'e-mail est dans le secret ADMIN_EMAILS ou marqué admin en base."""
    email = (email or "").strip().lower()
    if not email:
        return False
    try:
        admins = [e.strip().lower() for e in str(st.secrets.get("ADMIN_EMAILS", "")).split(",") if e.strip()]
    except Exception:
        admins = []
    if email in admins:
        return True
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT is_admin FROM users WHERE email = %s", (email,))
                ligne = cur.fetchone()
        return bool(ligne and ligne[0])
    except Exception:
        return False

def analyses_du_jour(email):
    debut = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT count(*) FROM analysis_history WHERE email = %s AND created_at >= %s",
                (email.strip().lower(), debut)
            )
            return int(cur.fetchone()[0])
