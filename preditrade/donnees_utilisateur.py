"""Compte démo, historique d'analyses et état persistant de l'utilisateur."""
import streamlit as st
from datetime import datetime
import json

from preditrade.base_de_donnees import get_db_connection


CAPITAL_DEMO_INITIAL = 10000.0

def _normaliser_portefeuille(portefeuille):
    """Ancien format {actif: quantité} -> {actif: {qty, pru, cat}}."""
    resultat = {}
    for nom, pos in (portefeuille or {}).items():
        if isinstance(pos, dict):
            if float(pos.get("qty", 0)) > 0:
                resultat[nom] = {"qty": float(pos["qty"]), "pru": float(pos.get("pru", 0)), "cat": pos.get("cat")}
        elif float(pos or 0) > 0:
            resultat[nom] = {"qty": float(pos), "pru": 0.0, "cat": None}
    return resultat

def charger_donnees_utilisateur(email):
    """Retourne (cash, portefeuille, opérations, historique) depuis la base."""
    email = email.strip().lower()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT cash, portfolio FROM demo_accounts WHERE email = %s", (email,))
            compte = cur.fetchone()
            cur.execute(
                """SELECT date, type, actif, quantite, prix, montant, gain FROM demo_operations
                   WHERE email = %s ORDER BY id""",
                (email,)
            )
            ops = cur.fetchall()
            cur.execute(
                "SELECT data FROM analysis_history WHERE email = %s ORDER BY id DESC LIMIT 500",
                (email,)
            )
            hist = cur.fetchall()

    if compte:
        cash = float(compte[0])
        try:
            portefeuille = _normaliser_portefeuille(json.loads(compte[1] or "{}"))
        except ValueError:
            portefeuille = {}
    else:
        cash, portefeuille = CAPITAL_DEMO_INITIAL, {}

    operations = [
        {"date": o[0], "type": o[1], "actif": o[2], "quantite": o[3],
         "prix": o[4], "montant": o[5], "gain": o[6]}
        for o in ops
    ]
    historique = []
    for (data,) in reversed(hist):
        try:
            historique.append(json.loads(data))
        except ValueError:
            pass
    return cash, portefeuille, operations, historique

def sauvegarder_compte_demo(email, cash, portefeuille, operation=None):
    """Enregistre le solde et les positions, et l'opération éventuelle, dans une même transaction."""
    maintenant = datetime.now().isoformat()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO demo_accounts (email, cash, portfolio, updated_at)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (email) DO UPDATE
                SET cash = EXCLUDED.cash, portfolio = EXCLUDED.portfolio, updated_at = EXCLUDED.updated_at
                """,
                (email.strip().lower(), float(cash), json.dumps(portefeuille), maintenant)
            )
            if operation:
                cur.execute(
                    """
                    INSERT INTO demo_operations (email, date, type, actif, quantite, prix, montant, gain)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (email.strip().lower(), operation["date"], operation["type"], operation["actif"],
                     operation["quantite"], operation["prix"], operation["montant"], operation.get("gain"))
                )

def reinitialiser_compte_demo(email):
    email = email.strip().lower()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM demo_operations WHERE email = %s", (email,))
            cur.execute(
                """
                INSERT INTO demo_accounts (email, cash, portfolio, updated_at)
                VALUES (%s, %s, '{}', %s)
                ON CONFLICT (email) DO UPDATE
                SET cash = EXCLUDED.cash, portfolio = '{}', updated_at = EXCLUDED.updated_at
                """,
                (email, CAPITAL_DEMO_INITIAL, datetime.now().isoformat())
            )

def enregistrer_analyse(email, entree):
    if not email:
        return
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO analysis_history (email, data, created_at) VALUES (%s, %s, %s)",
                    (email.strip().lower(), json.dumps(entree, default=str), datetime.now().isoformat())
                )
    except Exception as e:
        print(f"Erreur enregistrement de l'analyse : {e}")

# ============================================================
# ALERTES, NOTIFICATIONS ET PRÉFÉRENCES — PERSISTANCE EN BASE
# ============================================================
ETAT_PERSISTANT = ("notifications", "notification_preferences")

def charger_etat_utilisateur(email):
    """Recharge notifications et préférences depuis la base dans la session."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT cle, valeur FROM user_state WHERE email = %s",
                (email.strip().lower(),)
            )
            lignes = cur.fetchall()
    for cle, valeur in lignes:
        if cle in ETAT_PERSISTANT:
            try:
                st.session_state[cle] = json.loads(valeur)
            except ValueError:
                pass
    st.session_state["_etat_empreintes"] = {
        cle: json.dumps(st.session_state.get(cle), sort_keys=True, default=str)
        for cle in ETAT_PERSISTANT
    }

def synchroniser_etat_utilisateur(email):
    """Enregistre en base ce qui a changé depuis la dernière synchronisation."""
    if not email:
        return
    empreintes = st.session_state.setdefault("_etat_empreintes", {})
    for cle in ETAT_PERSISTANT:
        if cle not in st.session_state:
            continue
        valeur = json.dumps(st.session_state[cle], sort_keys=True, default=str)
        if empreintes.get(cle) == valeur:
            continue
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO user_state (email, cle, valeur, updated_at)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (email, cle) DO UPDATE
                        SET valeur = EXCLUDED.valeur, updated_at = EXCLUDED.updated_at
                        """,
                        (email.strip().lower(), cle, valeur, datetime.now().isoformat())
                    )
            empreintes[cle] = valeur
        except Exception as e:
            print(f"Erreur sauvegarde de {cle} : {e}")
