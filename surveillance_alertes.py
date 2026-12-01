"""Surveillance automatique des marchés — PrediTrade AI.

Lancé toutes les 15 minutes sur le serveur (minuteur systemd, voir
deploiement/surveillance-alertes.md). Pour chaque utilisateur qui a installé
l'application Android, il analyse ses actifs suivis avec SES préférences
d'alerte, exactement comme le bouton « Vérifier les marchés maintenant »,
enregistre les nouvelles alertes dans son compte et envoie les urgentes et
importantes sur son téléphone.

Il réutilise les fonctions du paquet preditrade/ sans lancer l'interface Streamlit.

Usage (depuis le dossier de l'application, pour trouver .streamlit/secrets.toml) :
    .venv/bin/python surveillance_alertes.py            # un passage
    .venv/bin/python surveillance_alertes.py --test     # affiche sans envoyer ni enregistrer
"""
import ast
import functools
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import psycopg
import requests
import streamlit

PAQUET = Path(__file__).resolve().parent / "preditrade"

# Fonctions de preditrade/ nécessaires (avec leurs dépendances) et constantes
FONCTIONS = {
    "get_database_url", "get_db_connection",
    "_lire_reglages_base", "reglage", "reglage_bool", "_date_ou_none", "premium_actif",
    "proxy_url", "charger_donnees", "indicateurs", "prediscore", "detecter_regime_marche",
    "selectionner_technique", "generer_plan_trade", "selectionner_approche",
    "niveau_urgence_alerte", "initialiser_notifications", "ajouter_notification",
    "scanner_notifications_complet",
    "_firebase_app", "envoyer_push", "supprimer_jeton_push",
}
CONSTANTES = {"ASSETS", "PROXY", "REGLAGES_DEFAUT"}


class _SessionState(dict):
    """Remplace st.session_state : un simple dictionnaire accessible par attribut."""

    def __getattr__(self, cle):
        try:
            return self[cle]
        except KeyError as e:
            raise AttributeError(cle) from e

    def __setattr__(self, cle, valeur):
        self[cle] = valeur


class _StProxy:
    """Module streamlit avec une session à nous (pas d'interface hors `streamlit run`)."""

    def __init__(self):
        self.session_state = _SessionState()

    def __getattr__(self, nom):
        return getattr(streamlit, nom)


def charger_app():
    """Charge les fonctions et constantes utiles de preditrade/ dans un espace de noms."""
    st = _StProxy()
    ns = {
        "st": st, "requests": requests, "hashlib": hashlib, "hmac": hmac, "urllib": urllib,
        "pd": pd, "np": np, "datetime": datetime, "timedelta": timedelta, "time": time,
        "json": json, "os": os, "psycopg": psycopg,
    }
    trouvees = set()
    for fichier in sorted(PAQUET.glob("*.py")):
        arbre = ast.parse(fichier.read_text(encoding="utf-8"))
        for noeud in arbre.body:
            if isinstance(noeud, ast.FunctionDef) and noeud.name in FONCTIONS:
                noeud.decorator_list = []  # pas de cache Streamlit hors interface
                exec(compile(ast.Module([noeud], []), str(fichier), "exec"), ns)
                trouvees.add(noeud.name)
            elif isinstance(noeud, ast.Assign) and any(
                isinstance(c, ast.Name) and c.id in CONSTANTES for c in noeud.targets
            ):
                exec(compile(ast.Module([noeud], []), str(fichier), "exec"), ns)
    manquantes = FONCTIONS - trouvees
    if manquantes:
        raise RuntimeError(f"Fonctions introuvables dans preditrade/ : {sorted(manquantes)}")
    # Un actif suivi par plusieurs utilisateurs n'est téléchargé qu'une fois par passage
    ns["charger_donnees"] = functools.lru_cache(maxsize=256)(ns["charger_donnees"])
    return ns, st


def utilisateurs_a_surveiller(app):
    """Utilisateurs ayant au moins un téléphone enregistré, avec leur statut Premium."""
    with app["get_db_connection"]() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT u.email, u.premium, u.premium_until, u.trial_until
                FROM users u JOIN push_tokens p ON p.email = u.email
                """
            )
            lignes = cur.fetchall()
    resultat = []
    for email, premium, premium_until, trial_until in lignes:
        utilisateur = {"email": email, "premium": bool(premium), "premium_until": premium_until}
        essai = app["_date_ou_none"](trial_until)
        est_premium = app["premium_actif"](utilisateur) or bool(essai and essai > datetime.now())
        resultat.append((email, est_premium))
    return resultat


def lire_etat(app, email):
    with app["get_db_connection"]() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT cle, valeur FROM user_state WHERE email = %s AND cle IN ('notifications', 'notification_preferences')",
                (email,),
            )
            lignes = cur.fetchall()
    etat = {}
    for cle, valeur in lignes:
        try:
            etat[cle] = json.loads(valeur)
        except ValueError:
            pass
    return etat


def enregistrer_notifications(app, email, notifications):
    with app["get_db_connection"]() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO user_state (email, cle, valeur, updated_at)
                VALUES (%s, 'notifications', %s, %s)
                ON CONFLICT (email, cle) DO UPDATE
                SET valeur = EXCLUDED.valeur, updated_at = EXCLUDED.updated_at
                """,
                (email, json.dumps(notifications, sort_keys=True, default=str), datetime.now().isoformat()),
            )


def noter_passage(app, resume):
    """Trace le dernier passage, affichée dans Administration."""
    with app["get_db_connection"]() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO app_settings (cle, valeur, updated_at) VALUES ('surveillance_dernier_passage', %s, %s)
                ON CONFLICT (cle) DO UPDATE SET valeur = EXCLUDED.valeur, updated_at = EXCLUDED.updated_at
                """,
                (resume, datetime.now().isoformat()),
            )


def surveiller(test=False, charge=None):
    """Un passage de surveillance. `charge` permet aux tests de fournir (app, st)."""
    app, st = charge or charger_app()
    if test:
        app["envoyer_push"] = lambda email, titre, message: print(f"  [test] push à {email} : {titre} — {message}") or 0

    if not app["reglage_bool"]("alertes_auto"):
        print("Surveillance automatique désactivée dans Administration.")
        return 0

    gratuit_autorise = app["reglage_bool"]("gratuit_alertes_auto")
    utilisateurs = utilisateurs_a_surveiller(app)
    nb_alertes = nb_utilisateurs = 0

    for email, est_premium in utilisateurs:
        if not (est_premium or gratuit_autorise):
            continue
        nb_utilisateurs += 1
        etat = lire_etat(app, email)
        st.session_state.clear()
        st.session_state["user_email"] = email
        if "notifications" in etat:
            st.session_state["notifications"] = etat["notifications"]
        if "notification_preferences" in etat:
            st.session_state["notification_preferences"] = etat["notification_preferences"]
        avant = json.dumps(st.session_state.get("notifications", []), sort_keys=True, default=str)
        try:
            nouvelles = app["scanner_notifications_complet"]()
        except Exception as e:
            print(f"Erreur surveillance de {email} : {e}")
            continue
        apres = st.session_state.get("notifications", [])
        nb_alertes += len(nouvelles)
        for alerte in nouvelles:
            print(f"  {email} : {alerte.get('Actif')} {alerte.get('Signal')} {alerte.get('Score')}/100")
        if not test and json.dumps(apres, sort_keys=True, default=str) != avant:
            enregistrer_notifications(app, email, apres)

    resume = f"{datetime.now():%d/%m/%Y %H:%M} — {nb_utilisateurs} utilisateur(s) surveillé(s), {nb_alertes} nouvelle(s) alerte(s)"
    print(resume)
    if not test:
        noter_passage(app, resume)
    return nb_alertes


if __name__ == "__main__":
    surveiller(test="--test" in sys.argv)
