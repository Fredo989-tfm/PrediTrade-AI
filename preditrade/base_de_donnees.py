"""Connexion PostgreSQL et création des tables."""
import streamlit as st
import os
import psycopg


def get_database_url():
    """Récupère l'URL PostgreSQL depuis Streamlit Secrets ou l'environnement."""
    try:
        url = st.secrets.get("DATABASE_URL")
        if url:
            return url
    except Exception:
        pass

    url = os.environ.get("DATABASE_URL")
    if url:
        return url

    raise RuntimeError(
        "DATABASE_URL manquante. Configure-la dans les Secrets de Streamlit."
    )

def get_db_connection():
    """Ouvre une connexion à la base PostgreSQL Neon."""
    return psycopg.connect(get_database_url())

def init_db():
    """Crée la table utilisateurs si elle n'existe pas."""
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id BIGSERIAL PRIMARY KEY,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    premium BOOLEAN NOT NULL DEFAULT FALSE,
                    trial_until TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS premium_until TEXT")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_admin BOOLEAN NOT NULL DEFAULT FALSE")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS app_settings (
                    cle TEXT PRIMARY KEY,
                    valeur TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS demo_accounts (
                    email TEXT PRIMARY KEY,
                    cash DOUBLE PRECISION NOT NULL,
                    portfolio TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS demo_operations (
                    id BIGSERIAL PRIMARY KEY,
                    email TEXT NOT NULL,
                    date TEXT NOT NULL,
                    type TEXT NOT NULL,
                    actif TEXT NOT NULL,
                    quantite DOUBLE PRECISION NOT NULL,
                    prix DOUBLE PRECISION NOT NULL,
                    montant DOUBLE PRECISION NOT NULL,
                    gain DOUBLE PRECISION
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS analysis_history (
                    id BIGSERIAL PRIMARY KEY,
                    email TEXT NOT NULL,
                    data TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS push_tokens (
                    token TEXT PRIMARY KEY,
                    email TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_state (
                    email TEXT NOT NULL,
                    cle TEXT NOT NULL,
                    valeur TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (email, cle)
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    token_hash TEXT PRIMARY KEY,
                    email TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    reference TEXT PRIMARY KEY,
                    external_reference TEXT NOT NULL,
                    email TEXT NOT NULL,
                    amount TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'PENDING',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS platform_connections (
                    email TEXT NOT NULL,
                    plateforme TEXT NOT NULL,
                    api_key_chiffree TEXT NOT NULL,
                    secret_chiffre TEXT NOT NULL,
                    permissions TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (email, plateforme)
                )
            """)
