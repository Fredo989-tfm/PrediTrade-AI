"""Comptes utilisateurs : création, mots de passe, codes e-mail, sessions, essai Premium."""
import streamlit as st
import hashlib
from datetime import datetime, timedelta
import hmac
import bcrypt
import psycopg
import smtplib
import secrets
from email.message import EmailMessage

from preditrade.base_de_donnees import get_db_connection
from preditrade.reglages import _date_ou_none, premium_actif, reglage_int


def create_user(email, password):
    email = email.strip().lower()

    if not email or not password:
        return False, "Email et mot de passe obligatoires."

    password_hash = hash_password(password)
    trial_until = (datetime.now() + timedelta(days=reglage_int("essai_jours"))).isoformat()

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users
                    (email, password_hash, premium, trial_until, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        email,
                        password_hash,
                        False,
                        trial_until,
                        datetime.now().isoformat()
                    )
                )

        return True, "Compte créé avec succès."

    except psycopg.errors.UniqueViolation:
        return False, "Un compte existe déjà avec cet email."

    except Exception:
        return False, (
            "Impossible de créer le compte. "
            "Vérifie la configuration de la base de données."
        )

def authenticate_user(email, password):
    email = email.strip().lower()

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT email, password_hash, premium, trial_until
                FROM users
                WHERE email = %s
                """,
                (email,)
            )
            user = cur.fetchone()

    if not user:
        return None

    valide, a_migrer = verify_password(password, user[1])
    if not valide:
        return None

    if a_migrer:
        # Migration transparente de l'ancien hachage SHA-256 vers bcrypt
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "UPDATE users SET password_hash = %s WHERE email = %s",
                        (hash_password(password), email)
                    )
        except Exception as e:
            print(f"Migration du mot de passe impossible : {e}")

    return {
        "email": user[0],
        "premium": bool(user[2]),
        "trial_until": user[3]
    }

def get_user(email):
    email = email.strip().lower()

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT email, premium, trial_until, premium_until
                FROM users
                WHERE email = %s
                """,
                (email,)
            )
            user = cur.fetchone()

    if not user:
        return None

    return {
        "email": user[0],
        "premium": bool(user[1]),
        "trial_until": user[2],
        "premium_until": user[3]
    }

def update_password(email, password):
    """Remplace le mot de passe d'un utilisateur (haché avec bcrypt)."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET password_hash = %s WHERE email = %s",
                (hash_password(password), email.strip().lower())
            )
            return cur.rowcount == 1

def set_user_premium(email, premium=True):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE users
                SET premium = %s
                WHERE email = %s
                """,
                (bool(premium), email.strip().lower())
            )

def load_users():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT email, premium, trial_until FROM users"
            )
            rows = cur.fetchall()

    users = {}
    for email, premium, trial_until in rows:
        users[email] = {
            "premium": bool(premium),
            "trial_until": trial_until
        }

    return users

def save_users(users):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            for email, data in users.items():
                cur.execute(
                    """
                    UPDATE users
                    SET premium = %s, trial_until = %s
                    WHERE email = %s
                    """,
                    (
                        bool(data.get("premium", False)),
                        data.get("trial_until"),
                        email.strip().lower()
                    )
                )

def hash_password(pw):
    """Hache un mot de passe avec bcrypt (sel aléatoire inclus)."""
    return bcrypt.hashpw(str(pw).encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def hash_password_legacy(pw):
    """Ancien hachage SHA-256 sans sel, conservé uniquement pour migrer les comptes existants."""
    return hashlib.sha256(str(pw).encode()).hexdigest()

def verify_password(pw, stored_hash):
    """Vérifie un mot de passe. Retourne (valide, doit_etre_rehache)."""
    if not stored_hash:
        return False, False
    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(str(pw).encode("utf-8"), stored_hash.encode("utf-8")), False
        except ValueError:
            return False, False
    valide = hmac.compare_digest(stored_hash, hash_password_legacy(pw))
    return valide, valide

def envoyer_code_verification(email, code):
    """Envoie un code de vérification à usage unique par Gmail."""
    try:
        smtp_email = st.secrets["SMTP_EMAIL"]
        smtp_password = st.secrets["SMTP_PASSWORD"]
        smtp_server = st.secrets.get(
            "SMTP_SERVER", "smtp.gmail.com"
        )
        smtp_port = int(st.secrets.get("SMTP_PORT", 587))

        message = EmailMessage()
        message["Subject"] = "Votre code de sécurité PrediTrade AI"
        message["From"] = smtp_email
        message["To"] = email
        message.set_content(
            f"""Bonjour,

Votre code de vérification PrediTrade AI est : {code}

Ce code expire dans 10 minutes et ne peut être utilisé qu'une fois.

Si vous n'êtes pas à l'origine de cette demande,
vous pouvez ignorer cet e-mail.

L'équipe PrediTrade AI
"""
        )

        with smtplib.SMTP(smtp_server, smtp_port, timeout=20) as serveur:
            serveur.starttls()
            serveur.login(smtp_email, smtp_password)
            serveur.send_message(message)

        return True, "Code envoyé."

    except Exception:
        return False, (
            "Impossible d'envoyer le code. Vérifiez les Secrets "
            "Streamlit et la configuration Gmail."
        )

def demarrer_verification(email, utilisateur, action="login"):
    """Crée un code temporaire et déclenche son envoi."""
    code = f"{secrets.randbelow(1000000):06d}"

    succes, message = envoyer_code_verification(email, code)

    if not succes:
        return False, message

    st.session_state["otp_email"] = email.strip().lower()
    st.session_state["otp_hash"] = hashlib.sha256(
        code.encode()
    ).hexdigest()
    st.session_state["otp_expiration"] = (
        datetime.now() + timedelta(minutes=10)
    )
    st.session_state["otp_tentatives"] = 0
    st.session_state["otp_utilisateur"] = utilisateur
    st.session_state["otp_action"] = action
    st.session_state["otp_en_attente"] = True

    return True, "Code envoyé à votre adresse e-mail."

# ============================================================
# SESSIONS PERSISTANTES (rester connecté après un rafraîchissement)
# ============================================================
SESSION_COOKIE = "pt_session"

SESSION_DUREE_JOURS = 30

def _hash_token(token):
    return hashlib.sha256(str(token).encode()).hexdigest()

def creer_session_persistante(email):
    """Crée un jeton de session aléatoire ; seule son empreinte est stockée en base."""
    token = secrets.token_urlsafe(32)
    maintenant = datetime.now()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE expires_at < %s", (maintenant.isoformat(),))
            cur.execute(
                "INSERT INTO sessions (token_hash, email, expires_at, created_at) VALUES (%s, %s, %s, %s)",
                (_hash_token(token), email.strip().lower(),
                 (maintenant + timedelta(days=SESSION_DUREE_JOURS)).isoformat(), maintenant.isoformat())
            )
    return token

def restaurer_session(token):
    """Retourne l'utilisateur lié à un jeton valide, sinon None."""
    if not token:
        return None
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT u.email, u.premium, u.trial_until
                FROM sessions s JOIN users u ON u.email = s.email
                WHERE s.token_hash = %s AND s.expires_at > %s
                """,
                (_hash_token(token), datetime.now().isoformat())
            )
            ligne = cur.fetchone()
    if not ligne:
        return None
    return {"email": ligne[0], "premium": bool(ligne[1]), "trial_until": ligne[2]}

def supprimer_toutes_les_sessions(email):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE email = %s", (email.strip().lower(),))
            return cur.rowcount

def supprimer_session(token):
    if not token:
        return
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE token_hash = %s", (_hash_token(token),))

def demarrer_verification_factice(email, action="reset"):
    """Affiche l'écran de code sans rien envoyer, pour ne pas révéler
    si une adresse possède un compte. Aucun code ne pourra être validé."""
    st.session_state["otp_email"] = email.strip().lower()
    st.session_state["otp_hash"] = secrets.token_hex(32)
    st.session_state["otp_expiration"] = datetime.now() + timedelta(minutes=10)
    st.session_state["otp_tentatives"] = 0
    st.session_state["otp_utilisateur"] = None
    st.session_state["otp_action"] = action
    st.session_state["otp_en_attente"] = True

def trial_active():
    t=st.session_state.get("trial_until")
    if not t: return False
    if isinstance(t,str):
        try: t=datetime.fromisoformat(t); st.session_state.trial_until=t
        except: return False
    return datetime.now()<t

def actualiser_statut_premium():
    email = st.session_state.get("user_email", "").strip().lower()

    if not email:
        st.session_state.is_premium = False
        return False

    try:
        user = get_user(email)

        if user:
            st.session_state.premium_until = _date_ou_none(user.get("premium_until"))

            if premium_actif(user):
                st.session_state.is_premium = True
                return True

    except Exception as e:
        print(f"Erreur vérification Premium : {e}")

    if trial_active():
        st.session_state.is_premium = True
        return True

    st.session_state.is_premium = False
    return False
