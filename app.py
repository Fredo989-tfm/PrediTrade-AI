import streamlit as st, requests, hashlib, urllib.parse, pandas as pd, numpy as np
import html, re
import streamlit.components.v1 as components
import extra_streamlit_components as stx
from datetime import datetime, timedelta
import plotly.graph_objects as go, hmac
import time
import bcrypt
cookie_manager = stx.CookieManager()



def _usd(valeur, decimales=2, signe=False):
    """Montant au format français : 10 000,00 $"""
    try:
        valeur = float(valeur)
    except (TypeError, ValueError):
        return "—"
    texte = f"{valeur:+,.{decimales}f}" if signe else f"{valeur:,.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",") + " $"


APP_VERSION="5.0.0"

FICHIER_LOGO = "IMG-20260810-WA1501.jpg"

@st.cache_data(show_spinner=False)
def logo_html(classe):
    """Logo PrediTrade intégré en HTML ; carré « PT » si l'image est absente."""
    try:
        import base64, io
        from PIL import Image
        image = Image.open(FICHIER_LOGO).convert("RGB")
        image.thumbnail((260, 260))
        tampon = io.BytesIO()
        image.save(tampon, format="JPEG", quality=85)
        donnees = base64.b64encode(tampon.getvalue()).decode()
        return f'<img class="{classe} pt-logo-img" src="data:image/jpeg;base64,{donnees}" alt="PrediTrade AI">'
    except Exception:
        return f'<div class="{classe}">PT</div>'
import sqlite3
# --- PREDITRADE AI — THÈME DE L'INTERFACE ---
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Inter:wght@400;500;600;700&display=swap');

/* =========================================================
   PREDITRADE AI — THÈME « TERMINAL SOBRE »
   Couleurs : fond #0A0E13 · surfaces #111922 · bordures #1F2A36
   Accent unique #2DD4BF · hausse #34D399 · baisse #F87171
   ========================================================= */

:root {
    --pt-bg: #0A0E13;
    --pt-sidebar: #0D131A;
    --pt-surface: #111922;
    --pt-surface-2: #16212C;
    --pt-border: #1F2A36;
    --pt-text: #E6EDF3;
    --pt-text-2: #B6C2CF;
    --pt-muted: #8D9AA8;
    --pt-accent: #2DD4BF;
    --pt-accent-ink: #04201C;
    --pt-up: #34D399;
    --pt-down: #F87171;
    --pt-warn: #FBBF24;
    --pt-mono: "IBM Plex Mono", ui-monospace, monospace;
}

/* ---------- BASE ---------- */
.stApp {
    background: var(--pt-bg) !important;
    color: var(--pt-text) !important;
}
html, body, .stApp, .stMarkdown, button, input, textarea, select {
    font-family: "Inter", "Segoe UI", system-ui, sans-serif !important;
}
/* Les icônes Material de Streamlit gardent leur police */
[data-testid="stIconMaterial"], .material-symbols-rounded {
    font-family: "Material Symbols Rounded" !important;
}
header[data-testid="stHeader"] {
    background: transparent !important;
}
.block-container {
    max-width: 1320px !important;
    padding-top: 1.6rem !important;
    padding-bottom: 3rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
}
p, li { color: var(--pt-text-2); }
a { color: #5EEAD4 !important; }
hr { border-color: var(--pt-border) !important; }

h1, h2, h3, h4 {
    color: var(--pt-text) !important;
    letter-spacing: -0.02em;
}
h1 { font-size: 1.6rem !important; font-weight: 700 !important; }
h2 { font-size: 1.25rem !important; font-weight: 650 !important; }
h3 { font-size: 1.05rem !important; font-weight: 600 !important; }
h4 { font-size: 15px !important; font-weight: 600 !important; padding: 0 0 6px !important; }
[data-testid="stCaptionContainer"], .stCaption { color: var(--pt-muted) !important; }

/* ---------- BARRE LATÉRALE ---------- */
section[data-testid="stSidebar"] {
    background: var(--pt-sidebar) !important;
    border-right: 1px solid var(--pt-border) !important;
}
section[data-testid="stSidebar"] > div { background: transparent !important; }
section[data-testid="stSidebar"] .block-container,
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
    padding-top: 1rem !important;
    padding-left: 0.9rem !important;
    padding-right: 0.9rem !important;
}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.15rem !important; }

.pt-brand { display: flex; align-items: center; gap: 10px; padding: 4px 6px 14px; }
.pt-brand-logo {
    width: 34px; height: 34px; border-radius: 9px;
    background: var(--pt-accent); color: var(--pt-accent-ink);
    display: flex; align-items: center; justify-content: center;
    font-weight: 700; font-size: 14px; flex: none;
}
.pt-brand-name { color: var(--pt-text); font-weight: 700; font-size: 15px; line-height: 1.2; }
.pt-brand-sub { color: var(--pt-muted); font-size: 11px; }

.pt-nav-title {
    font-size: 11px; font-weight: 600; letter-spacing: 0.08em;
    color: var(--pt-muted); padding: 16px 10px 6px;
}
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
section[data-testid="stSidebar"] div[data-testid="stElementContainer"]:has(.pt-nav-title) { height: auto !important; min-height: 36px; }

/* Boutons de navigation : plats, alignés à gauche */
section[data-testid="stSidebar"] .stButton > button {
    justify-content: flex-start !important;
    text-align: left !important;
    background: transparent !important;
    border: 0 !important;
    box-shadow: none !important;
    color: var(--pt-text-2) !important;
    font-weight: 500 !important;
    min-height: 38px !important;
    padding: 6px 10px !important;
    border-radius: 8px !important;
    transform: none !important;
}
section[data-testid="stSidebar"] .stButton > button > div { justify-content: flex-start !important; }
section[data-testid="stSidebar"] .stButton > button:hover {
    background: var(--pt-surface) !important;
    color: var(--pt-text) !important;
}
section[data-testid="stSidebar"] .stButton > button[kind="primary"],
section[data-testid="stSidebar"] .stButton > button[data-testid="stBaseButton-primary"] {
    background: var(--pt-surface-2) !important;
    color: var(--pt-text) !important;
    font-weight: 600 !important;
}
section[data-testid="stSidebar"] .stButton > button p { color: inherit !important; font-size: 14px !important; }

.pt-side-card {
    background: var(--pt-surface); border: 1px solid var(--pt-border);
    border-radius: 10px; padding: 11px 12px; margin: 16px 0 8px;
}
.pt-side-card-row { display: flex; justify-content: space-between; align-items: center; font-size: 12px; color: var(--pt-muted); }
.pt-side-card-row b { color: var(--pt-accent); font-weight: 600; }
.pt-progress { height: 4px; background: var(--pt-border); border-radius: 2px; margin-top: 8px; overflow: hidden; }
.pt-progress > div { height: 4px; background: var(--pt-accent); border-radius: 2px; }
.pt-side-legal { font-size: 11px; line-height: 1.5; color: var(--pt-muted); padding: 6px 4px 10px; }

img.pt-logo-img { object-fit: cover; padding: 0; background: #0D1A2E; }
.pt-auth-head img.pt-logo-img { width: 120px; height: auto; border-radius: 12px; }
.pt-brand img.pt-logo-img { width: 46px; height: auto; border-radius: 8px; }

/* ---------- EN-TÊTE ---------- */
.pt-user-chip {
    display: flex; align-items: center; justify-content: flex-end; gap: 8px;
    font-size: 13px; color: var(--pt-text); min-height: 40px; flex-wrap: wrap;
}
.pt-avatar {
    width: 30px; height: 30px; border-radius: 7px; background: var(--pt-surface-2);
    display: inline-flex; align-items: center; justify-content: center; font-weight: 600; font-size: 12px;
}
.pt-badge {
    font-size: 10px; font-weight: 700; letter-spacing: 0.04em;
    padding: 2px 7px; border-radius: 4px; background: var(--pt-accent); color: var(--pt-accent-ink);
}
.pt-badge-free { background: var(--pt-surface-2); color: var(--pt-text-2); }
.pt-header-sep { border-bottom: 1px solid var(--pt-border); margin: 6px 0 18px; }

/* Bandeaux */
.pt-banner {
    display: flex; gap: 10px; align-items: center; border-radius: 10px;
    padding: 10px 14px; font-size: 13px; margin-bottom: 14px;
}
.pt-banner-demo { background: #0F1E1C; border: 1px solid #17403A; color: #A7F3D0; }
.pt-banner-real { background: #241B0A; border: 1px solid #4A3A12; color: #FDE68A; }

/* ---------- CARTES ---------- */
.pt-card {
    background: var(--pt-surface); border: 1px solid var(--pt-border);
    border-radius: 12px; padding: 16px 18px; height: 100%;
}
.pt-card h4 { margin: 0 0 10px; font-size: 15px !important; font-weight: 600; }
.pt-kpi-label { font-size: 12px; color: var(--pt-muted); font-weight: 500; }
.pt-kpi-value { font-family: var(--pt-mono); font-size: 24px; font-weight: 600; color: var(--pt-text); margin-top: 6px; }
.pt-kpi-sub { font-size: 12px; color: var(--pt-muted); margin-top: 4px; }
.pt-up { color: var(--pt-up) !important; }
.pt-down { color: var(--pt-down) !important; }
.pt-warn { color: var(--pt-warn) !important; }
.pt-mono { font-family: var(--pt-mono); }

.pt-score { display: flex; align-items: center; gap: 16px; }
.pt-ring {
    width: 92px; height: 92px; border-radius: 50%; flex: none;
    display: flex; align-items: center; justify-content: center;
}
.pt-ring > div {
    width: 74px; height: 74px; border-radius: 50%; background: var(--pt-surface);
    display: flex; align-items: center; justify-content: center;
    font-family: var(--pt-mono); font-size: 24px; font-weight: 600; color: var(--pt-text);
}
.pt-signal { font-size: 18px; font-weight: 700; }
.pt-factors { margin: 12px 0 0; padding: 0; list-style: none; }
.pt-factors li {
    display: flex; justify-content: space-between; gap: 10px;
    font-size: 13px; padding: 7px 0; border-top: 1px solid #18222D;
}
.pt-factors li span:last-child { font-weight: 600; }

.pt-alert { display: flex; gap: 10px; align-items: flex-start; padding: 8px 0; }
.pt-dot { width: 8px; height: 8px; border-radius: 4px; margin-top: 6px; flex: none; }
.pt-alert-title { font-weight: 600; font-size: 13px; color: var(--pt-text); }
.pt-alert-meta { font-size: 12px; color: var(--pt-muted); margin-top: 2px; }
.pt-empty { font-size: 13px; color: var(--pt-muted); padding: 6px 0; }

/* Conteneurs à bordure de Streamlit */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--pt-surface);
    border-color: var(--pt-border) !important;
    border-radius: 12px !important;
}

/* ---------- WIDGETS STREAMLIT ---------- */
div[data-testid="stMetric"] {
    background: var(--pt-surface) !important;
    border: 1px solid var(--pt-border) !important;
    border-radius: 12px !important;
    padding: 14px 16px !important;
}
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p {
    color: var(--pt-muted) !important; font-size: 12px !important; font-weight: 500 !important;
}
div[data-testid="stMetricValue"] {
    color: var(--pt-text) !important; font-family: var(--pt-mono) !important;
    font-size: 22px !important; font-weight: 600 !important;
}

.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    border-radius: 9px !important;
    border: 1px solid var(--pt-border) !important;
    background: var(--pt-surface) !important;
    color: var(--pt-text) !important;
    font-weight: 600 !important;
    min-height: 42px;
    transition: background 0.15s ease, border-color 0.15s ease !important;
}
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover {
    border-color: #2A5A53 !important;
    background: var(--pt-surface-2) !important;
}
.stButton > button[kind="primary"], .stButton > button[data-testid="stBaseButton-primary"],
.stFormSubmitButton > button[kind="primaryFormSubmit"] {
    background: var(--pt-accent) !important;
    border-color: var(--pt-accent) !important;
    color: var(--pt-accent-ink) !important;
}
.stButton > button[kind="primary"] p, .stButton > button[data-testid="stBaseButton-primary"] p { color: var(--pt-accent-ink) !important; }
.stButton > button[kind="primary"]:hover, .stButton > button[data-testid="stBaseButton-primary"]:hover {
    background: #5EEAD4 !important; border-color: #5EEAD4 !important;
}

div[data-baseweb="select"] > div,
div[data-testid="stTextInput"] input,
div[data-testid="stNumberInput"] input,
div[data-testid="stTextArea"] textarea,
div[data-testid="stDateInput"] input {
    background: var(--pt-surface) !important;
    border-color: #2A3644 !important;
    border-radius: 9px !important;
    color: var(--pt-text) !important;
}
div[data-baseweb="select"] span { color: var(--pt-text) !important; }
div[data-testid="stNumberInput"] button { background: var(--pt-surface-2) !important; color: var(--pt-text-2) !important; }
label, div[data-testid="stWidgetLabel"] p { color: var(--pt-text-2) !important; font-weight: 500 !important; }

/* Onglets */
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid var(--pt-border); }
.stTabs [data-baseweb="tab"] { color: var(--pt-muted); font-weight: 500; }
.stTabs [aria-selected="true"] { color: var(--pt-text) !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--pt-accent) !important; }

/* Contrôles segmentés */
div[data-testid="stButtonGroup"] button {
    min-height: 36px !important;
    border-color: var(--pt-border) !important;
    background: var(--pt-surface) !important;
    color: var(--pt-muted) !important;
}
div[data-testid="stButtonGroup"] button[kind*="Active"],
div[data-testid="stButtonGroup"] button[aria-checked="true"] {
    background: #16302C !important;
    color: #5EEAD4 !important;
    border-color: #2A5A53 !important;
}

/* Alertes Streamlit plus discrètes */
div[data-testid="stAlert"] { border-radius: 10px !important; }

/* Tableaux et expanders */
div[data-testid="stDataFrame"], div[data-testid="stTable"] {
    border: 1px solid var(--pt-border); border-radius: 10px; overflow: hidden;
}
div[data-testid="stExpander"] details {
    background: var(--pt-surface) !important;
    border: 1px solid var(--pt-border) !important;
    border-radius: 10px !important;
}

/* ---------- ÉCRAN DE CONNEXION ---------- */
.pt-auth-head { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 10px; margin: 18px 0 22px; }
.pt-auth-logo {
    width: 52px; height: 52px; border-radius: 13px; background: var(--pt-accent); color: var(--pt-accent-ink);
    display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 20px;
}
.pt-auth-title { font-size: 26px; font-weight: 700; color: var(--pt-text); letter-spacing: -0.02em; }
.pt-auth-sub { font-size: 14px; line-height: 1.5; color: var(--pt-muted); max-width: 340px; }
.pt-offer { background: #0F1E1C; border: 1px solid #17403A; border-radius: 12px; padding: 13px 16px; margin: 14px 0; }
.pt-offer b { color: #5EEAD4; font-size: 14px; }
.pt-offer div { color: #A7C8C2; font-size: 13px; line-height: 1.5; margin-top: 3px; }
.pt-auth-foot { text-align: center; font-size: 12px; line-height: 1.5; color: var(--pt-muted); margin-top: 22px; }

/* ---------- MENU MOBILE ---------- */
.st-key-pt_nav_mobile { display: none; }
/* Bouton d'ouverture de la barre latérale, bien visible */
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] button {
    background: var(--pt-surface-2) !important;
    border: 1px solid var(--pt-border) !important;
    border-radius: 9px !important;
    color: var(--pt-accent) !important;
}

/* ---------- MOBILE ---------- */
@media (max-width: 768px) {
    .st-key-pt_nav_mobile { display: block; margin-top: 1.2rem; }
    .st-key-pt_nav_mobile div[data-baseweb="select"] > div {
        border-color: #2A5A53 !important; min-height: 46px; font-weight: 600;
    }
    /* En-tête compact : section masquée, contrôles côte à côte */
    .st-key-pt_entete [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 8px !important; }
    .st-key-pt_entete [data-testid="stColumn"] { width: auto !important; flex: 0 1 auto !important; min-width: 0 !important; }
    .st-key-pt_entete [data-testid="stColumn"]:first-child { display: none !important; }
    .st-key-pt_entete [data-testid="stColumn"]:last-child { flex: 1 1 100% !important; }
    .pt-user-chip { min-height: 0; }
    /* Indicateurs en grille 2 × 2 */
    .st-key-pt_kpis [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: 10px !important; }
    .st-key-pt_kpis [data-testid="stColumn"] {
        flex: 1 1 calc(50% - 5px) !important; width: calc(50% - 5px) !important; min-width: calc(50% - 5px) !important;
    }
    .pt-card { padding: 12px 13px; }
    .pt-kpi-value { font-size: 18px !important; }
    .pt-kpi-sub { font-size: 11px; }
    .block-container {
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        padding-top: 1rem !important;
    }
    h1 { font-size: 1.35rem !important; }
    .pt-kpi-value { font-size: 20px; }
    div[data-testid="stMetricValue"] { font-size: 19px !important; }
    .pt-user-chip { justify-content: flex-start; }
    .stButton > button { min-height: 44px !important; }
}
</style>
""", unsafe_allow_html=True)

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


init_db()

PROXY="https://preditrade-proxy.fredoblong6.workers.dev"
def proxy_url(target_url): return f"{PROXY}?url={urllib.parse.quote(target_url, safe='')}"
FIREBASE_FUNCTIONS="https://europe-west1-preditrade-ai-3edb0.cloudfunctions.net"

def firebase_request(function_name, data):
    try:
        r=requests.post(f"{FIREBASE_FUNCTIONS}/{function_name}", json=data, timeout=15)
        try: return r.json()
        except: return {"success": False, "error": r.text[:200]}
    except Exception as e:
        return {"success": False, "error": str(e)}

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

import smtplib
import secrets
from email.message import EmailMessage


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


# ============================================================
# COMPTE DÉMO ET HISTORIQUE — PERSISTANCE EN BASE
# ============================================================
import json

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


# ============================================================
# NOTIFICATIONS PUSH (application Android, Firebase Cloud Messaging)
# ============================================================
@st.cache_resource(show_spinner=False)
def _firebase_app():
    """Initialise Firebase Admin avec le secret [firebase_service_account]. None si absent."""
    try:
        import firebase_admin
        from firebase_admin import credentials
        compte = st.secrets.get("firebase_service_account")
        if not compte:
            return None
        compte = dict(compte)
        if "private_key" in compte:
            compte["private_key"] = compte["private_key"].replace("\\n", "\n")
        try:
            return firebase_admin.get_app("preditrade")
        except ValueError:
            return firebase_admin.initialize_app(credentials.Certificate(compte), name="preditrade")
    except Exception as e:
        print(f"Firebase non configuré : {e}")
        return None


def enregistrer_jeton_push(email, token):
    maintenant = datetime.now().isoformat()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO push_tokens (token, email, created_at, updated_at) VALUES (%s, %s, %s, %s)
                ON CONFLICT (token) DO UPDATE SET email = EXCLUDED.email, updated_at = EXCLUDED.updated_at
                """,
                (token, email.strip().lower(), maintenant, maintenant)
            )


def supprimer_jeton_push(token):
    if not token:
        return
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM push_tokens WHERE token = %s", (token,))


def envoyer_push(email, titre, message):
    """Envoie une notification à tous les téléphones de l'utilisateur. Retourne le nombre d'envois réussis."""
    app_firebase = _firebase_app()
    if not app_firebase or not email:
        return 0
    try:
        from firebase_admin import messaging
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT token FROM push_tokens WHERE email = %s", (email.strip().lower(),))
                jetons = [ligne[0] for ligne in cur.fetchall()]
        if not jetons:
            return 0
        reponse = messaging.send_each_for_multicast(
            messaging.MulticastMessage(
                tokens=jetons,
                notification=messaging.Notification(title=titre, body=message),
                android=messaging.AndroidConfig(priority="high"),
            ),
            app=app_firebase,
        )
        # Les jetons des applications désinstallées sont retirés
        for jeton, resultat in zip(jetons, reponse.responses):
            if not resultat.success and isinstance(
                resultat.exception, (messaging.UnregisteredError, messaging.SenderIdMismatchError)
            ):
                supprimer_jeton_push(jeton)
        return reponse.success_count
    except Exception as e:
        print(f"Erreur envoi push : {e}")
        return 0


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


# --- DETECTEUR DE BALEINES - FONCTIONS ---

def get_prix_btc():
    try:
        import requests

        url = (
            "https://fapi.binance.com/fapi/v1/klines"
            "?symbol=BTCUSDT&interval=15m&limit=100"
        )

        data = requests.get(
            url,
            timeout=5
        ).json()

        prix = float(data[-1][4])

        return prix

    except Exception:
        return None


def check_baleine():
    prix = get_prix_btc()

    if prix:
        print(f"BTC Prix actuel: {prix}")
        return prix

    else:
        print("Erreur connexion Binance")
        return None


def get_whale_alert():
    try:
        import requests

        url = (
            "https://api.binance.com/api/v3/ticker/24hr"
            "?symbol=BTCUSDT"
        )

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        d = requests.get(
            url,
            headers=headers,
            timeout=5
        ).json()

        volume = float(
            d["quoteVolume"]
        )

        if volume > 20000000000:
            return (
                f"🚨 ACTIVITÉ BALEINE : "
                f"Volume 24h = {volume / 1e9:.1f} Milliards $"
            )

        else:
            return (
                f"✅ Volume normal : "
                f"Volume 24h = {volume / 1e9:.1f} Milliards $"
            )

    except Exception:
        return "Volume indisponible"


# --- FIN FONCTIONS DÉTECTEUR DE BALEINES ---

def initialiser_notifications():
    if "notifications" not in st.session_state: st.session_state.notifications=[]
    if "notification_preferences" not in st.session_state: st.session_state.notification_preferences={"enabled":True,"threshold":75,"assets":["Bitcoin (BTC)","Ethereum (ETH)","NVIDIA (NVDA)"],"buy_strong":True,"buy":True,"sell":False}

def ajouter_notification(
    actif,
    score,
    signal,
    confiance,
    technique="",
    qualite=0,
    approche="",
    levier="0x",
    raison="",
    niveau=""
):
    initialiser_notifications()

    notifications = st.session_state.notifications

    # =====================================================
    # ANTI-SPAM INTELLIGENT
    # =====================================================

    for ancienne in reversed(notifications):

        if ancienne.get("actif") != actif:
            continue

        ancien_score = ancienne.get("score", score)
        ancien_signal = ancienne.get("signal", signal)

        variation = score - ancien_score

        # Même signal + petite variation :
        # on ne crée PAS une nouvelle notification.
        if (
            ancien_signal == signal
            and abs(variation) < 5
        ):
            return False

        break

    # =====================================================
    # ÉTAT DE L'ALERTE
    # =====================================================

    etat = "🆕 NOUVELLE"

    if notifications:

        for ancienne in reversed(notifications):

            if ancienne.get("actif") != actif:
                continue

            ancien_score = ancienne.get("score", score)
            variation = score - ancien_score

            if variation >= 5:
                etat = "📈 RENFORCÉE"

            elif variation <= -5:
                etat = "📉 AFFAIBLIE"

            else:
                etat = "🔁 STABLE"

            break

    # =====================================================
    # NOUVELLE NOTIFICATION
    # =====================================================

    n = {
        "id": hashlib.md5(
            f"{actif}-{score}-{signal}-{datetime.now().strftime('%Y%m%d%H%M%S')}".encode()
        ).hexdigest(),

        "actif": actif,
        "score": score,
        "signal": signal,
        "confiance": confiance,

        "technique": technique,
        "qualite": qualite,

        "approche": approche,
        "levier": levier,

        "raison": raison,
        "niveau": niveau,

        "etat": etat,
        "variation": variation if 'variation' in locals() else 0,

        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

        "lu": False
    }

    notifications.append(n)

    # Notification sur le téléphone pour les alertes urgentes et importantes
    if niveau in ("🔴 URGENTE", "🟠 IMPORTANTE"):
        envoyer_push(
            st.session_state.get("user_email", ""),
            f"{niveau} · {actif}",
            f"{signal} · PrediScore {score}/100 · Confiance {confiance}",
        )

    # Maximum 50 notifications
    if len(notifications) > 50:
        st.session_state.notifications = notifications[-50:]

    return n
@st.cache_data(ttl=300, show_spinner=False)
def charger_donnees(symbol, asset_type, interval="4h"):
    try:
        # =====================================================
        # NORMALISATION DU SYMBOLE
        # =====================================================
        if "(" in symbol and ")" in symbol:
            symbol = symbol.split("(")[-1].split(")")[0].strip()

        # =====================================================
        # INTERVALLES AUTORISÉS
        # =====================================================
        intervalles_valides = ["15m", "1h", "4h", "1d"]

        if interval not in intervalles_valides:
            interval = "4h"

        # =====================================================
        # CRYPTO — BINANCE
        # =====================================================
        if asset_type == "Crypto":

            try:
                bs = f"{symbol}USDT"

                url_binance = proxy_url(
                    f"https://data-api.binance.vision/api/v3/klines"
                    f"?symbol={bs}"
                    f"&interval={interval}"
                    f"&limit=500"
                )

                r = requests.get(
                    url_binance,
                    timeout=15
                )

                if r.ok:
                    data = r.json()

                    if isinstance(data, list) and len(data) > 0:

                        df = pd.DataFrame(data)

                        df = df.iloc[:, :6]

                        df.columns = [
                            "timestamp",
                            "Open",
                            "High",
                            "Low",
                            "Close",
                            "Volume"
                        ]

                        for col in [
                            "Open",
                            "High",
                            "Low",
                            "Close",
                            "Volume"
                        ]:
                            df[col] = pd.to_numeric(
                                df[col],
                                errors="coerce"
                            )

                        df["timestamp"] = pd.to_datetime(
                            df["timestamp"],
                            unit="ms",
                            errors="coerce"
                        )

                        df = df.dropna(
                            subset=[
                                "Open",
                                "High",
                                "Low",
                                "Close"
                            ]
                        )

                        df = df.set_index("timestamp")
                        df = df.sort_index()

                        if len(df) >= 220:
                            return df

            except Exception:
                pass

        # =====================================================
        # YAHOO FINANCE
        # =====================================================

        ymap = {
            "EURUSD": "EURUSD=X",
            "GBPUSD": "GBPUSD=X",
            "USDJPY": "USDJPY=X",
            "USDCHF": "USDCHF=X",
            "AUDUSD": "AUDUSD=X",
            "USDCAD": "USDCAD=X",
            "XAU": "GC=F",
            "WTI": "CL=F",
            "BRENT": "BZ=F",
            "XAG": "SI=F"
        }

        ys = ymap.get(symbol, symbol)

        if asset_type == "Crypto":
            ys = f"{symbol}-USD"

        # =====================================================
        # PÉRIODE YAHOO SELON LE TIMEFRAME
        # =====================================================

        if interval == "15m":
            range_yahoo = "60d"

        elif interval == "1h":
            range_yahoo = "730d"

        elif interval == "4h":
            range_yahoo = "2y"

        else:
            range_yahoo = "2y"

        url = (
            f"https://query1.finance.yahoo.com/v8/finance/chart/"
            f"{ys}"
            f"?range={range_yahoo}"
            f"&interval={interval}"
        )

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        r = requests.get(
            url,
            headers=headers,
            timeout=15
        )

        if not r.ok:
            return pd.DataFrame()

        data = r.json()

        result = data.get(
            "chart",
            {}
        ).get(
            "result"
        )

        if not result:
            return pd.DataFrame()

        result = result[0]

        timestamps = result.get("timestamp")

        quotes = result.get(
            "indicators",
            {}
        ).get(
            "quote",
            [{}]
        )[0]

        if not timestamps or not quotes:
            return pd.DataFrame()

        df = pd.DataFrame({
            "Open": quotes.get("open", []),
            "High": quotes.get("high", []),
            "Low": quotes.get("low", []),
            "Close": quotes.get("close", []),
            "Volume": quotes.get("volume", [])
        })

        df["timestamp"] = pd.to_datetime(
            timestamps,
            unit="s",
            errors="coerce"
        )

        for col in [
            "Open",
            "High",
            "Low",
            "Close",
            "Volume"
        ]:
            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

        df = df.dropna(
            subset=[
                "Open",
                "High",
                "Low",
                "Close"
            ]
        )

        df = df.set_index("timestamp")
        df = df.sort_index()

        # =====================================================
        # VALIDATION DES DONNÉES
        # =====================================================

        if len(df) < 220:
            return pd.DataFrame()

        return df

    except Exception:
        return pd.DataFrame()
def indicateurs(df):
    close=df["Close"]; ema20=close.ewm(span=20,adjust=False).mean(); ema50=close.ewm(span=50,adjust=False).mean(); ema200=close.ewm(span=200,adjust=False).mean()
    delta=close.diff(); gain=delta.clip(lower=0).rolling(14).mean(); loss=-delta.clip(upper=0).rolling(14).mean(); rs=gain/loss.replace(0,np.nan); rsi=100-(100/(1+rs))
    # Aucune baisse sur 14 bougies : RSI = 100 (et 50 si le prix n'a pas bougé du tout)
    rsi=rsi.mask((loss==0)&(gain>0),100.0).mask((loss==0)&(gain==0),50.0)
    ema12=close.ewm(span=12,adjust=False).mean(); ema26=close.ewm(span=26,adjust=False).mean(); macd=ema12-ema26; signal=macd.ewm(span=9,adjust=False).mean(); histogram=macd-signal; momentum=close.pct_change(10)*100; volatility=close.pct_change().rolling(14).std()*100
    tr1=df["High"]-df["Low"]
    tr2=(df["High"]-close.shift(1)).abs()
    tr3=(df["Low"]-close.shift(1)).abs()
    true_range=pd.concat([tr1,tr2,tr3],axis=1).max(axis=1)
    atr=true_range.rolling(14).mean()
    return {
    "close": close,
    "ema20": ema20,
    "ema50": ema50,
    "ema200": ema200,
    "rsi": rsi,
    "macd": macd,
    "signal": signal,
    "histogram": histogram,
    "momentum": momentum,
    "volatility": volatility,
    "atr": atr
    }
def prediscore(ind):
    close = ind["close"]

    # Vérification des données
    if len(close) < 200:
        return 50, "🟡 ATTENDRE", "Faible"

    try:
        prix = float(close.iloc[-1])
        ema20 = float(ind["ema20"].iloc[-1])
        ema50 = float(ind["ema50"].iloc[-1])
        ema200 = float(ind["ema200"].iloc[-1])
        rsi = float(ind["rsi"].iloc[-1])
        macd = float(ind["macd"].iloc[-1])
        signal = float(ind["signal"].iloc[-1])
        momentum = float(ind["momentum"].iloc[-1])

        valeurs = [prix, ema20, ema50, ema200, rsi, macd, signal, momentum]

        if not all(np.isfinite(v) for v in valeurs):
            return 50, "🟡 ATTENDRE", "Faible"

    except Exception:
        return 50, "🟡 ATTENDRE", "Faible"

    # =========================================================
    # SCORE DE BASE
    # =========================================================
    score = 50.0

    # =========================================================
    # 1. TENDANCE COURT TERME
    # =========================================================
    if ema20 > ema50:
        score += 7
    else:
        score -= 7

    # =========================================================
    # 2. ÉCART EMA20 / EMA50
    # =========================================================
    ecart = ((ema20 - ema50) / ema50) * 100

    if ecart >= 3:
        score += 6
    elif ecart >= 1:
        score += 4
    elif ecart > 0:
        score += 2
    elif ecart <= -3:
        score -= 6
    elif ecart <= -1:
        score -= 4
    else:
        score -= 2

    # =========================================================
    # 3. POSITION PAR RAPPORT À EMA200
    # =========================================================
    if prix > ema200:
        score += 7
    else:
        score -= 7

    # =========================================================
    # 4. STRUCTURE LONG TERME
    # =========================================================
    if ema50 > ema200:
        score += 6
    else:
        score -= 6

    # =========================================================
    # 5. RSI
    # =========================================================
    # On privilégie une zone saine plutôt que de récompenser
    # automatiquement un RSI extrêmement bas.
    if 52 <= rsi <= 65:
        score += 8
    elif 65 < rsi <= 70:
        score += 4
    elif 45 <= rsi < 52:
        score += 1
    elif 40 <= rsi < 45:
        score -= 2
    elif 30 <= rsi < 40:
        score -= 4
    elif rsi < 30:
        score -= 5
    elif 70 < rsi <= 75:
        score -= 5
    elif rsi > 75:
        score -= 8

    # =========================================================
    # 6. MACD
    # =========================================================
    if macd > signal:
        score += 7

        # Bonus si le MACD est également positif
        if macd > 0:
            score += 2
    else:
        score -= 7

        if macd < 0:
            score -= 2

    # =========================================================
    # 7. MOMENTUM
    # =========================================================
    if momentum >= 5:
        score += 7
    elif momentum >= 3:
        score += 5
    elif momentum > 0:
        score += 2
    elif momentum <= -5:
        score -= 7
    elif momentum <= -3:
        score -= 5
    else:
        score -= 2

    # =========================================================
    # LIMITATION DU SCORE
    # =========================================================
    score = int(np.clip(round(score), 15, 95))

    # =========================================================
    # SIGNAL
    # =========================================================
    if score >= 88:
        sig = "🟢 ACHAT FORT"
    elif score >= 76:
        sig = "🟢 ACHAT"
    elif score >= 60:
        sig = "🟡 ATTENDRE"
    elif score >= 45:
        sig = "🟠 PRUDENCE"
    else:
        sig = "🔴 VENTE"

    # =========================================================
    # CONFIANCE
    # =========================================================
    distance = abs(score - 50)

    if distance >= 35:
        conf = "Très élevée"
    elif distance >= 25:
        conf = "Élevée"
    elif distance >= 12:
        conf = "Moyenne"
    else:
        conf = "Faible"

    return score, sig, conf

def expliquer_score(ind):
    prix=float(ind["close"].iloc[-1]); ema20=float(ind["ema20"].iloc[-1]); ema50=float(ind["ema50"].iloc[-1]); ema200=float(ind["ema200"].iloc[-1]); rsi=float(ind["rsi"].iloc[-1]); macd=float(ind["macd"].iloc[-1]); signal=float(ind["signal"].iloc[-1]); momentum=float(ind["momentum"].iloc[-1]); ex=[]
    ex.append(("✅","Tendance court terme","EMA20 au-dessus EMA50","Haussier") if ema20>ema50 else ("🔴","Tendance court terme","EMA20 sous EMA50","Baissier"))
    ex.append(("✅","Tendance long terme","Prix au-dessus EMA200","Haussier") if prix>ema200 else ("🔴","Tendance long terme","Prix sous EMA200","Baissier"))
    ex.append(("✅","Structure","EMA50 au-dessus EMA200","Haussière") if ema50>ema200 else ("🔴","Structure","EMA50 sous EMA200","Baissière"))
    if 50<=rsi<=65: ex.append(("✅","RSI",f"RSI {rsi:.1f} sain","Positif"))
    elif rsi<30: ex.append(("🟢","RSI",f"RSI {rsi:.1f} survendu","Opportunité"))
    elif rsi>70: ex.append(("⚠️","RSI",f"RSI {rsi:.1f} suracheté","Risque"))
    else: ex.append(("⚠️","RSI",f"RSI {rsi:.1f} neutre","Neutre"))
    ex.append(("✅","MACD","MACD > signal","Haussier") if macd>signal else ("🔴","MACD","MACD < signal","Baissier"))
    ex.append(("✅","Momentum",f"{momentum:.2f}%","Fort") if momentum>3 else ("🟢","Momentum",f"{momentum:.2f}%","Positif") if momentum>0 else ("🔴","Momentum",f"{momentum:.2f}%","Faible") if momentum<-3 else ("⚠️","Momentum",f"{momentum:.2f}%","Neutre"))
    return ex

def detecter_regime_marche(ind):
    prix = float(ind["close"].iloc[-1])
    ema20 = float(ind["ema20"].iloc[-1])
    ema50 = float(ind["ema50"].iloc[-1])
    ema200 = float(ind["ema200"].iloc[-1])
    rsi = float(ind["rsi"].iloc[-1])
    momentum = float(ind["momentum"].iloc[-1])
    volatilite = float(ind["volatility"].iloc[-1])
    if np.isnan(rsi): rsi = 50.0
    if np.isnan(momentum): momentum = 0.0
    if np.isnan(volatilite): volatilite = 0.0
    if ema20 > ema50 > ema200 and prix > ema200:
        regime = "📈 Tendance haussière forte" if momentum > 2 else "📈 Tendance haussière"
    elif ema20 < ema50 < ema200 and prix < ema200:
        regime = "📉 Tendance baissière forte" if momentum < -2 else "📉 Tendance baissière"
    elif volatilite > 4: regime = "⚡ Forte volatilité"
    elif abs(ema20 - ema50) / max(abs(ema50), 1e-9) < 0.005: regime = "↔️ Marché en consolidation"
    else: regime = "🟡 Marché mixte"
    return {"regime": regime, "prix": prix, "ema20": ema20, "ema50": ema50, "ema200": ema200, "rsi": rsi, "momentum": momentum, "volatilite": volatilite}

def selectionner_technique(ind, score, signal):
    ctx = detecter_regime_marche(ind)

    prix = ctx["prix"]
    ema20 = ctx["ema20"]
    ema50 = ctx["ema50"]
    ema200 = ctx["ema200"]
    rsi = ctx["rsi"]
    momentum = ctx["momentum"]
    volatilite = ctx["volatilite"]
       # La décision finale reste prioritaire sur la sélection de technique
    # Aucun plan de trade ne doit être généré lorsque le signal final est
    # ATTENDRE ou PRUDENCE.
    if signal in ("🟡 ATTENDRE", "🟠 PRUDENCE"):
        return {
            "technique": "🚫 Aucune technique",
            "nom": "Attendre",
            "raison": (
                "La confluence finale ne fournit pas suffisamment "
                "de confirmation pour générer un plan de trade."
            ),
            "biais": "Neutre",
            "qualite": score,
            "regime": ctx["regime"]
               }

    if volatilite > 6:
        return {
            "technique": "🚫 Aucune technique",
            "nom": "Pas de trade",
            "raison": "Volatilité extrêmement élevée.",
            "biais": "Neutre",
            "qualite": 30,
            "regime": ctx["regime"]
        }

    if score >= 75 and momentum > 3 and rsi < 70:
        return {
            "technique": "🚀 Breakout + Retest",
            "nom": "Breakout + Retest",
            "raison": (
                "Momentum fort et configuration haussière. "
                "Une cassure suivie d'un retest peut offrir "
                "une entrée plus propre."
            ),
            "biais": "Haussier",
            "qualite": min(95, score),
            "regime": ctx["regime"]
        }

    if score <= 25 and momentum < -3 and rsi > 30:
        return {
            "technique": "🚀 Breakout + Retest",
            "nom": "Breakout + Retest",
            "raison": (
                "Momentum fortement baissier. "
                "Une cassure suivie d'un retest peut confirmer "
                "la poursuite du mouvement."
            ),
            "biais": "Baissier",
            "qualite": min(95, 100 - score),
            "regime": ctx["regime"]
        }

    distance_ema20 = (
        abs(prix - ema20) / max(abs(ema20), 1e-9) * 100
    )

    if (
        ema20 > ema50 > ema200
        and prix >= ema50
        and distance_ema20 < 3
        and 45 <= rsi <= 68
        and momentum > 0
    ):
        return {
            "technique": "🔄 EMA Pullback",
            "nom": "EMA Pullback",
            "raison": (
                "Tendance haussière confirmée avec un prix proche "
                "des moyennes mobiles. Attendre un rebond confirmé."
            ),
            "biais": "Haussier",
            "qualite": min(95, score + 5),
            "regime": ctx["regime"]
        }

    if (
        ema20 < ema50 < ema200
        and prix <= ema50
        and distance_ema20 < 3
        and 32 <= rsi <= 55
        and momentum < 0
    ):
        return {
            "technique": "🔄 EMA Pullback",
            "nom": "EMA Pullback",
            "raison": (
                "Tendance baissière confirmée avec un prix proche "
                "des moyennes mobiles. Attendre un rejet confirmé."
            ),
            "biais": "Baissier",
            "qualite": min(95, 100 - score + 5),
            "regime": ctx["regime"]
        }

    if abs(momentum) > 4 and volatilite < 5:
        biais = "Haussier" if momentum > 0 else "Baissier"

        return {
            "technique": "⚡ Momentum Trading",
            "nom": "Momentum Trading",
            "raison": (
                "Le momentum est suffisamment fort pour privilégier "
                "une stratégie basée sur la poursuite du mouvement."
            ),
            "biais": biais,
            "qualite": min(90, max(score, 100 - score)),
            "regime": ctx["regime"]
        }

    if (
        abs(ema20 - ema50) / max(abs(ema50), 1e-9) < 0.01
        and 35 <= rsi <= 45
        and momentum < 0
    ):
        return {
            "technique": "↔️ Range Trading",
            "nom": "Range Trading",
            "raison": (
                "Le marché est en consolidation et le prix montre "
                "un biais baissier modéré. Une entrée proche du support "
                "peut être envisagée après confirmation."
            ),
            "biais": "Baissier",
            "qualite": 70,
            "regime": ctx["regime"]
        }

    if (
        abs(ema20 - ema50) / max(abs(ema50), 1e-9) < 0.01
        and 55 <= rsi <= 65
        and momentum > 0
    ):
        return {
            "technique": "↔️ Range Trading",
            "nom": "Range Trading",
            "raison": (
                "Le marché est en consolidation et le prix montre "
                "un biais haussier modéré. Une entrée proche du support "
                "peut être envisagée après confirmation."
            ),
            "biais": "Haussier",
            "qualite": 70,
            "regime": ctx["regime"]
        }

    if (
        (rsi < 40 or rsi > 60)
        and abs(momentum) < 3
        and volatilite < 5
    ):
        biais = "Haussier" if score >= 70 else "Baissier"
        return {
            "technique": "🧱 Support / Resistance Bounce",
            "nom": "Support / Resistance Bounce",
            "raison": (
                "Le momentum ralentit et le RSI suggère une zone "
                "où un rejet du prix peut apparaître."
            ),
            "biais": biais,
            "qualite": 65,
            "regime": ctx["regime"]
        }

    return {
        "technique": "🚫 Aucune technique",
        "nom": "Attendre",
        "raison": (
            "Les conditions actuelles ne permettent pas de sélectionner "
            "une stratégie avec suffisamment de confiance."
        ),
        "biais": "Neutre",
        "qualite": 45,
        "regime": ctx["regime"]
    }
def generer_plan_trade(ind, strategie):
    prix = float(ind["close"].iloc[-1])

    try:
        atr = float(ind["atr"].iloc[-1])
    except (KeyError, TypeError, ValueError):
        atr = float("nan")

    if not np.isfinite(atr) or atr <= 0:
        atr = prix * 0.01

    technique = strategie.get("nom", "Attendre")
    biais = strategie.get("biais", "Neutre")
    qualite = strategie.get("qualite", 0)

    # Aucun trade
    if technique in ("Attendre", "Pas de trade") or biais == "Neutre":
        return {
            "statut": "NO_TRADE",
            "entree": prix,
            "stop_loss": None,
            "tp1": None,
            "tp2": None,
            "tp3": None,
            "rr1": None,
            "rr2": None,
            "rr3": None,
            "qualite": qualite,
            "biais": biais
        }

    entree = prix

    # Scénario haussier
    if biais == "Haussier":
        stop_loss = entree - (atr * 1.5)
        risque = entree - stop_loss

        tp1 = entree + (risque * 1.5)
        tp2 = entree + (risque * 2.5)
        tp3 = entree + (risque * 3.5)

    # Scénario baissier
    elif biais == "Baissier":
        stop_loss = entree + (atr * 1.5)
        risque = stop_loss - entree

        tp1 = entree - (risque * 1.5)
        tp2 = entree - (risque * 2.5)
        tp3 = entree - (risque * 3.5)

    # Sécurité
    else:
        return {
            "statut": "NO_TRADE",
            "entree": prix,
            "stop_loss": None,
            "tp1": None,
            "tp2": None,
            "tp3": None,
            "rr1": None,
            "rr2": None,
            "rr3": None,
            "qualite": qualite,
            "biais": biais
        }

    return {
        "statut": "TRADE",
        "entree": entree,
        "stop_loss": stop_loss,
        "tp1": tp1,
        "tp2": tp2,
        "tp3": tp3,
        "rr1": 1.5,
        "rr2": 2.5,
        "rr3": 3.5,
        "qualite": qualite,
        "biais": biais
        }
def selectionner_approche(ind, score, strategie, plan):
    """
    Détermine l'approche d'exécution la plus adaptée
    après l'analyse technique et la génération du plan.
    """

    # Aucun setup valide
    if plan["statut"] != "TRADE":
        return {
            "approche": "ATTENDRE",
            "levier": "Aucun",
            "niveau": "Aucun trade",
            "raison": "Le setup n'est pas suffisamment clair pour prendre une position."
        }

    prix = float(ind["close"].iloc[-1])

    atr = float(ind["atr"].iloc[-1]) if "atr" in ind else np.nan
    if np.isnan(atr) or atr <= 0:
        atr = prix * 0.01

    volatilite_atr = (atr / prix) * 100

    qualite = float(strategie["qualite"])
    biais = strategie["biais"]
    technique = strategie["nom"]

    # Setup faible
    if qualite < 60:
        return {
            "approche": "ATTENDRE",
            "levier": "Aucun",
            "niveau": "Setup faible",
            "raison": "La qualité du setup est insuffisante pour justifier une exposition supplémentaire."
        }

    # Volatilité trop élevée
    if volatilite_atr > 5:
        return {
            "approche": "SPOT PRUDENT",
            "levier": "0x",
            "niveau": "Risque élevé",
            "raison": "La volatilité est élevée. PrediTrade AI privilégie une exposition sans levier."
        }

    # Très bon setup + volatilité maîtrisée
    if qualite >= 85 and volatilite_atr < 2.5:
        return {
            "approche": "LEVIER MODÉRÉ",
            "levier": "2x",
            "niveau": "Setup premium",
            "raison": (
                f"Le setup {technique} présente une qualité élevée ({qualite:.0f}/100) "
                "avec une volatilité maîtrisée. Un levier modéré peut être envisagé, "
                "tout en conservant le même risque monétaire."
            )
        }

    # Bon setup mais pas assez exceptionnel pour justifier du levier
    if qualite >= 75:
        return {
            "approche": "SPOT",
            "levier": "0x",
            "niveau": "Bon setup",
            "raison": (
                f"Le setup {technique} est suffisamment intéressant ({qualite:.0f}/100), "
                "mais le levier n'apporte pas suffisamment d'avantage supplémentaire. "
                "PrediTrade AI privilégie donc une position classique."
            )
        }

    # Setup intermédiaire
    if qualite >= 60:
        return {
            "approche": "SPOT PRUDENT",
            "levier": "0x",
            "niveau": "Setup moyen",
            "raison": (
                "Le setup présente un potentiel intéressant mais pas suffisamment "
                "de confirmation pour augmenter l'exposition."
            )
        }

    return {
        "approche": "ATTENDRE",
        "levier": "Aucun",
        "niveau": "Indéterminé",
        "raison": "Les conditions ne justifient pas une prise de position."
    }
def evaluer_qualite_setup(ind, score, strategie, plan):
    """
    Évalue la qualité réelle d'une opportunité de trading.

    Cette fonction ne choisit pas la stratégie et ne décide pas du levier.
    Elle mesure uniquement si le setup sélectionné présente une confluence
    suffisante pour être considéré comme exploitable.
    """

    # ---------------------------------------------------------
    # 1. Vérification du plan
    # ---------------------------------------------------------
    if plan.get("statut") != "TRADE":
        return {
            "qualite": 0,
            "niveau": "🚫 Aucune opportunité",
            "decision": "NO_TRADE",
            "confluence": 0,
            "risque": "Élevé",
            "raison": "Aucun plan de trade valide n'a été généré."
        }

    # ---------------------------------------------------------
    # 2. Récupération sécurisée des indicateurs
    # ---------------------------------------------------------
    def dernier(nom, valeur_defaut=0.0):
        try:
            valeur = float(ind[nom].iloc[-1])
            return valeur if np.isfinite(valeur) else valeur_defaut
        except Exception:
            return valeur_defaut

    prix = dernier("close")
    ema20 = dernier("ema20", prix)
    ema50 = dernier("ema50", prix)
    ema200 = dernier("ema200", prix)
    rsi = dernier("rsi", 50.0)
    momentum = dernier("momentum")
    macd = dernier("macd")
    macd_signal = dernier("signal")
    atr = dernier("atr", prix * 0.01)
    volatilite = dernier("volatility")

    biais = strategie.get("biais", "Neutre")
    qualite_strategie = float(strategie.get("qualite", 50))

    # ---------------------------------------------------------
    # 3. Volatilité normalisée
    # ---------------------------------------------------------
    atr_pct = (atr / prix * 100) if prix > 0 else 0.0

    # La volatilité historique peut être exprimée en pourcentage.
    # On utilise également l'ATR pour éviter de dépendre d'une
    # seule mesure.
    volatilite_effective = max(
        abs(volatilite),
        abs(atr_pct)
    )

    # ---------------------------------------------------------
    # 4. Score de base
    # ---------------------------------------------------------
    qualite = 50.0
    points_confluence = 0
    confirmations = []
    contradictions = []

    # ---------------------------------------------------------
    # 5. Qualité de la stratégie choisie
    # ---------------------------------------------------------
    qualite += (qualite_strategie - 50) * 0.35

    if qualite_strategie >= 80:
        confirmations.append("La stratégie sélectionnée présente une forte qualité.")
        points_confluence += 1
    elif qualite_strategie < 55:
        contradictions.append("La qualité de la stratégie sélectionnée est faible.")

    # ---------------------------------------------------------
    # 6. Structure EMA
    # ---------------------------------------------------------
    tendance_haussiere = ema20 > ema50 > ema200 and prix > ema200
    tendance_baissiere = ema20 < ema50 < ema200 and prix < ema200

    if biais == "Haussier":
        if tendance_haussiere:
            qualite += 12
            points_confluence += 1
            confirmations.append("Les EMA20/50/200 confirment la tendance haussière.")
        else:
            qualite -= 8
            contradictions.append("La structure des moyennes mobiles ne confirme pas complètement le biais haussier.")

    elif biais == "Baissier":
        if tendance_baissiere:
            qualite += 12
            points_confluence += 1
            confirmations.append("Les EMA20/50/200 confirment la tendance baissière.")
        else:
            qualite -= 8
            contradictions.append("La structure des moyennes mobiles ne confirme pas complètement le biais baissier.")

    # ---------------------------------------------------------
    # 7. RSI
    # ---------------------------------------------------------
    if biais == "Haussier":
        if 45 <= rsi <= 68:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"RSI {rsi:.1f} favorable au scénario haussier.")
        elif rsi > 75:
            qualite -= 10
            contradictions.append(f"RSI {rsi:.1f} : risque de surachat.")
        elif rsi < 30:
            qualite -= 3
            contradictions.append(f"RSI {rsi:.1f} : marché fortement survendu.")

    elif biais == "Baissier":
        if 32 <= rsi <= 55:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"RSI {rsi:.1f} favorable au scénario baissier.")
        elif rsi < 25:
            qualite -= 10
            contradictions.append(f"RSI {rsi:.1f} : risque de survente excessive.")
        elif rsi > 70:
            qualite -= 3
            contradictions.append(f"RSI {rsi:.1f} : marché fortement suracheté.")

    # ---------------------------------------------------------
    # 8. Momentum
    # ---------------------------------------------------------
    if biais == "Haussier":
        if momentum > 0:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"Momentum positif ({momentum:.2f}%).")
        elif momentum < -2:
            qualite -= 10
            contradictions.append(f"Momentum négatif ({momentum:.2f}%).")

    elif biais == "Baissier":
        if momentum < 0:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"Momentum négatif ({momentum:.2f}%).")
        elif momentum > 2:
            qualite -= 10
            contradictions.append(f"Momentum positif ({momentum:.2f}%).")

    # ---------------------------------------------------------
    # 9. MACD
    # ---------------------------------------------------------
    if biais == "Haussier":
        if macd > macd_signal:
            qualite += 7
            points_confluence += 1
            confirmations.append("MACD supérieur à sa ligne de signal.")
        else:
            qualite -= 6
            contradictions.append("MACD ne confirme pas le biais haussier.")

    elif biais == "Baissier":
        if macd < macd_signal:
            qualite += 7
            points_confluence += 1
            confirmations.append("MACD inférieur à sa ligne de signal.")
        else:
            qualite -= 6
            contradictions.append("MACD ne confirme pas le biais baissier.")

    # ---------------------------------------------------------
    # 10. Volatilité / ATR
    # ---------------------------------------------------------
    if atr_pct <= 2.5:
        qualite += 5
        confirmations.append(f"Volatilité maîtrisée (ATR ≈ {atr_pct:.2f}%).")
    elif atr_pct <= 5:
        qualite += 0
    elif atr_pct <= 8:
        qualite -= 8
        contradictions.append(f"Volatilité élevée (ATR ≈ {atr_pct:.2f}%).")
    else:
        qualite -= 18
        contradictions.append(f"Volatilité extrêmement élevée (ATR ≈ {atr_pct:.2f}%).")

    # ---------------------------------------------------------
    # 11. Cohérence du signal PrediScore
    # ---------------------------------------------------------
    if biais == "Haussier":
        if score >= 70:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"PrediScore haussier confirmé ({score}/100).")
        elif score < 50:
            qualite -= 10
            contradictions.append(f"PrediScore contradictoire ({score}/100).")

    elif biais == "Baissier":
        if score <= 30:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"PrediScore baissier confirmé ({score}/100).")
        elif score > 50:
            qualite -= 10
            contradictions.append(f"PrediScore contradictoire ({score}/100).")

    # ---------------------------------------------------------
    # 12. Pénalité en cas de forte contradiction
    # ---------------------------------------------------------
    nb_contradictions = len(contradictions)

    if nb_contradictions >= 4:
        qualite -= 10
    elif nb_contradictions >= 3:
        qualite -= 6

    # ---------------------------------------------------------
    # 13. Bornage final
    # ---------------------------------------------------------
    qualite = int(round(max(0, min(100, qualite))))

    # ---------------------------------------------------------
    # 14. Niveau de qualité
    # ---------------------------------------------------------
    if qualite >= 85:
        niveau = "🟢 Excellente"
        decision = "TRADE_FAVORABLE"
    elif qualite >= 75:
        niveau = "🟢 Bonne"
        decision = "TRADE_FAVORABLE"
    elif qualite >= 65:
        niveau = "🟡 Correcte"
        decision = "TRADE_PRUDENT"
    elif qualite >= 50:
        niveau = "🟠 Faible"
        decision = "ATTENDRE_CONFIRMATION"
    else:
        niveau = "🔴 Très faible"
        decision = "NO_TRADE"

    # ---------------------------------------------------------
    # 15. Évaluation du risque
    # ---------------------------------------------------------
    if volatilite_effective > 8:
        risque = "Très élevé"
    elif volatilite_effective > 5:
        risque = "Élevé"
    elif volatilite_effective > 2.5:
        risque = "Modéré"
    else:
        risque = "Maîtrisé"

    # ---------------------------------------------------------
    # 16. Confluence
    # ---------------------------------------------------------
    confluence = min(100, points_confluence * 16)

    # ---------------------------------------------------------
    # 17. Explication finale
    # ---------------------------------------------------------
    if decision == "NO_TRADE":
        raison = (
            "La confluence entre les indicateurs est insuffisante. "
            "PrediTrade AI recommande de ne pas engager de position."
        )

    elif decision == "ATTENDRE_CONFIRMATION":
        raison = (
            "Le setup présente certains éléments favorables, "
            "mais plusieurs confirmations manquent encore."
        )

    elif decision == "TRADE_PRUDENT":
        raison = (
            "Le setup est exploitable mais présente encore quelques "
            "éléments de risque ou de contradiction. Une exécution prudente "
            "est préférable."
        )

    else:
        raison = (
            "Plusieurs éléments indépendants convergent dans le même sens. "
            "Le setup présente une confluence suffisante pour être considéré "
            "comme favorable."
        )

    return {
        "qualite": qualite,
        "niveau": niveau,
        "decision": decision,
        "confluence": confluence,
        "risque": risque,
        "atr_pct": atr_pct,
        "confirmations": confirmations,
        "contradictions": contradictions,
        "raison": raison
    }
def backtester_strategie(
    df,
    capital_initial=10000,
    risque_par_trade=0.01,
    frais_bps=5,
    slippage_bps=2,
    max_bougies_trade=50
):
    """
    Moteur de backtesting professionnel PrediTrade AI.

    Principes :
    - Pas de look-ahead
    - Un seul trade à la fois
    - Entrée à la clôture du signal
    - Exécution à partir de la bougie suivante
    - Sorties partielles TP1/TP2/TP3
    - Stop-loss prioritaire en cas d'ambiguïté intrabar
    - Frais + slippage
    - Risque fixe en % du capital
    """

    capital_initial = float(capital_initial)
    capital = capital_initial

    # ---------------------------------------------------------
    # VALIDATION DES DONNÉES
    # ---------------------------------------------------------

    if df is None or df.empty:
        return {
            "statut": "INSUFFISANT",
            "message": "Aucune donnée disponible.",
            "trades": pd.DataFrame(),
            "capital_initial": capital_initial,
            "capital_final": capital_initial
        }

    colonnes_requises = ["Open", "High", "Low", "Close"]

    if not all(c in df.columns for c in colonnes_requises):
        return {
            "statut": "INSUFFISANT",
            "message": "Les données OHLC sont incomplètes.",
            "trades": pd.DataFrame(),
            "capital_initial": capital_initial,
            "capital_final": capital_initial
        }

    df = df.copy()
    df = df.dropna(subset=colonnes_requises)
    df = df.sort_index()

    if len(df) < 220:
        return {
            "statut": "INSUFFISANT",
            "message": f"Seulement {len(df)} bougies disponibles. Minimum recommandé : 220.",
            "trades": pd.DataFrame(),
            "capital_initial": capital_initial,
            "capital_final": capital_initial
        }

    # ---------------------------------------------------------
    # PARAMÈTRES D'EXÉCUTION
    # ---------------------------------------------------------

    frais_rate = float(frais_bps) / 10000.0
    slippage_rate = float(slippage_bps) / 10000.0

    trades = []
    equity_points = []

    # On démarre après EMA200 + marge de sécurité
    i = 210

    while i < len(df) - 1:

        # -----------------------------------------------------
        # ÉQUITY DE BASE
        # -----------------------------------------------------

        equity_points.append({
            "date": df.index[i],
            "capital": capital
        })

        # -----------------------------------------------------
        # HISTORIQUE DISPONIBLE À CET INSTANT
        # -----------------------------------------------------

        historique = df.iloc[:i + 1].copy()

        try:
            ind = indicateurs(historique)

            score, signal, confiance = prediscore(ind)

            strategie = selectionner_technique(
                ind,
                score,
                signal
            )

            plan = generer_plan_trade(
                ind,
                strategie
            )

        except Exception:
            i += 1
            continue

        # -----------------------------------------------------
        # PAS DE TRADE
        # -----------------------------------------------------

        if plan.get("statut") != "TRADE":
            i += 1
            continue

        biais = plan.get("biais", "Neutre")

        if biais not in ("Haussier", "Baissier"):
            i += 1
            continue

        try:
            entree_theorique = float(plan["entree"])
            stop_loss = float(plan["stop_loss"])
            tp1 = float(plan["tp1"])
            tp2 = float(plan["tp2"])
            tp3 = float(plan["tp3"])
        except (TypeError, ValueError, KeyError):
            i += 1
            continue

        if not all(
            np.isfinite(x)
            for x in [
                entree_theorique,
                stop_loss,
                tp1,
                tp2,
                tp3
            ]
        ):
            i += 1
            continue

        # -----------------------------------------------------
        # VALIDATION DE LA STRUCTURE DU TRADE
        # -----------------------------------------------------

        risque_prix = abs(entree_theorique - stop_loss)

        if risque_prix <= 0:
            i += 1
            continue

        if biais == "Haussier":

            if not (
                stop_loss < entree_theorique
                and tp1 > entree_theorique
                and tp2 > tp1
                and tp3 > tp2
            ):
                i += 1
                continue

        elif biais == "Baissier":

            if not (
                stop_loss > entree_theorique
                and tp1 < entree_theorique
                and tp2 < tp1
                and tp3 < tp2
            ):
                i += 1
                continue

        # -----------------------------------------------------
        # EXÉCUTION RÉALISTE DE L'ENTRÉE
        # -----------------------------------------------------

        if biais == "Haussier":
            entree = entree_theorique * (1 + slippage_rate)
        else:
            entree = entree_theorique * (1 - slippage_rate)

        # -----------------------------------------------------
        # RISQUE FINANCIER
        # -----------------------------------------------------

        risque_monnaie = capital * float(risque_par_trade)

        if risque_monnaie <= 0:
            break

        # Taille basée sur le risque réel
        taille = risque_monnaie / risque_prix

        valeur_position = taille * entree

        # Frais d'entrée
        frais_entree = valeur_position * frais_rate

        capital -= frais_entree

        capital_avant_trade = capital

        # -----------------------------------------------------
        # SORTIES PARTIELLES
        # -----------------------------------------------------

        # 30 % à TP1
        # 30 % à TP2
        # 40 % à TP3

        fractions = {
            "TP1": 0.30,
            "TP2": 0.30,
            "TP3": 0.40
        }

        remaining = 1.0

        realise_r = 0.0
        frais_sortie = 0.0

        tp1_hit = False
        tp2_hit = False
        tp3_hit = False
        stop_hit = False

        sortie_date = None
        sortie_prix = None
        resultat = "EXPIRATION"

        max_favorable = 0.0
        max_adverse = 0.0

        # -----------------------------------------------------
        # PARCOURS DES BOUGIES FUTURES
        # -----------------------------------------------------

        fin = min(
            i + 1 + max_bougies_trade,
            len(df)
        )

        exit_index = fin - 1

        for j in range(i + 1, fin):

            bougie = df.iloc[j]

            high = float(bougie["High"])
            low = float(bougie["Low"])

            # -------------------------------------------------
            # MFE / MAE
            # -------------------------------------------------

            if biais == "Haussier":

                favorable = high - entree
                adverse = entree - low

            else:

                favorable = entree - low
                adverse = high - entree

            if risque_prix > 0:

                max_favorable = max(
                    max_favorable,
                    favorable / risque_prix
                )

                max_adverse = max(
                    max_adverse,
                    adverse / risque_prix
                )

            # -------------------------------------------------
            # ORDRE DE PRIORITÉ
            # -------------------------------------------------
            #
            # Si TP et SL sont touchés dans la même bougie,
            # nous considérons le STOP en premier.
            #
            # C'est volontairement conservateur.
            # -------------------------------------------------

            if biais == "Haussier":

                stop_touche = low <= stop_loss
                tp1_touche = high >= tp1
                tp2_touche = high >= tp2
                tp3_touche = high >= tp3

            else:

                stop_touche = high >= stop_loss
                tp1_touche = low <= tp1
                tp2_touche = low <= tp2
                tp3_touche = low <= tp3

            # -------------------------------------------------
            # STOP
            # -------------------------------------------------

            if stop_touche:

                if remaining > 0:

                    if biais == "Haussier":
                        prix_stop_execution = stop_loss * (
                            1 - slippage_rate
                        )
                    else:
                        prix_stop_execution = stop_loss * (
                            1 + slippage_rate
                        )

                    part_valeur = (
                        valeur_position
                        * remaining
                    )

                    frais = part_valeur * frais_rate
                    frais_sortie += frais

                    # Perte correspondant au prix de sortie
                    perte_prix = (
                        entree - prix_stop_execution
                        if biais == "Haussier"
                        else prix_stop_execution - entree
                    )

                    pnl = (
                        -perte_prix
                        * taille
                        * remaining
                    )

                    capital += pnl
                    capital -= frais

                    realise_r += (
                        (pnl / risque_monnaie)
                    )

                remaining = 0
                stop_hit = True
                resultat = "STOP"

                sortie_date = df.index[j]
                sortie_prix = stop_loss
                exit_index = j

                break

            # -------------------------------------------------
            # TP3
            # -------------------------------------------------

            if tp3_touche and not tp3_hit:

                fraction = fractions["TP3"]

                if fraction > remaining:
                    fraction = remaining

                if fraction > 0:

                    prix_sortie_tp = (
                        tp3 * (1 - slippage_rate)
                        if biais == "Haussier"
                        else tp3 * (1 + slippage_rate)
                    )

                    part_valeur = (
                        valeur_position
                        * fraction
                    )

                    frais = part_valeur * frais_rate
                    frais_sortie += frais

                    gain_prix = (
                        prix_sortie_tp - entree
                        if biais == "Haussier"
                        else entree - prix_sortie_tp
                    )

                    pnl = (
                        gain_prix
                        * taille
                        * fraction
                    )

                    capital += pnl
                    capital -= frais

                    realise_r += (
                        pnl / risque_monnaie
                    )

                    remaining -= fraction

                tp3_hit = True
                sortie_date = df.index[j]
                sortie_prix = tp3

                if remaining <= 0.000001:

                    remaining = 0
                    resultat = "TP3"
                    exit_index = j
                    break

            # -------------------------------------------------
            # TP2
            # -------------------------------------------------

            if tp2_touche and not tp2_hit:

                fraction = fractions["TP2"]

                if fraction > remaining:
                    fraction = remaining

                if fraction > 0:

                    prix_sortie_tp = (
                        tp2 * (1 - slippage_rate)
                        if biais == "Haussier"
                        else tp2 * (1 + slippage_rate)
                    )

                    part_valeur = (
                        valeur_position
                        * fraction
                    )

                    frais = part_valeur * frais_rate
                    frais_sortie += frais

                    gain_prix = (
                        prix_sortie_tp - entree
                        if biais == "Haussier"
                        else entree - prix_sortie_tp
                    )

                    pnl = (
                        gain_prix
                        * taille
                        * fraction
                    )

                    capital += pnl
                    capital -= frais

                    realise_r += (
                        pnl / risque_monnaie
                    )

                    remaining -= fraction

                tp2_hit = True
                sortie_date = df.index[j]
                sortie_prix = tp2

            # -------------------------------------------------
            # TP1
            # -------------------------------------------------

            if tp1_touche and not tp1_hit:

                fraction = fractions["TP1"]

                if fraction > remaining:
                    fraction = remaining

                if fraction > 0:

                    prix_sortie_tp = (
                        tp1 * (1 - slippage_rate)
                        if biais == "Haussier"
                        else tp1 * (1 + slippage_rate)
                    )

                    part_valeur = (
                        valeur_position
                        * fraction
                    )

                    frais = part_valeur * frais_rate
                    frais_sortie += frais

                    gain_prix = (
                        prix_sortie_tp - entree
                        if biais == "Haussier"
                        else entree - prix_sortie_tp
                    )

                    pnl = (
                        gain_prix
                        * taille
                        * fraction
                    )

                    capital += pnl
                    capital -= frais

                    realise_r += (
                        pnl / risque_monnaie
                    )

                    remaining -= fraction

                tp1_hit = True
                sortie_date = df.index[j]
                sortie_prix = tp1

            # -------------------------------------------------
            # FIN SI TOUS LES TP SONT ATTEINTS
            # -------------------------------------------------

            if remaining <= 0.000001:

                remaining = 0
                resultat = "TP3"
                exit_index = j
                break

        # -----------------------------------------------------
        # EXPIRATION DU TRADE
        # -----------------------------------------------------

        if remaining > 0:

            derniere_bougie = df.iloc[exit_index]

            prix_expiration = float(
                derniere_bougie["Close"]
            )

            if biais == "Haussier":
                prix_execution = (
                    prix_expiration
                    * (1 - slippage_rate)
                )
            else:
                prix_execution = (
                    prix_expiration
                    * (1 + slippage_rate)
                )

            part_valeur = (
                valeur_position
                * remaining
            )

            frais = part_valeur * frais_rate
            frais_sortie += frais

            pnl = (
                (
                    prix_execution - entree
                    if biais == "Haussier"
                    else entree - prix_execution
                )
                * taille
                * remaining
            )

            capital += pnl
            capital -= frais

            realise_r += (
                pnl / risque_monnaie
            )

            sortie_date = df.index[exit_index]
            sortie_prix = prix_expiration

            remaining = 0

            if realise_r > 0:
                resultat = "EXPIRATION_GAIN"
            elif realise_r < 0:
                resultat = "EXPIRATION_PERTE"
            else:
                resultat = "BREAKEVEN"

        # -----------------------------------------------------
        # STATISTIQUES DU TRADE
        # -----------------------------------------------------

        profit = capital - capital_avant_trade

        duree = max(
            1,
            exit_index - i
        )

        rendement_trade = (
            profit / capital_avant_trade
        ) * 100 if capital_avant_trade != 0 else 0

        trades.append({
            "date_entree": df.index[i],
            "date_sortie": sortie_date,
            "duree_bougies": duree,
            "score": int(score),
            "signal": signal,
            "confiance": confiance,
            "strategie": strategie.get(
                "nom",
                "Inconnue"
            ),
            "biais": biais,
            "entree": entree,
            "stop_loss": stop_loss,
            "tp1": tp1,
            "tp2": tp2,
            "tp3": tp3,
            "prix_sortie": sortie_prix,
            "resultat": resultat,
            "multiple_R": realise_r,
            "profit": profit,
            "rendement_trade": rendement_trade,
            "frais": frais_entree + frais_sortie,
            "MFE_R": max_favorable,
            "MAE_R": max_adverse,
            "capital": capital
        })

        # -----------------------------------------------------
        # IMPORTANT :
        # ON REPREND APRÈS LA FIN DU TRADE
        # DONC AUCUN CHEVAUCHEMENT
        # -----------------------------------------------------

        i = exit_index + 1

    # ---------------------------------------------------------
    # AUCUN TRADE
    # ---------------------------------------------------------

    if not trades:

        return {
            "statut": "AUCUN_TRADE",
            "message": "Aucun trade valide trouvé.",
            "trades": pd.DataFrame(),
            "capital_initial": capital_initial,
            "capital_final": capital
        }

    # ---------------------------------------------------------
    # DATAFRAME FINAL
    # ---------------------------------------------------------

    df_trades = pd.DataFrame(trades)

    # ---------------------------------------------------------
    # STATISTIQUES PRINCIPALES
    # ---------------------------------------------------------

    nb_trades = len(df_trades)

    gagnants = int(
        (df_trades["profit"] > 0).sum()
    )
    perdants = int(
        (df_trades["profit"] < 0).sum()
    )

    breakeven = int(
        (df_trades["profit"] == 0).sum()
    )

    winrate = (
        gagnants / nb_trades * 100
        if nb_trades > 0
        else 0
    )

    profit_total = float(
        df_trades["profit"].sum()
    )

    rendement = (
        (capital - capital_initial)
        / capital_initial
    ) * 100

    # ---------------------------------------------------------
    # GAINS / PERTES
    # ---------------------------------------------------------

    gains = float(
        df_trades.loc[
            df_trades["profit"] > 0,
            "profit"
        ].sum()
    )

    pertes = abs(
        float(
            df_trades.loc[
                df_trades["profit"] < 0,
                "profit"
            ].sum()
        )
    )

    profit_factor = (
        gains / pertes
        if pertes > 0
        else float("inf")
    )

    # ---------------------------------------------------------
    # EXPECTANCY
    # ---------------------------------------------------------

    expectancy_R = float(
        df_trades["multiple_R"].mean()
    )

    expectancy_dollars = float(
        df_trades["profit"].mean()
    )

    # ---------------------------------------------------------
    # MOYENNES
    # ---------------------------------------------------------

    trades_gagnants = df_trades[
        df_trades["profit"] > 0
    ]

    trades_perdants = df_trades[
        df_trades["profit"] < 0
    ]

    gain_moyen = (
        float(trades_gagnants["profit"].mean())
        if not trades_gagnants.empty
        else 0
    )

    perte_moyenne = (
        float(trades_perdants["profit"].mean())
        if not trades_perdants.empty
        else 0
    )

    R_moyen_gagnant = (
        float(trades_gagnants["multiple_R"].mean())
        if not trades_gagnants.empty
        else 0
    )

    R_moyen_perdant = (
        float(trades_perdants["multiple_R"].mean())
        if not trades_perdants.empty
        else 0
    )

    # ---------------------------------------------------------
    # MEILLEUR / PIRE TRADE
    # ---------------------------------------------------------

    meilleur_trade = float(
        df_trades["profit"].max()
    )

    pire_trade = float(
        df_trades["profit"].min()
    )

    meilleur_R = float(
        df_trades["multiple_R"].max()
    )

    pire_R = float(
        df_trades["multiple_R"].min()
    )

    # ---------------------------------------------------------
    # DRAWDOWN
    # ---------------------------------------------------------

    equity = df_trades["capital"].astype(float)

    peak = equity.cummax()

    drawdown = (
        equity / peak - 1
    ) * 100

    max_drawdown = abs(
        float(drawdown.min())
    )

    # ---------------------------------------------------------
    # SHARPE PAR TRADE
    # ---------------------------------------------------------

    rendements = df_trades[
        "rendement_trade"
    ].astype(float) / 100.0

    if len(rendements) > 1 and rendements.std() > 0:

        sharpe = (
            rendements.mean()
            / rendements.std()
        ) * np.sqrt(len(rendements))

    else:
        sharpe = 0.0

    # ---------------------------------------------------------
    # WIN / LOSS STREAKS
    # ---------------------------------------------------------

    meilleure_serie_gains = 0
    pire_serie_pertes = 0

    serie_gains = 0
    serie_pertes = 0

    for p in df_trades["profit"]:

        if p > 0:

            serie_gains += 1
            serie_pertes = 0

        elif p < 0:

            serie_pertes += 1
            serie_gains = 0

        else:

            serie_gains = 0
            serie_pertes = 0

        meilleure_serie_gains = max(
            meilleure_serie_gains,
            serie_gains
        )

        pire_serie_pertes = max(
            pire_serie_pertes,
            serie_pertes
        )

    # ---------------------------------------------------------
    # DURÉE MOYENNE
    # ---------------------------------------------------------

    duree_moyenne = float(
        df_trades["duree_bougies"].mean()
    )

    # ---------------------------------------------------------
    # STATISTIQUES PAR STRATÉGIE
    # ---------------------------------------------------------

    statistiques_strategies = (
        df_trades
        .groupby("strategie")
        .agg(
            trades=("profit", "count"),
            winrate=("profit", lambda x: (
                (x > 0).mean() * 100
            )),
            profit=("profit", "sum"),
            R_moyen=("multiple_R", "mean")
        )
        .reset_index()
    )

    # ---------------------------------------------------------
    # STATISTIQUES PAR SIGNAL
    # ---------------------------------------------------------

    statistiques_signaux = (
        df_trades
        .groupby("signal")
        .agg(
            trades=("profit", "count"),
            winrate=("profit", lambda x: (
                (x > 0).mean() * 100
            )),
            profit=("profit", "sum"),
            R_moyen=("multiple_R", "mean")
        )
        .reset_index()
    )

    # ---------------------------------------------------------
    # STATISTIQUES PAR BIAIS
    # ---------------------------------------------------------

    statistiques_biais = (
        df_trades
        .groupby("biais")
        .agg(
            trades=("profit", "count"),
            winrate=("profit", lambda x: (
                (x > 0).mean() * 100
            )),
            profit=("profit", "sum"),
            R_moyen=("multiple_R", "mean")
        )
        .reset_index()
    )

    # ---------------------------------------------------------
    # SCORE DE ROBUSTESSE
    # ---------------------------------------------------------

    score_robustesse = 0.0

    if profit_factor >= 1.30:
        score_robustesse += 25
    elif profit_factor >= 1.10:
        score_robustesse += 15

    if expectancy_R > 0.20:
        score_robustesse += 20
    elif expectancy_R > 0:
        score_robustesse += 10

    if winrate >= 50:
        score_robustesse += 15
    elif winrate >= 40:
        score_robustesse += 10

    if max_drawdown < 10:
        score_robustesse += 20
    elif max_drawdown < 20:
        score_robustesse += 10

    if nb_trades >= 100:
        score_robustesse += 20
    elif nb_trades >= 50:
        score_robustesse += 10

    score_robustesse = int(
        min(100, score_robustesse)
    )

    # ---------------------------------------------------------
    # COURBE D'ÉQUITÉ
    # ---------------------------------------------------------

    equity_df = pd.DataFrame(
        equity_points
    )

    if not equity_df.empty:

        equity_df = equity_df.drop_duplicates(
            subset=["date"]
        )

        equity_df = equity_df.set_index(
            "date"
        )

    # ---------------------------------------------------------
    # RÉSULTAT FINAL
    # ---------------------------------------------------------

    return {
        "statut": "OK",
        "message": "Backtest professionnel terminé.",

        "trades": df_trades,

        "equity_curve": equity_df,

        "capital_initial": capital_initial,
        "capital_final": capital,

        "profit_total": profit_total,
        "rendement": rendement,

        "nb_trades": nb_trades,
        "gagnants": gagnants,
        "perdants": perdants,
        "breakeven": breakeven,

        "winrate": winrate,

        "profit_factor": profit_factor,

        "expectancy_R": expectancy_R,
        "expectancy_dollars": expectancy_dollars,

        "gain_moyen": gain_moyen,
        "perte_moyenne": perte_moyenne,

        "R_moyen_gagnant": R_moyen_gagnant,
        "R_moyen_perdant": R_moyen_perdant,

        "meilleur_trade": meilleur_trade,
        "pire_trade": pire_trade,

        "meilleur_R": meilleur_R,
        "pire_R": pire_R,

        "max_drawdown": max_drawdown,

        "sharpe": float(sharpe),

        "meilleure_serie_gains": meilleure_serie_gains,
        "pire_serie_pertes": pire_serie_pertes,

        "duree_moyenne": duree_moyenne,

        "statistiques_strategies":
            statistiques_strategies,

        "statistiques_signaux":
            statistiques_signaux,

        "statistiques_biais":
            statistiques_biais,

        "score_robustesse":
            score_robustesse,

        "frais_bps": frais_bps,
        "slippage_bps": slippage_bps,
        "max_bougies_trade": max_bougies_trade
      }
        
def generer_scenarios(ind, score, strategie, plan, setup):
    """
    Génère les scénarios principaux du marché à partir de l'analyse
    technique, du setup et du plan de trade.
    """

    # ---------------------------------------------------------
    # 1. Aucun trade
    # ---------------------------------------------------------
    if plan.get("statut") != "TRADE":
        return {
            "principal": {
                "direction": "⏸️ Neutre",
                "probabilite": 0,
                "condition": "Attendre une configuration plus claire."
            },
            "adverse": {
                "direction": "⚠️ Risque",
                "probabilite": 0,
                "condition": "Le marché reste indécis."
            },
            "neutre": {
                "direction": "↔️ Consolidation",
                "probabilite": 100,
                "condition": "Absence de configuration exploitable."
            },
            "decision": "ATTENDRE"
        }

    # ---------------------------------------------------------
    # 2. Lecture sécurisée des indicateurs
    # ---------------------------------------------------------
    def dernier(nom, defaut=0.0):
        try:
            valeur = float(ind[nom].iloc[-1])
            return valeur if np.isfinite(valeur) else defaut
        except Exception:
            return defaut

    prix = dernier("close")
    ema20 = dernier("ema20", prix)
    ema50 = dernier("ema50", prix)
    ema200 = dernier("ema200", prix)
    rsi = dernier("rsi", 50)
    momentum = dernier("momentum")
    macd = dernier("macd")
    macd_signal = dernier("signal")
    atr = dernier("atr", prix * 0.01)

    biais = strategie.get("biais", "Neutre")
    qualite = int(setup.get("qualite", 50))
    confluence = int(setup.get("confluence", 0))

    # ---------------------------------------------------------
    # 3. Score de confirmation du scénario
    # ---------------------------------------------------------
    confirmations = 0

    if biais == "Haussier":

        if ema20 > ema50:
            confirmations += 1

        if ema50 > ema200:
            confirmations += 1

        if prix > ema200:
            confirmations += 1

        if momentum > 0:
            confirmations += 1

        if macd > macd_signal:
            confirmations += 1

        if 45 <= rsi <= 68:
            confirmations += 1

    elif biais == "Baissier":

        if ema20 < ema50:
            confirmations += 1

        if ema50 < ema200:
            confirmations += 1

        if prix < ema200:
            confirmations += 1

        if momentum < 0:
            confirmations += 1

        if macd < macd_signal:
            confirmations += 1

        if 32 <= rsi <= 55:
            confirmations += 1

    # ---------------------------------------------------------
    # 4. Probabilité du scénario principal
    # ---------------------------------------------------------
    probabilite_principale = (
        35
        + (qualite * 0.35)
        + (confluence * 0.15)
        + (confirmations * 2)
    )

    probabilite_principale = int(
        max(35, min(85, probabilite_principale))
    )

    # ---------------------------------------------------------
    # 5. Scénario adverse
    # ---------------------------------------------------------
    probabilite_adverse = int(
        max(8, min(45, 100 - probabilite_principale))
    )

    # ---------------------------------------------------------
    # 6. Scénario neutre
    # ---------------------------------------------------------
    probabilite_neutre = max(
        5,
        100 - probabilite_principale - probabilite_adverse
    )

    # ---------------------------------------------------------
    # 7. Conditions du scénario principal
    # ---------------------------------------------------------
    if biais == "Haussier":

        condition_principale = (
            f"Maintien du prix au-dessus de {ema50:,.4f} "
            f"avec momentum positif et maintien de la structure haussière."
        )

        condition_adverse = (
            f"Perte de {ema50:,.4f} suivie d'une détérioration du momentum "
            f"et d'un affaiblissement de la structure haussière."
        )

        direction_principale = "🟢 Poursuite haussière"
        direction_adverse = "🔴 Invalidation haussière"

    elif biais == "Baissier":

        condition_principale = (
            f"Maintien du prix sous {ema50:,.4f} "
            f"avec momentum négatif et maintien de la structure baissière."
        )

        condition_adverse = (
            f"Reprise de {ema50:,.4f} accompagnée d'un momentum positif "
            f"et d'un affaiblissement de la structure baissière."
        )

        direction_principale = "🔴 Poursuite baissière"
        direction_adverse = "🟢 Invalidation baissière"

    else:

        direction_principale = "↔️ Consolidation"
        direction_adverse = "⚠️ Mouvement imprévisible"

        condition_principale = (
            "Le marché reste sans direction dominante et évolue dans une zone "
            "de consolidation."
        )

        condition_adverse = (
            "Une accélération soudaine du prix peut provoquer une sortie "
            "de la zone actuelle."
        )

    # ---------------------------------------------------------
    # 8. Scénario neutre
    # ---------------------------------------------------------
    condition_neutre = (
        f"Le prix oscille autour des niveaux actuels sans confirmation "
        f"suffisante pour poursuivre le mouvement."
    )

    # ---------------------------------------------------------
    # 9. Ajustement selon l'ATR
    # ---------------------------------------------------------
    atr_pct = (atr / prix * 100) if prix > 0 else 0

    if atr_pct > 5:
        condition_adverse += (
            " La volatilité élevée augmente le risque de mouvements brusques."
        )

    # ---------------------------------------------------------
    # 10. Décision globale
    # ---------------------------------------------------------
    if probabilite_principale >= 70 and qualite >= 75:
        decision = "SCENARIO_PRINCIPAL_FORT"
    elif probabilite_principale >= 60:
        decision = "SCENARIO_PRINCIPAL"
    else:
        decision = "ATTENDRE_CONFIRMATION"
    # ---------------------------------------------------------
    # 11. Retour des scénarios
    # ---------------------------------------------------------
    probabilite_adverse = max(0, 100 - probabilite_principale)
    probabilite_neutre = 0

    return {
        "principal": {
            "direction": direction_principale,
            "probabilite": round(probabilite_principale, 1),
            "condition": condition_principale
        },
        "adverse": {
            "direction": direction_adverse,
            "probabilite": round(probabilite_adverse, 1),
            "condition": condition_adverse
        },
        "neutre": {
            "direction": "↔️ Neutre",
            "probabilite": probabilite_neutre,
            "condition": condition_neutre
        },
        "decision": decision
    } 
# ============================================================
# 🛡️ GESTIONNAIRE DE RISQUE — PREDITRADE AI V1
# ============================================================
def calculer_risque_trade(plan, capital=10000, risque_pct=1.0):
    if plan["statut"]!= "TRADE":
        return {"statut": "NO_TRADE", "capital": capital, "risque_pct": risque_pct, "risque_montant": 0, "distance_sl": 0, "taille_position": 0}
    entree = float(plan["entree"])
    stop_loss = float(plan["stop_loss"])
    distance_sl = abs(entree - stop_loss)
    if distance_sl <= 0:
        return {"statut": "NO_TRADE", "capital": capital, "risque_pct": risque_pct, "risque_montant": 0, "distance_sl": 0, "taille_position": 0}
    risque_montant = capital * (risque_pct / 100)
    taille_position = risque_montant / distance_sl
    return {"statut": "TRADE", "capital": capital, "risque_pct": risque_pct, "risque_montant": risque_montant, "distance_sl": distance_sl, "taille_position": taille_position}

@st.cache_resource
def gemini_client():
    try:
        from google import genai
        return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
    except: return None

def assistant_gemini(q,c):
    if not (st.session_state.is_premium or reglage_bool("gratuit_assistant_ia")): return "⚠️ Premium."
    cl=gemini_client()
    if cl is None: return "⚠️ Gemini non configuré."
    r=cl.models.generate_content(model="gemini-2.0-flash",contents=f"Tu es PrediTrade AI, expert trading. Français 5 phrases max.\nQuestion:{q}\nContexte:{c}"); return r.text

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
def scanner_notifications_complet():
    initialiser_notifications()
    pref = st.session_state.notification_preferences

    if not pref.get("enabled", True):
        return []

    al = []
    alertes_existantes = st.session_state.get("notifications", [])

    def trouver_alerte_existante(actif):
        for alerte in alertes_existantes:
            if alerte.get("actif") == actif:
                return alerte
        return None

    ordre_confiance = [
        "Faible",
        "Moyenne",
        "Élevée",
        "Très élevée"
    ]

    confiance_min = pref.get("min_confidence", "Moyenne")
    qualite_min = pref.get("min_quality", 60)
    seuil_score = pref.get("threshold", 75)

    for nom in pref.get("assets", []):

        ancienne_alerte = trouver_alerte_existante(nom)

        cat = None
        sym = None

        for c, a in ASSETS.items():
            if nom in a:
                cat = c
                sym = a[nom]
                break

        if not sym:
            continue

        try:
            df = charger_donnees(sym, cat)

            if df.empty:
                continue

            ind = indicateurs(df)
            score, signal, conf = prediscore(ind)

            # ==========================================
            # FILTRE CONFIANCE
            # ==========================================

            if conf in ordre_confiance:
                if ordre_confiance.index(conf) < ordre_confiance.index(confiance_min):
                    continue

            # ==========================================
            # FILTRE PREDISCORE
            # ==========================================

            if score < seuil_score:
                continue

            # ==========================================
            # TECHNIQUE
            # ==========================================

            strategie = selectionner_technique(
                ind,
                score,
                signal
            )

            qualite = strategie.get("qualite", 0)

            # ==========================================
            # FILTRE QUALITÉ
            # ==========================================

            if qualite < qualite_min:
                continue

            # ==========================================
            # ÉVOLUTION DE L'ALERTE
            # ==========================================

            variation_score = 0

            if ancienne_alerte:
                variation_score = score - ancienne_alerte.get(
                    "score",
                    score
                )

            etat_alerte = "🆕 NOUVELLE"

            if ancienne_alerte:

                if variation_score >= 5:
                    etat_alerte = "📈 RENFORCÉE"

                elif variation_score <= -5:
                    etat_alerte = "📉 AFFAIBLIE"

                else:
                    etat_alerte = "🔁 STABLE"

            # ==========================================
            # PLAN DE TRADE
            # ==========================================

            plan = generer_plan_trade(
                ind,
                strategie
            )

            if plan.get("statut") != "TRADE":
                continue

            if "ATTENDRE" in signal:
                continue

            # ==========================================
            # APPROCHE
            # ==========================================

            approche = selectionner_approche(
                ind,
                score,
                strategie,
                plan
            )
            niveau_urgence = niveau_urgence_alerte(
            score,
            conf,
            qualite
            )

            # ==========================================
            # AUTORISATION DE L'ALERTE
            # ==========================================

            aut = False

            if (
                "ACHAT FORT" in signal
                and pref.get("buy_strong", True)
            ):
                aut = True

            elif (
                signal == "🟢 ACHAT"
                and pref.get("buy", True)
            ):
                aut = True

            elif (
                "VENTE" in signal
                and pref.get("sell", False)
            ):
                aut = True

            if not aut:
                continue

            # ==========================================
            # CRÉATION DE LA NOTIFICATION
            # ==========================================

            notification = ajouter_notification(
                nom,
                score,
                signal,
                conf,
                strategie.get("nom", "Pas de trade"),
                qualite,
                approche.get("approche", "ATTENDRE"),
                approche.get("levier", "0x"),
                approche.get("raison", ""),
                niveau_urgence
            )

            if notification:

                al.append({
                    "Actif": nom,
                    "Score": score,
                    "État": etat_alerte,
                    "Variation": variation_score,
                    "Signal": signal,
                    "Confiance": conf,
                    "Technique": strategie.get(
                        "nom",
                        "Pas de trade"
                    ),
                    "Qualité": qualite,
                    "Approche": approche.get(
                        "approche",
                        "ATTENDRE"
                    ),
                    "Levier": approche.get(
                        "levier",
                        "0x"
                    ),
                    "Raison": approche.get(
                        "raison",
                        ""
                    ),
                    "Niveau": niveau_urgence
                })

        except Exception:
            continue

    return al

for k, v in [("logged_in", False),("is_premium", False),("user_email", ""),("cash", 10000.0),("history", []),("operations", []),("show_landing", True),("show_login", True),("trial_until", None),("portfolio", {})]:
    if k not in st.session_state: st.session_state[k] = v

initialiser_notifications()

AVERTISSEMENT_LEGAL = (
    "⚠️ PrediTrade AI fournit des analyses probabilistes à titre informatif. "
    "Elles ne constituent pas un conseil financier personnalisé et ne garantissent "
    "aucun rendement. Investir comporte un risque de perte en capital."
)

ASSETS = {
    "Crypto": {"Bitcoin (BTC)": "BTC","Ethereum (ETH)": "ETH","Solana (SOL)": "SOL","BNB": "BNB","XRP": "XRP","Cardano (ADA)": "ADA","Dogecoin (DOGE)": "DOGE"},
    "Forex": {"EUR/USD": "EURUSD","GBP/USD": "GBPUSD","USD/JPY": "USDJPY","USD/CHF": "USDCHF","AUD/USD": "AUDUSD","USD/CAD": "USDCAD"},
    "Matières Premières": {"Or (XAU)": "XAU","Pétrole WTI": "WTI","Pétrole Brent": "BRENT","Argent (XAG)": "XAG"},
    "Actions": {"Apple (AAPL)": "AAPL","Microsoft (MSFT)": "MSFT","NVIDIA (NVDA)": "NVDA","Amazon (AMZN)": "AMZN","Tesla (TSLA)": "TSLA","Meta (META)": "META","Alphabet (GOOGL)": "GOOGL"},
    "Indices": {"S&P 500": "SPY","NASDAQ 100": "QQQ","Dow Jones": "DIA"},
    "ETF": {"SPDR S&P 500 ETF": "SPY","Invesco QQQ": "QQQ","iShares Core S&P 500": "IVV"}
}

# Jeton de notification transmis par l'application Android (?fcm_token=...)
try:
    _jeton_push = st.query_params.get("fcm_token")
except Exception:
    _jeton_push = None
if _jeton_push and 20 <= len(_jeton_push) <= 4096:
    st.session_state.fcm_token = _jeton_push

# Restauration de la session à partir du cookie (après un rafraîchissement)
if not st.session_state.get("logged_in", False) and not st.session_state.get("session_restauree_essai"):
    try:
        _jeton = cookie_manager.get(SESSION_COOKIE)
    except Exception:
        _jeton = None
    if _jeton:
        st.session_state.session_restauree_essai = True
        try:
            _utilisateur = restaurer_session(_jeton)
        except Exception as e:
            print(f"Erreur restauration de session : {e}")
            _utilisateur = None
        if _utilisateur:
            st.session_state.logged_in = True
            st.session_state.user_email = _utilisateur["email"]
            st.session_state.is_premium = _utilisateur["premium"]
            try:
                st.session_state.trial_until = (
                    datetime.fromisoformat(_utilisateur["trial_until"])
                    if _utilisateur.get("trial_until") else None
                )
            except (ValueError, TypeError):
                st.session_state.trial_until = None
            st.session_state.session_token = _jeton
            st.session_state.show_landing = False
            st.session_state.show_login = False

if not st.session_state.get("logged_in", False):
    st.set_page_config(
        page_title="PrediTrade AI",
        page_icon="📈",
        layout="centered"
    )
   
    st.markdown(
        '<style>.block-container{max-width:520px !important;}</style>'
        '<div class="pt-auth-head">' + logo_html("pt-auth-logo") +
        '<div class="pt-auth-title">PrediTrade AI</div>'
        '<div class="pt-auth-sub">Analysez les marchés avec l\'IA et entraînez-vous '
        'sur un compte démo de 10 000 USD.</div></div>',
        unsafe_allow_html=True,
    )

    # ÉCRAN DE NOUVEAU MOT DE PASSE (après validation du code de réinitialisation)
    if st.session_state.get("reset_autorise_email"):
        st.subheader("Choisis un nouveau mot de passe")
        limite = st.session_state.get("reset_autorise_jusqua")

        if not limite or datetime.now() > limite:
            st.session_state.pop("reset_autorise_email", None)
            st.session_state.pop("reset_autorise_jusqua", None)
            st.error("Le délai est dépassé. Recommence la réinitialisation.")
        else:
            nouveau = st.text_input("Nouveau mot de passe", type="password", key="reset_pw")
            confirmation = st.text_input("Confirmer le mot de passe", type="password", key="reset_pw2")
            st.caption("Le mot de passe doit contenir au minimum 6 caractères.")

            if st.button("Enregistrer le nouveau mot de passe", type="primary", use_container_width=True):
                if len(nouveau) < 6:
                    st.error("Le mot de passe doit contenir au moins 6 caractères.")
                elif nouveau != confirmation:
                    st.error("Les deux mots de passe ne correspondent pas.")
                else:
                    try:
                        ok = update_password(st.session_state["reset_autorise_email"], nouveau)
                    except Exception as e:
                        print(f"Erreur réinitialisation : {e}")
                        ok = False
                    if ok:
                        st.session_state.pop("reset_autorise_email", None)
                        st.session_state.pop("reset_autorise_jusqua", None)
                        st.session_state["reset_succes"] = True
                        st.rerun()
                    else:
                        st.error("Impossible d'enregistrer le mot de passe. Réessaie.")

        if st.button("Annuler", use_container_width=True):
            st.session_state.pop("reset_autorise_email", None)
            st.session_state.pop("reset_autorise_jusqua", None)
            st.rerun()

        st.stop()

    if st.session_state.pop("reset_succes", False):
        st.success("Mot de passe modifié. Tu peux te connecter avec ton nouveau mot de passe.")

    # ÉCRAN DE VÉRIFICATION PAR CODE
    if st.session_state.get("otp_en_attente", False):
        st.subheader("Vérification de sécurité")
        st.info(
            f"Un code a été envoyé à "
            f"{st.session_state.get('otp_email', '')}. "
            "Il expire dans 10 minutes."
        )

        code_saisi = st.text_input(
            "Code de vérification à 6 chiffres",
            max_chars=6,
            key="otp_code_saisi"
        )

        if st.button(
            "Vérifier le code",
            type="primary",
            use_container_width=True
        ):
            expiration = st.session_state.get("otp_expiration")
            tentatives = st.session_state.get("otp_tentatives", 0)

            if tentatives >= 5:
                st.session_state["otp_en_attente"] = False
                st.error(
                    "Trop de tentatives. Recommence la connexion."
                )

            elif not expiration or datetime.now() > expiration:
                st.session_state["otp_en_attente"] = False
                st.error(
                    "Le code a expiré. Recommence la connexion."
                )

            elif (
                len(code_saisi) != 6
                or not code_saisi.isdigit()
            ):
                st.session_state["otp_tentatives"] = tentatives + 1
                st.error("Saisis un code numérique à 6 chiffres.")

            else:
                hash_saisi = hashlib.sha256(
                    code_saisi.encode()
                ).hexdigest()

                hash_attendu = st.session_state.get("otp_hash", "")

                if not hmac.compare_digest(
                    hash_saisi, hash_attendu
                ):
                    st.session_state["otp_tentatives"] = tentatives + 1
                    st.error("Code incorrect.")
                else:
                    utilisateur = st.session_state.get(
                        "otp_utilisateur"
                    )

                    if not utilisateur:
                        st.session_state["otp_en_attente"] = False
                        st.error(
                            "Session de vérification invalide. "
                            "Recommence la connexion."
                        )
                    elif st.session_state.get("otp_action") == "reset":
                        # Code valide : autoriser le choix d'un nouveau mot de passe
                        for cle in ("otp_en_attente", "otp_hash", "otp_expiration",
                                    "otp_tentatives", "otp_utilisateur", "otp_action"):
                            st.session_state.pop(cle, None)
                        st.session_state["reset_autorise_email"] = utilisateur["email"]
                        st.session_state["reset_autorise_jusqua"] = (
                            datetime.now() + timedelta(minutes=10)
                        )
                        st.rerun()
                    else:
                        # Invalidation immédiate du code
                        st.session_state["otp_en_attente"] = False
                        st.session_state.pop("otp_hash", None)
                        st.session_state.pop("otp_expiration", None)
                        st.session_state.pop("otp_tentatives", None)
                        st.session_state.pop("otp_utilisateur", None)
                        st.session_state.pop("otp_action", None)

                        st.session_state.logged_in = True
                        st.session_state.user_email = utilisateur["email"]
                        st.session_state.is_premium = utilisateur["premium"]

                        if utilisateur.get("trial_until"):
                            try:
                                st.session_state.trial_until = (
                                    datetime.fromisoformat(
                                        utilisateur["trial_until"]
                                    )
                                )
                            except (ValueError, TypeError):
                                st.session_state.trial_until = None

                        st.session_state.show_landing = False
                        st.session_state.show_login = False

                        st.success("Connexion sécurisée réussie.")
                        st.rerun()

        if st.button(
            "Annuler et revenir à la connexion",
            use_container_width=True
        ):
            for cle in (
                "otp_en_attente",
                "otp_email",
                "otp_hash",
                "otp_expiration",
                "otp_tentatives",
                "otp_utilisateur",
                "otp_action",
                "otp_code_saisi",
            ):
                st.session_state.pop(cle, None)
            st.rerun()

        st.stop()

    # ÉCRAN NORMAL : CONNEXION OU INSCRIPTION
    mode_auth = st.segmented_control(
        "Accès",
        ["Connexion", "Créer un compte", "Mot de passe oublié"],
        default="Connexion",
        key="mode_auth",
        label_visibility="collapsed",
    ) or "Connexion"

    if mode_auth == "Connexion":
        st.subheader("Se connecter")

        email = st.text_input(
            "Adresse e-mail",
            placeholder="exemple@email.com",
            key="login_email"
        )
        password = st.text_input(
            "Mot de passe",
            type="password",
            key="login_password"
        )

        if st.button(
            "Se connecter",
            type="primary",
            use_container_width=True
        ):
            email = email.strip().lower()

            if not email or not password:
                st.error("Remplis tous les champs.")
            else:
                utilisateur = authenticate_user(email, password)

                if utilisateur:
                    succes, message = demarrer_verification(
                        email,
                        utilisateur,
                        "login"
                    )

                    if succes:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Email ou mot de passe incorrect.")

    elif mode_auth == "Mot de passe oublié":
        st.subheader("Réinitialiser ton mot de passe")
        st.caption("Saisis l'adresse de ton compte : tu recevras un code de vérification.")

        email = st.text_input(
            "Adresse e-mail",
            placeholder="exemple@email.com",
            key="reset_email"
        )

        if st.button("Recevoir un code", type="primary", use_container_width=True):
            email = email.strip().lower()
            if "@" not in email or "." not in email:
                st.error("Adresse e-mail invalide.")
            else:
                try:
                    utilisateur = get_user(email)
                except Exception as e:
                    print(f"Erreur recherche utilisateur : {e}")
                    utilisateur = None

                if utilisateur:
                    succes, message = demarrer_verification(email, utilisateur, "reset")
                    if not succes:
                        st.error(message)
                        st.stop()
                else:
                    demarrer_verification_factice(email, "reset")
                st.rerun()

    else:
        st.subheader("Créer ton compte")

        email = st.text_input(
            "Adresse e-mail",
            placeholder="exemple@email.com",
            key="register_email"
        )
        password = st.text_input(
            "Mot de passe",
            type="password",
            key="register_password"
        )
        password_confirm = st.text_input(
            "Confirmer le mot de passe",
            type="password",
            key="register_password_confirm"
        )

        st.caption(
            "Le mot de passe doit contenir au minimum 6 caractères."
        )
        try:
            _jours_essai = reglage_int("essai_jours")
        except Exception:
            _jours_essai = 0
        if _jours_essai:
            st.markdown(
                f'<div class="pt-offer"><b>{_jours_essai} jours de Premium offerts</b>'
                '<div>À la création du compte : analyses illimitées, radar en temps réel '
                'et assistant IA.</div></div>',
                unsafe_allow_html=True,
            )

        if st.button(
            "Créer mon compte",
            type="primary",
            use_container_width=True
        ):
            email = email.strip().lower()

            if not email or not password or not password_confirm:
                st.error("Remplis tous les champs.")
            elif "@" not in email or "." not in email:
                st.error("Adresse e-mail invalide.")
            elif len(password) < 6:
                st.error("Le mot de passe doit contenir au moins 6 caractères.")
            elif password != password_confirm:
                st.error("Les deux mots de passe ne correspondent pas.")
            else:
                succes, message = create_user(email, password)

                if succes:
                    utilisateur = get_user(email) or {
                        "email": email,
                        "premium": False,
                        "trial_until": None
                    }

                    envoi_ok, message_envoi = demarrer_verification(
                        email,
                        utilisateur,
                        "register"
                    )

                    if envoi_ok:
                        st.success(
                            "Compte créé. Vérifie ton e-mail "
                            "pour confirmer la connexion."
                        )
                        st.rerun()
                    else:
                        st.error(message_envoi)
                        st.warning(
                            "Le compte a été créé, mais le code n'a "
                            "pas pu être envoyé. Réessaie de te connecter."
                        )
                else:
                    st.error(message)

    st.markdown(
        '<div class="pt-auth-foot">Un code de vérification à 6 chiffres est envoyé '
        'par e-mail à chaque connexion.<br>Outil d\'aide à l\'analyse. '
        'Ne constitue pas un conseil financier.</div>',
        unsafe_allow_html=True,
    )
    st.stop()



def se_deconnecter():
    try:
        supprimer_session(st.session_state.get("session_token"))
    except Exception as e:
        print(f"Erreur suppression de session : {e}")
    try:
        if SESSION_COOKIE in cookie_manager.cookies:
            cookie_manager.delete(SESSION_COOKIE, key="delete_pt_session")
    except Exception:
        pass
    st.session_state.pop("session_token", None)
    try:
        supprimer_jeton_push(st.session_state.get("fcm_token"))
    except Exception:
        pass
    st.session_state.pop("fcm_token_pour", None)
    st.session_state.pop("donnees_chargees_pour", None)
    st.session_state.pop("is_admin", None)
    st.session_state.pop("premium_until", None)
    st.session_state.cash = CAPITAL_DEMO_INITIAL
    st.session_state.portfolio = {}
    st.session_state.operations = []
    st.session_state.history = []
    for _cle in ETAT_PERSISTANT + ("_etat_empreintes",):
        st.session_state.pop(_cle, None)
    st.session_state.session_restauree_essai = True
    st.session_state.logged_in = False
    st.session_state.user_email = ""
    st.session_state.is_premium = False
    st.session_state.trial_until = None
    st.session_state.pop("paiements_verifies", None)
    st.session_state.show_landing = True
    st.session_state.show_login = True
    st.rerun()


st.set_page_config(page_title="PrediTrade AI", page_icon="📈", layout="wide", initial_sidebar_state="auto")

with st.sidebar:
    st.markdown(
        '<div class="pt-brand">' + logo_html("pt-brand-logo") +
        '<div><div class="pt-brand-name">PrediTrade AI</div>'
        '<div class="pt-brand-sub">Assistant d\'analyse</div></div></div>',
        unsafe_allow_html=True,
    )
    if st.session_state.get("donnees_chargees_pour") != st.session_state.get("user_email"):
        try:
            (st.session_state.cash, st.session_state.portfolio,
             st.session_state.operations, st.session_state.history) = charger_donnees_utilisateur(
                st.session_state.get("user_email", "")
            )
            charger_etat_utilisateur(st.session_state.get("user_email", ""))
            st.session_state.is_admin = est_admin(st.session_state.get("user_email", ""))
            st.session_state.donnees_chargees_pour = st.session_state.get("user_email")
        except Exception as e:
            print(f"Erreur chargement des données : {e}")
    else:
        synchroniser_etat_utilisateur(st.session_state.get("user_email", ""))
    if st.session_state.get("fcm_token") and st.session_state.get("fcm_token_pour") != st.session_state.get("user_email"):
        try:
            enregistrer_jeton_push(st.session_state.get("user_email", ""), st.session_state.fcm_token)
            st.session_state.fcm_token_pour = st.session_state.get("user_email")
        except Exception as e:
            print(f"Erreur enregistrement du jeton push : {e}")
    if not st.session_state.get("session_token"):
        try:
            _jeton = creer_session_persistante(st.session_state.get("user_email", ""))
            cookie_manager.set(
                SESSION_COOKIE, _jeton, key="set_pt_session",
                expires_at=datetime.now() + timedelta(days=SESSION_DUREE_JOURS)
            )
            st.session_state.session_token = _jeton
        except Exception as e:
            print(f"Erreur création de session : {e}")
    actualiser_statut_premium()
    if not st.session_state.get("paiements_verifies"):
        st.session_state.paiements_verifies = True
        verifier_paiements_en_attente(st.session_state.get("user_email", ""))
    # Carte de statut affichée en bas de la barre latérale
    if trial_active():
        sec=max(0,int((st.session_state.trial_until-datetime.now()).total_seconds())); jours=sec//86400; heures=(sec//3600)%24
        try:
            _duree_essai = max(1, reglage_int("essai_jours")) * 86400
        except Exception:
            _duree_essai = 3 * 86400
        _pct = max(3, min(100, int(sec / _duree_essai * 100)))
        _carte_statut_html = (
            f'<div class="pt-side-card"><div class="pt-side-card-row"><span>Essai Premium</span>'
            f'<b>{jours} j {heures} h</b></div><div class="pt-progress"><div style="width:{_pct}%"></div></div></div>'
        )
    elif st.session_state.is_premium:
        _fin = st.session_state.get("premium_until")
        _carte_statut_html = (
            '<div class="pt-side-card"><div class="pt-side-card-row"><span>Premium actif</span>'
            f'<b>{"jusqu&#39;au " + _fin.strftime("%d/%m/%Y") if _fin else "illimité"}</b></div></div>'
        )
    else:
        _carte_statut_html = (
            '<div class="pt-side-card"><div class="pt-side-card-row"><span>Compte gratuit</span>'
            '<b>Passer Premium</b></div></div>'
        )
def analyser_multi_timeframe(symbole, categorie):
   """
   Analyse Multi-Timeframe de PrediTrade AI.

   Timeframes :
   - 15M : court terme
   - 1H  : intraday
   - 4H  : tendance principale
   - 1D  : contexte général

   Le PrediScore de chaque timeframe est calculé
   par la fonction officielle prediscore().
   """

   # =====================================================
   # CONFIGURATION DES TIMEFRAMES
   # =====================================================

   timeframes = {
      "15M": "15m",
      "1H": "1h",
      "4H": "4h",
      "1D": "1d"
   }

   resultats = []
   scores = []

   # =====================================================
   # ANALYSE DE CHAQUE TIMEFRAME
   # =====================================================

   for nom_tf, intervalle in timeframes.items():

      try:

         # -------------------------------------------------
         # CHARGEMENT DES DONNÉES
         # -------------------------------------------------

         df_tf = charger_donnees(
               symbole,
               categorie,
               interval=intervalle
         )

         if df_tf is None or df_tf.empty:
               continue

         # -------------------------------------------------
         # VÉRIFICATION DES DONNÉES
         # -------------------------------------------------

         if len(df_tf) < 50:
               continue

         # -------------------------------------------------
         # CALCUL DES INDICATEURS
         # -------------------------------------------------

         ind_tf = indicateurs(df_tf)

         if ind_tf is None:
               continue

         # -------------------------------------------------
         # CALCUL DU VRAI PREDITRADE SCORE
         # -------------------------------------------------

         try:

               score_tf, signal_tf, confiance_tf = prediscore(
                  ind_tf
               )

               score_tf = float(score_tf)

         except Exception:

               continue

         # -------------------------------------------------
         # SÉCURISATION DU SCORE
         # -------------------------------------------------

         score_tf = max(
               0.0,
               
            
         min(100.0, score_tf)
         )

         # -------------------------------------------------
         # SÉCURISATION DU SIGNAL
         # -------------------------------------------------

         if signal_tf is None:
               signal_tf = "NEUTRE"

         signal_tf = str(
               signal_tf
         )

         # -------------------------------------------------
         # DÉTERMINATION DU BIAIS
         # -------------------------------------------------

         if score_tf >= 80:

               biais_tf = "Haussier"

         elif score_tf >= 70:

               biais_tf = "Haussier"

         elif score_tf >= 55:

               biais_tf = "Neutre"

         elif score_tf >= 40:

               biais_tf = "Prudent"

         else:

               biais_tf = "Baissier"

         # -------------------------------------------------
         # AJUSTEMENT DU BIAIS SELON LE SIGNAL
         # -------------------------------------------------

         if "ACHAT" in signal_tf.upper():

               biais_tf = "Haussier"

         elif "VENTE" in signal_tf.upper():

               biais_tf = "Baissier"

         elif (
               "ATTENDRE" in signal_tf.upper()
               or "NEUTRE" in signal_tf.upper()
         ):

               biais_tf = "Neutre"

         # -------------------------------------------------
         # ENREGISTREMENT
         # -------------------------------------------------

         resultats.append(
               {
                  "timeframe": nom_tf,
                  "interval": intervalle,
                  "score": round(
                     score_tf,
                     1
                  ),
                  "signal": signal_tf,
                  "biais": biais_tf,
                  "confiance": confiance_tf
               }
         )

         scores.append(
               score_tf
         )

      except Exception:

         # Un timeframe défaillant ne doit pas
         # empêcher les autres de fonctionner.
         continue

   # =====================================================
   # AUCUNE DONNÉE DISPONIBLE
   # =====================================================

   if not scores:

      return {
         "resultats": [],
         "concordance": "⚪ DONNÉES INSUFFISANTES",
         "biais": "Neutre",
         "force": 0,
         "score_global": 0,
         "etat_global": "DONNÉES INSUFFISANTES",
         "confiance": "Faible",
         "timeframes_analyses": 0,
         "timeframes_total": 4,
         "achats": 0,
         "ventes": 0,
         "neutres": 0
      }

   # =====================================================
   # SCORE GLOBAL MULTI-TIMEFRAME
   # =====================================================

   score_global = round(
      sum(scores) / len(scores),
      1
   )

   # =====================================================
   # COMPTAGE DES SIGNAUX
   # =====================================================

   achats = sum(
      1
      for resultat in resultats
      if resultat["signal"].upper()
      in [
         "ACHAT",
         "ACHAT FORT"
      ]
      or "ACHAT" in resultat["signal"].upper()
   )

   ventes = sum(
      1
      for resultat in resultats
      if (
         resultat["signal"].upper() == "VENTE"
         or "VENTE" in resultat["signal"].upper()
      )
   )

   neutres = (
      len(resultats)
      - achats
      - ventes
   )

   # Sécurité
   neutres = max(
      0,
      neutres
   )

   # =====================================================
   # BIAIS GLOBAL
   # =====================================================

   if achats > ventes:

      biais = "Haussier"

      force = round(
         (achats / len(resultats)) * 100
      )

   elif ventes > achats:

      biais = "Baissier"

      force = round(
         (ventes / len(resultats)) * 100
      )

   else:

      biais = "Mixte"
      force = 50

   # =====================================================
   # CONCORDANCE
   # =====================================================

   if len(resultats) == 1:

      concordance = "🟡 MODÉRÉE"

   elif achats == len(resultats):

      concordance = "🟢 TRÈS FORTE"

   elif ventes == len(resultats):

      concordance = "🔴 TRÈS FORTE"

   elif achats > ventes:

      concordance = "🟡 HAUSSIÈRE"

   elif ventes > achats:

      concordance = "🟠 BAISSIÈRE"

   else:

      concordance = "🟠 MIXTE"

   # =====================================================
   # NIVEAU DE CONFIANCE MTF
   # =====================================================

   if len(resultats) < 2:

      confiance = "Faible"

   elif len(resultats) == 2:

      confiance = "Modérée"

   elif len(resultats) == 3:

      confiance = "Bonne"

   else:

      confiance = "Élevée"

   # =====================================================
   # ÉTAT GLOBAL
   # =====================================================

   if score_global >= 80:

      etat_global = "ACHAT FORT"

   elif score_global >= 70:

      etat_global = "ACHAT"

   elif score_global >= 55:

      etat_global = "ATTENDRE"

   elif score_global >= 40:

      etat_global = "PRUDENCE"

   else:

      etat_global = "VENTE"

   # =====================================================
  # RÉSULTAT FINAL
   # =====================================================

   return {
      "resultats": resultats,

      "concordance": concordance,

      "biais": biais,

      "force": force,

      "score_global": score_global,

      "etat_global": etat_global,

      "confiance": confiance,

      "timeframes_analyses": len(resultats),

      "timeframes_total": 4,

      "achats": achats,

      "ventes": ventes,

      "neutres": neutres
         }                                                                   
def niveau_urgence_alerte(score, confiance, qualite):
    if score >= 90 and confiance == "Très élevée" and qualite >= 85:
        return "🔴 URGENTE"

    if score >= 80 and confiance in ("Élevée", "Très élevée") and qualite >= 75:
        return "🟠 IMPORTANTE"

    return "🟢 SURVEILLANCE"
# =========================================================
# NAVIGATION — MENU REGROUPÉ PAR SECTIONS
# Les clés internes (ex. "📊 Tableau de bord") ne changent pas :
# les pages existantes continuent de tester `menu == ...`.
# =========================================================
PAGE_ACCUEIL = "📊 Tableau de bord"

def _nombre_alertes_non_lues():
    try:
        return sum(1 for n in st.session_state.get("notifications", []) if not n.get("lu"))
    except Exception:
        return 0

def construire_navigation():
    alertes = _nombre_alertes_non_lues()
    sections = [
        ("MARCHÉS", [
            ("Tableau de bord", ":material/dashboard:", "📊 Tableau de bord"),
            ("Analyse IA", ":material/insights:", "🧠 Analyse IA Pro"),
            ("Scanner", ":material/radar:", "🔍 Scanner intelligent"),
            ("Comparaison", ":material/compare_arrows:", "⚖️ Comparaison"),
        ]),
        ("TRADING", [
            ("Portefeuille", ":material/account_balance_wallet:", "💼 Portefeuille"),
            ("Gestion du risque", ":material/shield:", "🛡️ Gestion du risque"),
            ("Backtest", ":material/query_stats:", "📊 Backtest"),
            ("Historique", ":material/history:", "📚 Historique"),
        ]),
        ("OUTILS", [
            (f"Radar & alertes ({alertes})" if alertes else "Radar & alertes",
             ":material/notifications:", "🔔 Alertes"),
            ("Assistant IA", ":material/smart_toy:", "🤖 Assistant IA"),
            ("Rapports", ":material/description:", "📄 Rapports"),
        ]),
        ("COMPTE", [
            ("Mon profil", ":material/person:", "👤 Mon profil"),
            ("Abonnement", ":material/workspace_premium:", "⚙️ Paiement"),
            ("Plateformes", ":material/link:", "🔗 Connexions aux plateformes"),
        ] + ([("Administration", ":material/admin_panel_settings:", "🛠️ Administration")]
             if st.session_state.get("is_admin") else [])),
    ]
    return sections

def aller_a(page):
    st.session_state.page_active = page


def section_detaillee(titre):
    """En mode Expert : section affichée normalement. En mode Débutant : repliée."""
    if st.session_state.get("niveau_affichage") == "Expert":
        return st.container()
    return st.expander(f"Détails pour experts : {titre}", expanded=False)

def _prix_lisible(valeur):
    try:
        valeur = float(valeur)
    except (TypeError, ValueError):
        return "—"
    decimales = 2 if abs(valeur) >= 100 else 4
    return f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")

def afficher_verdict(actif, score, signal, plan, prix):
    """Carte de synthèse en haut de l'analyse, compréhensible par un débutant."""
    try:
        score = float(score)
    except (TypeError, ValueError):
        score = 50.0
    signal_txt = re.sub(r"^[^\wÀ-ÿ]+", "", str(signal)).strip().capitalize()
    if score >= 60:
        couleur, lecture = "#34D399", "Les indicateurs penchent plutôt vers une hausse."
    elif score <= 40:
        couleur, lecture = "#F87171", "Les indicateurs penchent plutôt vers une baisse."
    else:
        couleur, lecture = "#FBBF24", "Les signaux sont partagés : la prudence est de mise."
    if not isinstance(plan, dict) or plan.get("statut") == "NO_TRADE":
        plan_txt = "Pas de position conseillée pour l'instant : les conditions ne sont pas assez claires."
    else:
        plan_txt = (
            f"Entrée vers <b>{_prix_lisible(plan.get('entree'))}</b>, "
            f"stop de protection à <b class=\"pt-down\">{_prix_lisible(plan.get('stop_loss'))}</b>, "
            f"premier objectif <b class=\"pt-up\">{_prix_lisible(plan.get('tp1'))}</b>."
        )
    st.markdown(
        f'<div class="pt-card" style="margin-bottom:16px">'
        f'<div class="pt-kpi-label">Verdict PrediTrade AI · {html.escape(str(actif))} · prix actuel '
        f'<span class="pt-mono">{_prix_lisible(prix)}</span></div>'
        f'<div class="pt-score" style="margin-top:10px">'
        f'<div class="pt-ring" style="background:conic-gradient({couleur} {score * 3.6:.0f}deg, #1F2A36 0)">'
        f'<div>{int(round(score))}</div></div>'
        f'<div><div class="pt-signal" style="color:{couleur}">{html.escape(signal_txt)}</div>'
        f'<p style="margin:6px 0 0;font-size:14px;line-height:1.55">{lecture}<br>{plan_txt}</p></div></div>'
        f'<div class="pt-kpi-sub" style="margin-top:10px">Aide à la décision, pas un conseil financier.</div></div>',
        unsafe_allow_html=True,
    )

# Titre affiché dans l'en-tête pour chaque page
TITRES_PAGES = {
    "📊 Tableau de bord": "Tableau de bord",
    "🧠 Analyse IA Pro": "Analyse IA",
    "🔍 Scanner intelligent": "Scanner",
    "⚖️ Comparaison": "Comparaison",
    "💼 Portefeuille": "Portefeuille",
    "🛡️ Gestion du risque": "Gestion du risque",
    "📊 Backtest": "Backtest",
    "📚 Historique": "Historique",
    "🔔 Alertes": "Radar & alertes",
    "🔔 Notifications": "Radar & alertes",
    "🤖 Assistant IA": "Assistant IA",
    "📄 Rapports": "Rapports",
    "👤 Mon profil": "Mon profil",
    "⚙️ Paiement": "Abonnement",
    "🔗 Connexions aux plateformes": "Plateformes",
    "🛠️ Administration": "Administration",
}

if "page_active" not in st.session_state:
    st.session_state.page_active = PAGE_ACCUEIL
if "mode_demo" not in st.session_state:
    st.session_state.mode_demo = True
if "niveau_affichage" not in st.session_state:
    st.session_state.niveau_affichage = "Débutant"

_sections_nav = construire_navigation()
_pages_autorisees = {cle for _, items in _sections_nav for _, _, cle in items}
if st.session_state.page_active not in _pages_autorisees:
    st.session_state.page_active = PAGE_ACCUEIL

with st.sidebar:
    for _titre_section, _items in _sections_nav:
        st.markdown(f'<div class="pt-nav-title">{_titre_section}</div>', unsafe_allow_html=True)
        for _libelle, _icone, _cle in _items:
            st.button(
                _libelle,
                icon=_icone,
                key=f"nav_{_cle}",
                type="primary" if st.session_state.page_active == _cle else "secondary",
                use_container_width=True,
                on_click=aller_a,
                args=(_cle,),
            )

    st.markdown(_carte_statut_html, unsafe_allow_html=True)
    if st.button("Se déconnecter", icon=":material/logout:", key="nav_deconnexion", use_container_width=True):
        se_deconnecter()
    st.markdown(
        '<div class="pt-side-legal">Outil d\'aide à l\'analyse. Ne constitue pas '
        f'un conseil financier.<br>Version {APP_VERSION}</div>',
        unsafe_allow_html=True,
    )

menu = st.session_state.page_active

# =========================================================
# EN-TÊTE — MODE DE COMPTE, NIVEAU D'AFFICHAGE, UTILISATEUR
# =========================================================
# Menu compact, visible uniquement sur téléphone (la barre latérale y est repliée)
_pages_mobile = [(cle, f"{titre.title()} · {libelle}")
                 for titre, items in _sections_nav for libelle, _, cle in items]
_libelles_mobile = dict(_pages_mobile)

def _changer_page_mobile():
    st.session_state.page_active = st.session_state.nav_mobile_select

st.session_state.nav_mobile_select = st.session_state.page_active
with st.container(key="pt_nav_mobile"):
    st.selectbox(
        "Menu",
        [cle for cle, _ in _pages_mobile],
        format_func=lambda cle: _libelles_mobile.get(cle, cle),
        key="nav_mobile_select",
        on_change=_changer_page_mobile,
        label_visibility="collapsed",
    )

with st.container(key="pt_entete"):
    _h_titre, _h_mode, _h_niveau, _h_user = st.columns([3.2, 1.5, 1.9, 2.2], vertical_alignment="center")

    with _h_titre:
        _section_active = next(
            (titre for titre, items in _sections_nav if any(c == menu for _, _, c in items)), ""
        )
        st.markdown(
            f'<div style="font-size:12px;font-weight:600;letter-spacing:0.08em;color:#8D9AA8">'
            f'{_section_active} · {TITRES_PAGES.get(menu, "").upper()}</div>'
            f'<div style="font-size:13px;color:#8D9AA8;margin-top:2px">'
            f'{datetime.now().strftime("%d/%m/%Y")}</div>',
            unsafe_allow_html=True,
        )

    with _h_mode:
        _choix_mode = st.segmented_control(
            "Mode de compte",
            ["Démo", "Réel"],
            default="Démo" if st.session_state.mode_demo else "Réel",
            key="entete_mode_compte",
            label_visibility="collapsed",
        )
        if _choix_mode:
            st.session_state.mode_demo = (_choix_mode == "Démo")

    with _h_niveau:
        _choix_niveau = st.segmented_control(
            "Niveau d'affichage",
            ["Débutant", "Expert"],
            default=st.session_state.niveau_affichage,
            key="entete_niveau",
            label_visibility="collapsed",
        )
        if _choix_niveau:
            st.session_state.niveau_affichage = _choix_niveau

    with _h_user:
        _email = st.session_state.get("user_email", "") or ""
        _pseudo = html.escape(_email.split("@")[0] or "Trader")
        _premium = st.session_state.get("is_premium", False) or trial_active()
        _badge = (
            '<span class="pt-badge">PREMIUM</span>' if _premium
            else '<span class="pt-badge pt-badge-free">GRATUIT</span>'
        )
        st.markdown(
            f'<div class="pt-user-chip"><span class="pt-avatar">{_pseudo[:1].upper()}</span>'
            f'{_pseudo} {_badge}</div>',
            unsafe_allow_html=True,
        )

st.markdown('<div class="pt-header-sep"></div>', unsafe_allow_html=True)

# Radar & alertes : une seule entrée de menu, deux vues
if menu in ("🔔 Alertes", "🔔 Notifications"):
    _vue_alertes = st.segmented_control(
        "Vue",
        ["Radar", "Notifications"],
        default="Radar",
        key="vue_radar_alertes",
        label_visibility="collapsed",
    )
    menu = "🔔 Notifications" if _vue_alertes == "Notifications" else "🔔 Alertes"


if menu == "📊 Tableau de bord":

    st.title("Tableau de bord")

    mode_demo = st.session_state.get("mode_demo", True)
    mode_expert = st.session_state.get("niveau_affichage") == "Expert"
    historique = st.session_state.get("history", [])
    notifications_tdb = st.session_state.get("notifications", [])

    if mode_demo:
        st.markdown(
            '<div class="pt-banner pt-banner-demo">Compte démo : les montants sont virtuels '
            f'(capital de départ {CAPITAL_DEMO_INITIAL:,.0f} USD).</div>'.replace(",", " "),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="pt-banner pt-banner-real">Mode réel : connectez une plateforme dans '
            '« Plateformes » pour afficher votre solde. Aucun montant fictif n\'est présenté '
            'comme un solde réel.</div>',
            unsafe_allow_html=True,
        )

    # ---------------------------------------------------------
    # INDICATEURS CLÉS
    # ---------------------------------------------------------
    def _fmt_usd(valeur, signe=False):
        texte = f"{valeur:+,.2f}" if signe else f"{valeur:,.2f}"
        return texte.replace(",", " ").replace(".", ",") + " $"

    def _kpi(libelle, valeur, sous_titre="", classe_valeur="", classe_sous=""):
        return (
            f'<div class="pt-card"><div class="pt-kpi-label">{libelle}</div>'
            f'<div class="pt-kpi-value {classe_valeur}">{valeur}</div>'
            f'<div class="pt-kpi-sub {classe_sous}">{sous_titre}</div></div>'
        )

    portefeuille_tdb = _normaliser_portefeuille(st.session_state.get("portfolio", {}))
    valeur_positions_tdb = 0.0
    for _nom, _pos in portefeuille_tdb.items():
        _prix = None
        _cat = _pos.get("cat") or next((c for c, a in ASSETS.items() if _nom in a), None)
        if _cat and _nom in ASSETS.get(_cat, {}):
            try:
                _df = charger_donnees(ASSETS[_cat][_nom], _cat)
                if _df is not None and not _df.empty:
                    _prix = float(_df["Close"].iloc[-1])
            except Exception:
                _prix = None
        valeur_positions_tdb += (_prix or _pos["pru"]) * _pos["qty"]

    total_tdb = float(st.session_state.get("cash", CAPITAL_DEMO_INITIAL)) + valeur_positions_tdb
    perf_tdb = total_tdb - CAPITAL_DEMO_INITIAL
    perf_pct_tdb = perf_tdb / CAPITAL_DEMO_INITIAL * 100
    non_lues_tdb = sum(1 for n in notifications_tdb if not n.get("lu"))
    urgentes_tdb = sum(
        1 for n in notifications_tdb
        if not n.get("lu") and "URGENTE" in str(n.get("niveau", ""))
    )

    solde_reel_tdb, erreur_reel_tdb = None, None
    if not mode_demo and _chiffreur_binance() is not None:
        try:
            solde_reel_tdb = portefeuille_binance_utilisateur(st.session_state.get("user_email", ""))
        except BinanceErreur as e:
            erreur_reel_tdb = "Binance : voir la page Plateformes"
            print(f"Erreur solde Binance (tableau de bord) : {e}")
        except Exception as e:
            erreur_reel_tdb = "Binance ne répond pas"
            print(f"Erreur solde Binance (tableau de bord) : {e}")

    with st.container(key="pt_kpis"):
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            if mode_demo:
                st.markdown(_kpi(
                    "Valeur du compte démo", _fmt_usd(total_tdb),
                    f"{perf_pct_tdb:+.2f} % depuis le départ".replace(".", ","),
                    classe_sous="pt-up" if perf_tdb >= 0 else "pt-down",
                ), unsafe_allow_html=True)
            elif solde_reel_tdb is not None:
                st.markdown(_kpi(
                    "Solde réel Binance", _fmt_usd(solde_reel_tdb["total_usd"]),
                    f"{len(solde_reel_tdb['lignes'])} actif(s) · compte Spot",
                ), unsafe_allow_html=True)
            else:
                st.markdown(_kpi("Solde réel", "—", erreur_reel_tdb or "Aucune plateforme connectée"),
                            unsafe_allow_html=True)
        with k2:
            if mode_demo:
                st.markdown(_kpi(
                    "Résultat global", _fmt_usd(perf_tdb, signe=True),
                    f"{len(portefeuille_tdb)} position(s) ouverte(s)",
                    classe_valeur="pt-up" if perf_tdb >= 0 else "pt-down",
                ), unsafe_allow_html=True)
            else:
                st.markdown(_kpi(
                    "Résultat", "—",
                    "Non calculé pour un compte réel" if solde_reel_tdb is not None else "Disponible après connexion",
                ), unsafe_allow_html=True)
        with k3:
            st.markdown(_kpi(
                "Analyses réalisées", str(len(historique)),
                "Illimitées avec Premium" if not st.session_state.get("is_premium") else "Compte Premium",
            ), unsafe_allow_html=True)
        with k4:
            st.markdown(_kpi(
                "Alertes non lues", str(non_lues_tdb),
                f"{urgentes_tdb} urgente(s) à consulter" if urgentes_tdb else "Rien d'urgent",
                classe_sous="pt-warn" if urgentes_tdb else "",
            ), unsafe_allow_html=True)

    st.write("")

    # ---------------------------------------------------------
    # MARCHÉ + PREDISCORE
    # ---------------------------------------------------------
    col_graph, col_score = st.columns([2, 1])

    with col_graph:
        with st.container(border=True):
            s1, s2, s3 = st.columns([1.2, 1.6, 1.8], vertical_alignment="bottom")
            with s1:
                cat_tdb = st.selectbox("Marché", list(ASSETS.keys()), key="tdb_categorie")
            with s2:
                actif_tdb = st.selectbox("Actif", list(ASSETS[cat_tdb].keys()), key="tdb_actif")
            with s3:
                unite_tdb = st.segmented_control(
                    "Unité de temps", ["15m", "1h", "4h", "1d"],
                    default="4h", key="tdb_unite",
                ) or "4h"

            df_tdb = None
            try:
                df_tdb = charger_donnees(ASSETS[cat_tdb][actif_tdb], cat_tdb, unite_tdb)
            except Exception as e:
                print(f"Erreur chargement tableau de bord : {e}")

            ind_tdb = None
            if df_tdb is not None and not df_tdb.empty and len(df_tdb) > 30:
                ind_tdb = indicateurs(df_tdb)
                prix_tdb = float(df_tdb["Close"].iloc[-1])
                ref_tdb = float(df_tdb["Close"].iloc[-25]) if len(df_tdb) > 25 else float(df_tdb["Close"].iloc[0])
                var_tdb = (prix_tdb / ref_tdb - 1) * 100 if ref_tdb else 0.0
                decimales = 2 if prix_tdb >= 100 else 4
                prix_txt = f"{prix_tdb:,.{decimales}f}".replace(",", " ").replace(".", ",")
                classe_var = "pt-up" if var_tdb >= 0 else "pt-down"
                var_txt = f"{var_tdb:+.2f}".replace(".", ",")
                st.markdown(
                    f'<div style="display:flex;align-items:baseline;gap:10px;margin-top:4px">'
                    f'<span class="pt-mono" style="font-size:24px;font-weight:600;color:#E6EDF3">{prix_txt}</span>'
                    f'<span class="{classe_var}" style="font-size:13px;font-weight:600">'
                    f'{var_txt} % sur 24 bougies</span></div>',
                    unsafe_allow_html=True,
                )

                vue = df_tdb.tail(120)
                x_vals = vue.index if not isinstance(vue.index, pd.RangeIndex) else list(range(len(vue)))
                fig_tdb = go.Figure()
                fig_tdb.add_trace(go.Scatter(
                    x=x_vals, y=vue["Close"], mode="lines", name="Prix",
                    line=dict(color="#2DD4BF", width=2),
                    fill="tozeroy", fillcolor="rgba(45,212,191,0.08)",
                ))
                if mode_expert:
                    fig_tdb.add_trace(go.Scatter(
                        x=x_vals, y=ind_tdb["ema20"].tail(120), mode="lines", name="EMA 20",
                        line=dict(color="#FBBF24", width=1.2),
                    ))
                    fig_tdb.add_trace(go.Scatter(
                        x=x_vals, y=ind_tdb["ema50"].tail(120), mode="lines", name="EMA 50",
                        line=dict(color="#A78BFA", width=1.2),
                    ))
                y_min, y_max = float(vue["Close"].min()), float(vue["Close"].max())
                marge = (y_max - y_min) * 0.08 or y_max * 0.01
                fig_tdb.update_layout(
                    height=300, margin=dict(l=0, r=0, t=10, b=0),
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#8D9AA8", size=11),
                    showlegend=mode_expert,
                    legend=dict(orientation="h", y=1.08, x=0),
                    xaxis=dict(showgrid=False, zeroline=False),
                    yaxis=dict(gridcolor="#1F2A36", zeroline=False, range=[y_min - marge, y_max + marge], side="right"),
                    hovermode="x unified",
                )
                st.plotly_chart(fig_tdb, use_container_width=True, config={"displayModeBar": False})

                if mode_expert:
                    rsi_v = float(ind_tdb["rsi"].iloc[-1])
                    macd_haussier = float(ind_tdb["macd"].iloc[-1]) > float(ind_tdb["signal"].iloc[-1])
                    vol_v = float(ind_tdb["volatility"].iloc[-1])
                    st.markdown(
                        f'<div style="display:flex;flex-wrap:wrap;gap:18px;font-size:12px;color:#8D9AA8">'
                        f'<span>RSI 14 <b class="pt-mono" style="color:#E6EDF3">{rsi_v:.1f}</b></span>'
                        f'<span>MACD <b class="{"pt-up" if macd_haussier else "pt-down"}">'
                        f'{"haussier" if macd_haussier else "baissier"}</b></span>'
                        f'<span>Volatilité <b class="pt-mono" style="color:#E6EDF3">{vol_v:.2f} %</b></span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.info("Données de marché indisponibles pour cet actif pour le moment.")

    with col_score:
        with st.container(border=True):
            st.markdown("#### PrediScore")
            if ind_tdb is not None:
                score_tdb, signal_tdb, conf_tdb = prediscore(ind_tdb)
                signal_txt = re.sub(r"^[^\wÀ-ÿ]+", "", str(signal_tdb)).strip().capitalize()
                if score_tdb >= 60:
                    couleur_tdb = "#34D399"
                elif score_tdb <= 40:
                    couleur_tdb = "#F87171"
                else:
                    couleur_tdb = "#FBBF24"
                st.markdown(
                    f'<div class="pt-score">'
                    f'<div class="pt-ring" style="background:conic-gradient({couleur_tdb} {score_tdb * 3.6:.0f}deg, #1F2A36 0)">'
                    f'<div>{int(score_tdb)}</div></div>'
                    f'<div><div class="pt-signal" style="color:{couleur_tdb}">{html.escape(signal_txt)}</div>'
                    f'<div class="pt-kpi-sub">Confiance {html.escape(str(conf_tdb)).lower()}</div></div></div>',
                    unsafe_allow_html=True,
                )

                facteurs = expliquer_score(ind_tdb)
                if mode_expert:
                    lignes_f = "".join(
                        f'<li><span>{html.escape(nom)} · {html.escape(detail)}</span>'
                        f'<span class="{"pt-down" if icone == "🔴" else "pt-warn" if icone == "⚠️" else "pt-up"}">'
                        f'{html.escape(verdict)}</span></li>'
                        for icone, nom, detail, verdict in facteurs
                    )
                    st.markdown(f'<ul class="pt-factors">{lignes_f}</ul>', unsafe_allow_html=True)
                else:
                    positifs = sum(1 for f in facteurs if f[0] in ("✅", "🟢"))
                    negatifs = sum(1 for f in facteurs if f[0] == "🔴")
                    if positifs > negatifs + 1:
                        resume = "La majorité des indicateurs sont favorables à une hausse."
                    elif negatifs > positifs + 1:
                        resume = "La majorité des indicateurs signalent une baisse."
                    else:
                        resume = "Les indicateurs sont partagés : mieux vaut attendre un signal plus net."
                    st.markdown(
                        f'<p style="font-size:13px;line-height:1.55;margin:12px 0 0">{resume} '
                        f'{positifs} indicateur(s) positif(s), {negatifs} négatif(s) sur {len(facteurs)}.</p>',
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown('<div class="pt-empty">Choisissez un actif disponible pour calculer le score.</div>',
                            unsafe_allow_html=True)

            st.button(
                "Voir l'analyse complète",
                type="primary",
                use_container_width=True,
                key="tdb_vers_analyse",
                on_click=aller_a,
                args=("🧠 Analyse IA Pro",),
            )

    st.write("")

    # ---------------------------------------------------------
    # DERNIÈRES ANALYSES + DERNIÈRES ALERTES
    # ---------------------------------------------------------
    col_analyses, col_alertes = st.columns([2, 1])

    with col_analyses:
        with st.container(border=True):
            st.markdown("#### Dernières analyses")
            if historique:
                lignes = []
                for analyse in reversed(historique[-6:]):
                    lignes.append({
                        "Actif": analyse.get("actif", analyse.get("symbole", analyse.get("asset", "—"))),
                        "Signal": re.sub(r"^[^\wÀ-ÿ]+", "", str(analyse.get("signal", "—"))).strip(),
                        "Score": analyse.get("confiance", analyse.get("score", "—")),
                        "Date": analyse.get("date", ""),
                    })
                st.dataframe(pd.DataFrame(lignes), use_container_width=True, hide_index=True)
            else:
                st.markdown(
                    '<div class="pt-empty">Aucune analyse pour le moment. '
                    'Lancez-en une depuis « Analyse IA ».</div>',
                    unsafe_allow_html=True,
                )
            st.button("Ouvrir le scanner", icon=":material/radar:", key="tdb_vers_scanner",
                      on_click=aller_a, args=("🔍 Scanner intelligent",))

    with col_alertes:
        with st.container(border=True):
            st.markdown("#### Dernières alertes")
            if notifications_tdb:
                blocs = []
                for n in reversed(notifications_tdb[-4:]):
                    niveau = str(n.get("niveau", ""))
                    couleur = "#FBBF24" if "URGENTE" in niveau else "#2DD4BF" if "IMPORTANTE" in niveau else "#5B6B7C"
                    titre = f'{n.get("actif", "")} : {re.sub(r"^[^\wÀ-ÿ]+", "", str(n.get("signal", ""))).strip()}'
                    meta = f'PrediScore {n.get("score", "—")} · {str(n.get("date", ""))[:16]}'
                    blocs.append(
                        f'<div class="pt-alert"><span class="pt-dot" style="background:{couleur}"></span>'
                        f'<div><div class="pt-alert-title">{html.escape(titre)}</div>'
                        f'<div class="pt-alert-meta">{html.escape(meta)}</div></div></div>'
                    )
                st.markdown("".join(blocs), unsafe_allow_html=True)
            else:
                st.markdown('<div class="pt-empty">Aucune alerte pour le moment.</div>',
                            unsafe_allow_html=True)
            st.button("Radar & alertes", icon=":material/notifications:", key="tdb_vers_alertes",
                      on_click=aller_a, args=("🔔 Alertes",))

    st.caption(AVERTISSEMENT_LEGAL)

if menu == "🧠 Analyse IA Pro":

    st.title("Analyse IA Pro")

    cat = st.selectbox(
        "Catégorie",
        list(ASSETS.keys()),
        key="ia_cat"
    )

    name = st.selectbox(
        "Actif",
        list(ASSETS[cat].keys()),
        key="ia_asset"
    )

    _limite_gratuite = None
    if not st.session_state.get("is_premium"):
        _limite_gratuite = reglage_int("gratuit_analyses_par_jour")
        try:
            _deja_faites = analyses_du_jour(st.session_state.get("user_email", ""))
        except Exception:
            _deja_faites = 0
        st.caption(f"Version gratuite : {min(_deja_faites, _limite_gratuite)}/{_limite_gratuite} analyses utilisées aujourd'hui.")

    if st.button(
        "Lancer l'analyse",
        type="primary",
        use_container_width=True,
        key="launch_analysis"
    ):

        if _limite_gratuite is not None and _deja_faites >= _limite_gratuite:
            st.warning(
                f"Tu as utilisé tes {_limite_gratuite} analyses gratuites du jour. "
                "Reviens demain ou passe Premium pour des analyses illimitées."
            )
            st.stop()

        with st.spinner("PrediTrade AI analyse..."):

            # ============================================================
            # ANALYSE PRINCIPALE
            # ============================================================

            df = charger_donnees(
                ASSETS[cat][name],
                cat
            )

            if df.empty:

                st.error(
                    f"Impossible de récupérer les données pour {name}"
                )
                st.stop()

            ind = indicateurs(df)
                       # ============================================================
            # 📐 RECONNAISSANCE DES PATTERNS GRAPHIQUES — ÉTAPE 5
            # ============================================================

            def detecter_patterns_graphiques(df_pattern):
                """
                Détecte plusieurs configurations graphiques à partir des
                dernières bougies disponibles.
                
                Module autonome :
                - ne remplace pas le PrediScore
                - ne remplace pas le Multi-Timeframe
                - sert de confluence technique
                """

                resultats = []

                if df_pattern is None or df_pattern.empty or len(df_pattern) < 60:
                    return {
                        "patterns": [],
                        "principal": None,
                        "confiance_globale": 0
                    }

                data = df_pattern.copy()

                # Compatibilité avec les noms de colonnes
                cols = {
                    str(c).lower(): c
                    for c in data.columns
                }

                if not all(
                    k in cols
                    for k in ["open", "high", "low", "close"]
                ):
                    return {
                        "patterns": [],
                        "principal": None,
                        "confiance_globale": 0
                    }

                close = pd.to_numeric(
                    data[cols["close"]],
                    errors="coerce"
                )

                high = pd.to_numeric(
                    data[cols["high"]],
                    errors="coerce"
                )

                low = pd.to_numeric(
                    data[cols["low"]],
                    errors="coerce"
                )

                work = pd.DataFrame({
                    "close": close,
                    "high": high,
                    "low": low
                }).dropna()

                if len(work) < 60:
                    return {
                        "patterns": [],
                        "principal": None,
                        "confiance_globale": 0
                    }

                # --------------------------------------------------------
                # STRUCTURE RÉCENTE
                # --------------------------------------------------------

                w = work.tail(
                    min(180, len(work))
                ).reset_index(drop=True)

                c = w["close"].to_numpy(dtype=float)
                h = w["high"].to_numpy(dtype=float)
                l = w["low"].to_numpy(dtype=float)

                prix = float(c[-1])

                # --------------------------------------------------------
                # FONCTION UTILITAIRE
                # --------------------------------------------------------

                def pct_distance(a, b):
                    base = max(abs(float(b)), 1e-12)
                    return (
                        abs(float(a) - float(b))
                        / base
                        * 100.0
                    )

                def ajouter(
                    nom,
                    direction,
                    confiance,
                    description,
                    confirmation,
                    invalidation
                ):

                    confiance = int(
                        max(
                            0,
                            min(
                                100,
                                round(confiance)
                            )
                        )
                    )

                    resultats.append({
                        "pattern": nom,
                        "direction": direction,
                        "confiance": confiance,
                        "description": description,
                        "confirmation": float(
                            confirmation
                        ),
                        "invalidation": float(
                            invalidation
                        )
                    })

                # ========================================================
                # PIVOTS
                # ========================================================

                look = 3

                pivots_high = []
                pivots_low = []

                for i in range(
                    look,
                    len(w) - look
                ):

                    if h[i] >= np.max(
                        h[i-look:i+look+1]
                    ):
                        pivots_high.append(
                            (i, h[i])
                        )

                    if l[i] <= np.min(
                        l[i-look:i+look+1]
                    ):
                        pivots_low.append(
                            (i, l[i])
                        )

                # ========================================================
                # 1️⃣ DOUBLE BOTTOM
                # ========================================================

                if (
                    len(pivots_low) >= 2
                    and len(pivots_high) >= 1
                ):

                    p1, v1 = pivots_low[-2]
                    p2, v2 = pivots_low[-1]

                    if p2 > p1 + 5:

                        tol = pct_distance(
                            v1,
                            v2
                        )

                        entre_deux = h[p1:p2+1]

                        neckline = (
                            float(
                                np.max(
                                    entre_deux
                                )
                            )
                            if len(entre_deux)
                            else max(v1, v2)
                        )

                        distance_recent = (
                            len(w) - 1
                        ) - p2

                        if (
                            tol <= 3.5
                            and distance_recent <= 45
                            and neckline > max(v1, v2)
                        ):

                            conf = 68

                            if prix >= neckline:
                                conf += 12

                            elif pct_distance(
                                prix,
                                neckline
                            ) <= 2.0:
                                conf += 7

                            ajouter(
                                "Double Bottom",
                                "Haussier",
                                conf,
                                "Deux creux proches avec une zone de résistance commune.",
                                neckline,
                                min(v1, v2)
                            )

                # ========================================================
                # 2️⃣ DOUBLE TOP
                # ========================================================

                if (
                    len(pivots_high) >= 2
                    and len(pivots_low) >= 1
                ):

                    p1, v1 = pivots_high[-2]
                    p2, v2 = pivots_high[-1]

                    if p2 > p1 + 5:

                        tol = pct_distance(
                            v1,
                            v2
                        )

                        entre_deux = l[p1:p2+1]

                        neckline = (
                            float(
                                np.min(
                                    entre_deux
                                )
                            )
                            if len(entre_deux)
                            else min(v1, v2)
                        )

                        distance_recent = (
                            len(w) - 1
                        ) - p2

                        if (
                            tol <= 3.5
                            and distance_recent <= 45
                            and neckline < min(v1, v2)
                        ):

                            conf = 68

                            if prix <= neckline:
                                conf += 12

                            elif pct_distance(
                                prix,
                                neckline
                            ) <= 2.0:
                                conf += 7

                            ajouter(
                                "Double Top",
                                "Baissier",
                                conf,
                                "Deux sommets proches avec une zone de support commune.",
                                neckline,
                                max(v1, v2)
                            )

                # ========================================================
                # 3️⃣ HEAD & SHOULDERS
                # ========================================================

                if (
                    len(pivots_high) >= 3
                    and len(pivots_low) >= 2
                ):

                    (a, va), (b, vb), (d, vd) = (
                        pivots_high[-3:]
                    )

                    lows_between = [
                        (i, v)
                        for i, v in pivots_low
                        if a < i < d
                    ]

                    if (
                        b > a
                        and d > b
                        and lows_between
                    ):

                        epaule_g = va
                        tete = vb
                        epaule_d = vd

                        sym = pct_distance(
                            epaule_g,
                            epaule_d
                        )

                        dominance = (
                            (
                                tete
                                - max(
                                    epaule_g,
                                    epaule_d
                                )
                            )
                            / max(
                                tete,
                                1e-12
                            )
                            * 100
                        )

                        neckline = float(
                            np.mean(
                                [
                                    x[1]
                                    for x in lows_between[-2:]
                                ]
                            )
                        )

                        if (
                            sym <= 12
                            and dominance >= 1.0
                        ):

                            conf = (
                                65
                                + min(
                                    15,
                                    dominance * 3
                                )
                            )

                            if prix < neckline:
                                conf += 10

                            ajouter(
                                "Head & Shoulders",
                                "Baissier",
                                conf,
                                "Épaule gauche, tête dominante et épaule droite détectées.",
                                neckline,
                                tete
                            )

                # ========================================================
                # 4️⃣ INVERSE HEAD & SHOULDERS
                # ========================================================

                if (
                    len(pivots_low) >= 3
                    and len(pivots_high) >= 2
                ):

                    (a, va), (b, vb), (d, vd) = (
                        pivots_low[-3:]
                    )

                    highs_between = [
                        (i, v)
                        for i, v in pivots_high
                        if a < i < d
                    ]

                    if (
                        b > a
                        and d > b
                        and highs_between
                    ):

                        epaule_g = va
                        tete = vb
                        epaule_d = vd

                        sym = pct_distance(
                            epaule_g,
                            epaule_d
                        )

                        dominance = (
                            (
                                min(
                                    epaule_g,
                                    epaule_d
                                )
                                - tete
                            )
                            / max(
                                abs(tete),
                                1e-12
                            )
                            * 100
                        )

                        neckline = float(
                            np.mean(
                                [
                                    x[1]
                                    for x in highs_between[-2:]
                                ]
                            )
                        )

                        if (
                            sym <= 12
                            and dominance >= 1.0
                        ):

                            conf = (
                                65
                                + min(
                                    15,
                                    dominance * 3
                                )
                            )

                            if prix > neckline:
                                conf += 10

                            ajouter(
                                "Inverse Head & Shoulders",
                                "Haussier",
                                conf,
                                "Deux épaules autour d'un creux central plus profond.",
                                neckline,
                                tete
                            )

                # ========================================================
                # 5️⃣ TRIANGLES
                # ========================================================

                n = min(
                    70,
                    len(w)
                )

                t = np.arange(
                    n,
                    dtype=float
                )

                hh = h[-n:]
                ll = l[-n:]

                if n >= 30:

                    resistance = float(
                        np.max(hh)
                    )

                    support = float(
                        np.min(ll)
                    )

                    try:

                        slope_high = float(
                            np.polyfit(
                                t,
                                hh,
                                1
                            )[0]
                        )

                        slope_low = float(
                            np.polyfit(
                                t,
                                ll,
                                1
                            )[0]
                        )

                    except Exception:

                        slope_high = 0.0
                        slope_low = 0.0

                    range_pct = (
                        (
                            resistance
                            - support
                        )
                        / max(
                            abs(prix),
                            1e-12
                        )
                        * 100
                    )

                    if range_pct >= 0.5:

                        if (
                            abs(slope_high)
                            <= abs(slope_low) * 0.35
                            + abs(prix) * 0.00001
                            and slope_low > 0
                        ):

                            conf = 70

                            if prix >= resistance * 0.99:
                                conf += 8

                            ajouter(
                                "Triangle Ascendant",
                                "Haussier",
                                conf,
                                "Résistance relativement horizontale et creux ascendants.",
                                resistance,
                                support
                            )

                        elif (
                            abs(slope_low)
                            <= abs(slope_high) * 0.35
                            + abs(prix) * 0.00001
                            and slope_high < 0
                        ):

                            conf = 70

                            if prix <= support * 1.01:
                                conf += 8

                            ajouter(
                                "Triangle Descendant",
                                "Baissier",
                                conf,
                                "Support relativement horizontal et sommets descendants.",
                                support,
                                resistance
                            )

                # ========================================================
                # 6️⃣ BREAKOUT RÉCENT
                # ========================================================

                if len(c) >= 25:

                    zone = 20

                    resistance = float(
                        np.max(
                            h[-zone-1:-1]
                        )
                    )

                    support = float(
                        np.min(
                            l[-zone-1:-1]
                        )
                    )

                    if prix > resistance:

                        ecart = (
                            (
                                prix
                                - resistance
                            )
                            / max(
                                resistance,
                                1e-12
                            )
                            * 100
                        )

                        if ecart <= 5:

                            ajouter(
                                "Breakout haussier",
                                "Haussier",
                                72 + min(
                                    18,
                                    ecart * 4
                                ),
                                "Le prix vient de dépasser la résistance récente.",
                                resistance,
                                resistance * 0.985
                            )

                    elif prix < support:

                        ecart = (
                            (
                                support
                                - prix
                            )
                            / max(
                                support,
                                1e-12
                            )
                            * 100
                        )

                        if ecart <= 5:

                            ajouter(
                                "Breakout baissier",
                                "Baissier",
                                72 + min(
                                    18,
                                    ecart * 4
                                ),
                                "Le prix vient de casser le support récent.",
                                support,
                                support * 1.015
                            )

                # ========================================================
                # 7️⃣ RANGE / CONSOLIDATION
                # ========================================================

                if len(c) >= 30:

                    recent = c[-30:]

                    range_recent = (
                        (
                            np.max(recent)
                            - np.min(recent)
                        )
                        / max(
                            abs(prix),
                            1e-12
                        )
                        * 100
                    )

                    if range_recent <= 4.0:

                        ajouter(
                            "Range / Consolidation",
                            "Neutre",
                            min(
                                88,
                                72
                                + (
                                    4.0
                                    - range_recent
                                ) * 4
                            ),
                            "Le prix évolue dans une zone relativement compacte.",
                            float(
                                np.max(recent)
                            ),
                            float(
                                np.min(recent)
                            )
                        )

                # ========================================================
                # CLASSEMENT
                # ========================================================

                resultats.sort(
                    key=lambda x: x["confiance"],
                    reverse=True
                )

                principal = (
                    resultats[0]
                    if resultats
                    else None
                )

                confiance_globale = (
                    principal["confiance"]
                    if principal
                    else 0
                )

                return {
                    "patterns": resultats[:5],
                    "principal": principal,
                    "confiance_globale": confiance_globale
                }

            # ============================================================
            # EXÉCUTION
            # ============================================================

            _zone_verdict = st.container()

            patterns_info = detecter_patterns_graphiques(df)

            with section_detaillee("patterns graphiques"):
                st.markdown(
                    "### Reconnaissance des patterns graphiques"
                )

                pattern_principal = patterns_info.get(
                    "principal"
                )

                if pattern_principal:

                    pc1, pc2, pc3 = st.columns(3)

                    pc1.metric(
                        "Pattern principal",
                        pattern_principal["pattern"]
                    )

                    pc2.metric(
                        "Confiance",
                        f'{pattern_principal["confiance"]}/100'
                    )

                    pc3.metric(
                        "Direction",
                        pattern_principal["direction"]
                    )

                    st.info(
                        f'💡 **Lecture :** '
                        f'{pattern_principal["description"]}\n\n'
                        f'**Confirmation :** '
                        f'{pattern_principal["confirmation"]:,.4f}'
                        f'  •  '
                        f'**Invalidation :** '
                        f'{pattern_principal["invalidation"]:,.4f}'
                    )

                    if len(
                        patterns_info["patterns"]
                    ) > 1:

                        lignes_patterns = []

                        for p in patterns_info["patterns"]:

                            lignes_patterns.append({
                                "Pattern": p["pattern"],
                                "Direction": p["direction"],
                                "Confiance": f'{p["confiance"]}/100',
                                "Confirmation": round(
                                    p["confirmation"],
                                    4
                                ),
                                "Invalidation": round(
                                    p["invalidation"],
                                    4
                                )
                            })

                        st.dataframe(
                            pd.DataFrame(
                                lignes_patterns
                            ),
                            use_container_width=True,
                            hide_index=True
                        )

                else:

                    st.warning(
                        "Aucun pattern graphique "
                        "suffisamment fiable n'a été identifié "
                        "sur la structure récente."
                    )

                st.caption(
                    "ℹ️ La reconnaissance des patterns est une "
                    "confluence technique : elle ne constitue pas "
                    "à elle seule un signal de trading et ne remplace "
                    "pas le PrediScore ni le MTF."
                   )

                # ============================================================
                # 🧠 ANALYSE MULTI-TIMEFRAME
                # ============================================================

                multi_tf = analyser_multi_timeframe(
                    ASSETS[cat][name],
                    cat
                )

                resultats_tf = multi_tf.get(
                    "resultats",
                    []
                )

                concordance_tf = multi_tf.get(
                    "concordance",
                    "⚪ DONNÉES INSUFFISANTES"
                )

                biais_tf = multi_tf.get(
                    "biais",
                    "Neutre"
                )

                force_tf = multi_tf.get(
                    "force",
                    0
                )

                score_global_tf = multi_tf.get(
                    "score_global",
                    0
                )

                confiance_tf = multi_tf.get(
                    "confiance",
                    "Faible"
                )

                etat_global_tf = multi_tf.get(
                    "etat_global",
                    "PRUDENCE"
                )

                timeframes_analyses = multi_tf.get(
                    "timeframes_analyses",
                    0
                )

                timeframes_total = multi_tf.get(
                    "timeframes_total",
                    4
                )

                # ============================================================
                # 🎯 SCORE PRINCIPAL
                # ============================================================

                            # ============================================================
                # 🎯 SCORE PRINCIPAL + CONFLUENCE PATTERN / MTF
                # ============================================================

                # Score technique de base
                score_base, signal_base, conf_base = prediscore(ind)

                # ------------------------------------------------------------
                # 📐 CONTRIBUTION DU PATTERN
                # ------------------------------------------------------------

                pattern_principal = (
                    patterns_info.get("principal")
                    if "patterns_info" in locals()
                    else None
                )

                pattern_score = 50.0
                pattern_direction = "Neutre"
                pattern_confiance = 0

                if pattern_principal:

                    pattern_score = float(
                        pattern_principal.get(
                            "confiance",
                            50
                        )
                    )

                    pattern_direction = pattern_principal.get(
                        "direction",
                        "Neutre"
                    )

                    pattern_confiance = pattern_score

                # ------------------------------------------------------------
                # 🧠 CONTRIBUTION DU MULTI-TIMEFRAME
                # ------------------------------------------------------------

                mtf_score = float(
                    score_global_tf
                    if timeframes_analyses >= 2
                    else 50.0
                )

                # ------------------------------------------------------------
                # ⚖️ SCORE DE CONFLUENCE
                #
                # 60 % indicateurs / PrediScore
                # 20 % pattern graphique
                # 20 % MTF
                # ------------------------------------------------------------

                score_confluence = (
                    (float(score_base) * 0.60)
                    + (pattern_score * 0.20)
                    + (mtf_score * 0.20)
                )

                # ------------------------------------------------------------
                # 🔄 COHÉRENCE DES DIRECTIONS
                # ------------------------------------------------------------

                direction_base = "Neutre"

                if score_base >= 70:
                    direction_base = "Haussier"

                elif score_base < 40:
                    direction_base = "Baissier"

                if (
                    pattern_direction == direction_base
                    and pattern_direction != "Neutre"
                ):

                    score_confluence += 4

                elif (
                    pattern_direction != "Neutre"
                    and direction_base != "Neutre"
                    and pattern_direction != direction_base
                ):

                    score_confluence -= 4

                # ------------------------------------------------------------
                # 🧠 COHÉRENCE MTF
                # ------------------------------------------------------------

                if (
                    biais_tf in ["Haussier", "Baissier"]
                    and direction_base != "Neutre"
                ):

                    if biais_tf == direction_base:
                        score_confluence += 4

                    else:
                        score_confluence -= 4

                # Limitation du score
                score = float(
                    max(
                        0,
                        min(
                            100,
                            score_confluence
                        )
                    )
                )

                # ------------------------------------------------------------
                # 🎯 NOUVELLE DÉCISION FINALE
                # ------------------------------------------------------------
                if score >= 88:
                   signal_final = "🟢 ACHAT FORT"
                elif score >= 76:
                   signal_final = "🟢 ACHAT"
                elif score >= 60:
                   signal_final = "🟡 ATTENDRE"
                elif score >= 45:
                   signal_final = "🟠 PRUDENCE"
                else:
                   signal_final = "🔴 VENTE"
                # ------------------------------------------------------------
                # 🧭 AJUSTEMENT PAR LA CONFLUENCE
                # ------------------------------------------------------------

                if (
                    pattern_direction == "Baissier"
                    and biais_tf == "Baissier"
                    and signal_final in [
                        "ACHAT",
                        "ACHAT FORT"
                    ]
                ):

                    signal = "PRUDENCE"

                elif (
                    pattern_direction == "Haussier"
                    and biais_tf == "Haussier"
                    and score >= 70
                ):

                    if score >= 80:
                        signal = "ACHAT FORT"
                    else:
                        signal = "ACHAT"

            # ------------------------------------------------------------
            # 📊 RÉSUMÉ DE LA CONFLUENCE
            # ------------------------------------------------------------

            with section_detaillee("confluence technique"):
                st.markdown(
                    "### Confluence technique finale"
                )

                cc1, cc2, cc3, cc4 = st.columns(4)

                cc1.metric(
                    "PrediScore",
                    f"{score_base:.1f}/100"
                )

                cc2.metric(
                    "Pattern",
                    f"{pattern_confiance:.0f}/100"
                )

                cc3.metric(
                    "MTF",
                    f"{mtf_score:.1f}/100"
                )

                cc4.metric(
                    "Score final",
                    f"{score:.1f}/100"
                )

                if (
                    pattern_principal
                    and biais_tf in [
                        "Haussier",
                        "Baissier"
                    ]
                ):

                    direction_pattern = pattern_direction

                    if (
                        direction_pattern == biais_tf
                        and direction_pattern != "Neutre"
                    ):

                        st.success(
                            f"**Confluence confirmée :** "
                            f"le pattern **{pattern_principal['pattern']}** "
                            f"et le MTF présentent un biais "
                            f"**{biais_tf.lower()}**."
                        )

                    elif (
                        direction_pattern != "Neutre"
                        and direction_pattern != biais_tf
                    ):

                        st.warning(
                            f"**Confluence contradictoire :** "
                            f"le pattern **{pattern_principal['pattern']}** "
                            f"est **{direction_pattern.lower()}**, "
                            f"tandis que le MTF est **{biais_tf.lower()}**."
                        )

                st.info(
                    f"**Décision finale PrediTrade AI : "
                    f"{signal_final} — {score:.1f}/100**"
        )
                            # ============================================================
                # 🧠 STRATÉGIE
                # ============================================================

                strategie = selectionner_technique(
                    ind,
                    score,
                    signal_final
                )

                plan = generer_plan_trade(
                    ind,
                    strategie
                )

                approche = selectionner_approche(
                    ind,
                    score,
                    strategie,
                    plan
                )

                setup = evaluer_qualite_setup(
                    ind,
                    score,
                    strategie,
                    plan
                )
                # ============================================================
                # 📊 VALEURS TECHNIQUES
                # ============================================================

                prix = float(
                    ind["close"].iloc[-1]
                )

                rsi = float(
                    ind["rsi"].iloc[-1]
                )

                momentum = float(
                    ind["momentum"].iloc[-1]
                )

                macd = float(
                    ind["macd"].iloc[-1]
                )

                macd_signal = float(
                    ind["signal"].iloc[-1]
                )

                ema20 = float(
                    ind["ema20"].iloc[-1]
                )

                ema50 = float(
                    ind["ema50"].iloc[-1]
                )

                ema200 = float(
                    ind["ema200"].iloc[-1]
                )

                # ============================================================
                # 🛡️ GESTION DU RISQUE
                # ============================================================

                risque_info = calculer_risque_trade(
                    plan,
                    capital=float(
                        st.session_state.cash
                    ),
                    risque_pct=1.0
                )

            # ============================================================
            # ✅ ANALYSE TERMINÉE
            # ============================================================

            st.success(
                f"Analyse terminée — {name}"
            )

            # ============================================================
            # 🧠 ANALYSE MULTI-TIMEFRAME
            # ============================================================

            with section_detaillee("analyse multi-timeframe"):
                st.markdown(
                    "### Analyse Multi-Timeframe"
                )

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric(
                        "Score global MTF",
                        f"{score_global_tf:.1f}/100"
                    )

                with col2:
                    st.metric(
                        "Concordance",
                        concordance_tf
                    )

                with col3:
                    st.metric(
                        "Biais dominant",
                        biais_tf,
                        f"{force_tf}%"
                    )

                # Informations complémentaires MTF

                c1, c2, c3 = st.columns(3)

                with c1:
                    st.metric(
                        "Confiance MTF",
                        confiance_tf
                    )

                with c2:
                    st.metric(
                        "État global",
                        etat_global_tf
                    )

                with c3:
                    st.metric(
                        "Timeframes",
                        f"{timeframes_analyses}/{timeframes_total}"
                    )

                # ============================================================
                # 📊 LECTURE DES TIMEFRAMES
                # ============================================================

                if resultats_tf:

                    st.markdown(
                        "#### Lecture des différentes périodes"
                    )

                    lignes_tf = []

                    ordre_tf = [
                        "15M",
                        "1H",
                        "4H",
                        "1D"
                    ]

                    for nom_tf in ordre_tf:

                        resultat = next(
                            (
                                r
                                for r in resultats_tf
                                if r.get("timeframe") == nom_tf
                            ),
                            None
                        )

                        if resultat is None:
                            continue

                        lignes_tf.append(
                            {
                                "Timeframe": resultat.get(
                                    "timeframe",
                                    nom_tf
                                ),
                                "Intervalle": resultat.get(
                                    "interval",
                                    ""
                                ),
                                "PrediScore": resultat.get(
                                    "score",
                                    0
                                ),
                                "Signal": resultat.get(
                                    "signal",
                                    "N/A"
                                ),
                                "Biais": resultat.get(
                                    "biais",
                                    "N/A"
                                )
                            }
                        )

                    if lignes_tf:

                        st.dataframe(
                            pd.DataFrame(lignes_tf),
                            use_container_width=True,
                            hide_index=True
                        )

                else:

                    st.warning(
                        "Aucune timeframe exploitable n'a pu être analysée."
                    )

                # ============================================================
                # 📡 INTERPRÉTATION DE LA CONCORDANCE
                # ============================================================

                if biais_tf == "Haussier":

                    st.success(
                        f"Concordance multi-timeframe "
                        f"{concordance_tf} : le biais dominant est "
                        f"haussier sur {force_tf}% des périodes analysées."
                    )

                elif biais_tf == "Baissier":

                    st.error(
                        f"Concordance multi-timeframe "
                        f"{concordance_tf} : le biais dominant est "
                        f"baissier sur {force_tf}% des périodes analysées."
                    )

                else:

                    st.warning(
                        "Les différentes périodes présentent "
                        "des signaux mixtes. La confirmation "
                        "multi-timeframe est limitée."
                    )

            # ============================================================
            # 🎯 PLAN DE TRADE
            # ============================================================

            st.subheader(
                "Plan de trade PrediTrade AI"
            )

            if plan["statut"] == "NO_TRADE":

                st.info(
                    "Aucun trade recommandé : les conditions "
                    "actuelles ne sont pas suffisamment claires."
                )

            else:

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Point d'entrée",
                    f"{plan['entree']:,.4f}"
                )

                c2.metric(
                    "Stop Loss",
                    f"{plan['stop_loss']:,.4f}"
                )

                c3.metric(
                    "TP1",
                    f"{plan['tp1']:,.4f}"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "TP2",
                    f"{plan['tp2']:,.4f}"
                )

                c2.metric(
                    "TP3",
                    f"{plan['tp3']:,.4f}"
                )

                c3.metric(
                    "R/R TP2",
                    f"1:{plan['rr2']:.1f}"
                )

                st.caption(
                    f"Plan basé sur la technique "
                    f"**{strategie['nom']}** avec un biais "
                    f"**{strategie['biais']}**."
                )

            # ============================================================
            # 🛡️ GESTION DU RISQUE
            # ============================================================

            st.subheader(
                "Gestion du risque"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Risque $",
                f"{_usd(risque_info['risque_montant'], 2)}"
            )

            c2.metric(
                "Distance SL",
                f"{risque_info['distance_sl']:.4f}"
            )

            c3.metric(
                "Taille position",
                f"{risque_info['taille_position']:.4f}"
            )

            # ============================================================
            # 🧠 STRATÉGIE
            # ============================================================

            with section_detaillee("stratégie, approche, qualité et scénarios"):
                st.subheader(
                    "Stratégie sélectionnée par PrediTrade AI"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Régime",
                    strategie["regime"]
                )

                c2.metric(
                    "Technique",
                    strategie["nom"]
                )

                c3.metric(
                    "Qualité",
                    f'{strategie["qualite"]}/100'
                )

                st.info(
                    f'💡 **Pourquoi cette technique ?** '
                    f'{strategie["raison"]}\n\n'
                    f'**Biais du marché :** '
                    f'{strategie["biais"]}'
                )

                # ============================================================
                # ⚙️ APPROCHE
                # ============================================================

                st.subheader(
                    "Approche recommandée par PrediTrade AI"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Approche",
                    approche["approche"]
                )

                c2.metric(
                    "Levier",
                    approche["levier"]
                )

                c3.metric(
                    "Niveau",
                    approche["niveau"]
                )

                st.info(
                    f'🧠 **Pourquoi cette approche ?** '
                    f'{approche["raison"]}'
                )

                # ============================================================
                # ⭐ QUALITÉ DU SETUP
                # ============================================================

                st.subheader(
                    "Qualité du setup"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Qualité",
                    f'{setup["qualite"]}/100'
                )

                c2.metric(
                    "Confluence",
                    f'{setup["confluence"]}/100'
                )

                c3.metric(
                    "Risque",
                    setup["risque"]
                )

                st.info(
                    f'🧠 **Évaluation :** {setup["niveau"]}\n\n'
                    f'{setup["raison"]}'
                )

                            # ============================================================
                # 🎯 PREDITRADE SCORE
                # ============================================================

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "PrediScore",
                    f"{score:.1f}/100"
                )

                c2.metric(
                    "Signal",
                    signal_final
                )

                c3.metric(
                    "Confiance",
                    f"{score:.1f}/100"
                )

                # ============================================================
                # 📊 INDICATEURS PRINCIPAUX
                # ============================================================

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Prix",
                    f"{prix:,.4f}"
                )

                c2.metric(
                    "RSI",
                    f"{rsi:.1f}"
                )

                c3.metric(
                    "Momentum",
                    f"{momentum:.2f}%"
                )

                st.divider()

                            # ============================================================
                # 🔮 SCÉNARIOS
                # ============================================================

                st.subheader(
                    "Scénarios du marché"
                )

                # Construction des scénarios à partir du score final
                probabilite_principal = int(round(score))

                probabilite_adverse = int(
                    round(
                        max(
                            0,
                            min(
                                100,
                                100 - score
                            )
                        )
                    )
                )

                probabilite_neutre = int(
                    round(
                        max(
                            0,
                            min(
                                100,
                                100 - abs(score - 50) * 2
                            )
                        )
                    )
                )

                # Normalisation pour éviter une somme > 100
                total_scenarios = (
                    probabilite_principal
                    + probabilite_adverse
                    + probabilite_neutre
                )

                if total_scenarios > 100:
                    facteur = 100 / total_scenarios

                    probabilite_principal = int(
                        round(probabilite_principal * facteur)
                    )

                    probabilite_adverse = int(
                        round(probabilite_adverse * facteur)
                    )

                    probabilite_neutre = (
                        100
                        - probabilite_principal
                        - probabilite_adverse
                    )

                direction_principale = (
                    pattern_direction
                    if pattern_direction != "Neutre"
                    else biais_tf
                )

                if direction_principale == "Haussier":
                    condition_principale = (
                        "Le biais technique et/ou le pattern "
                        "favorise une poursuite haussière."
                    )

                    direction_adverse = "Baissier"

                elif direction_principale == "Baissier":
                    condition_principale = (
                        "Le biais technique et/ou le pattern "
                        "favorise une poursuite baissière."
                    )

                    direction_adverse = "Haussier"

                else:
                    direction_principale = "Neutre"
                    condition_principale = (
                        "Les signaux restent insuffisamment alignés."
                    )

                    direction_adverse = "Neutre"

                scenarios = {
                    "principal": {
                        "probabilite": probabilite_principal,
                        "direction": direction_principale,
                        "condition": condition_principale
                    },
                    "adverse": {
                        "probabilite": probabilite_adverse,
                        "direction": direction_adverse,
                        "condition": (
                            "Le scénario principal est invalidé "
                            "ou le biais s'inverse."
                        )
                    },
                    "neutre": {
                        "probabilite": probabilite_neutre,
                        "direction": "Neutre",
                        "condition": (
                            "Le marché reste en consolidation "
                            "ou les signaux deviennent contradictoires."
                        )
                    }
                }

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Scénario principal",
                    f'{scenarios["principal"]["probabilite"]}%'
                )

                c2.metric(
                    "Scénario adverse",
                    f'{scenarios["adverse"]["probabilite"]}%'
                )

                c3.metric(
                    "Scénario neutre",
                    f'{scenarios["neutre"]["probabilite"]}%'
                )

                st.write(
                    f'**{scenarios["principal"]["direction"]}** — '
                    f'{scenarios["principal"]["condition"]}'
                )

                st.write(
                    f'**{scenarios["adverse"]["direction"]}** — '
                    f'{scenarios["adverse"]["condition"]}'
                )

                st.write(
                    f'**{scenarios["neutre"]["direction"]}** — '
                    f'{scenarios["neutre"]["condition"]}'
                )

                st.divider()
            # ============================================================
            # 📊 GRAPHIQUE DU MARCHÉ
            # ============================================================

            st.subheader(
                "Graphique du marché"
            )

            chart = df.tail(150).copy()

            fig = go.Figure()

            fig.add_trace(
                go.Candlestick(
                    x=chart.index,
                    open=chart["Open"],
                    high=chart["High"],
                    low=chart["Low"],
                    close=chart["Close"],
                    name="Prix"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=chart.index,
                    y=ind["ema20"].tail(150),
                    name="EMA20",
                    mode="lines"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=chart.index,
                    y=ind["ema50"].tail(150),
                    name="EMA50",
                    mode="lines"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=chart.index,
                    y=ind["ema200"].tail(150),
                    name="EMA200",
                    mode="lines"
                )
            )

            if plan["statut"] == "TRADE":

                fig.add_hline(
                    y=plan["entree"],
                    line_dash="dash",
                    annotation_text="📍 Entrée",
                    annotation_position="top left"
                )

                fig.add_hline(
                    y=plan["stop_loss"],
                    line_dash="dash",
                    annotation_text="🛑 Stop Loss",
                    annotation_position="bottom left"
                )

                fig.add_hline(
                    y=plan["tp1"],
                    line_dash="dot",
                    annotation_text="🎯 TP1",
                    annotation_position="top left"
                )

                fig.add_hline(
                    y=plan["tp2"],
                    line_dash="dot",
                    annotation_text="🎯 TP2",
                    annotation_position="top left"
                )

                fig.add_hline(
                    y=plan["tp3"],
                    line_dash="dot",
                    annotation_text="🎯 TP3",
                    annotation_position="top left"
                )

            fig.update_layout(
                height=500,
                template="plotly_dark",
                xaxis_rangeslider_visible=False,
                margin=dict(
                    l=5,
                    r=5,
                    t=30,
                    b=5
                ),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="left",
                    x=0
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config={
                    "displaylogo": False,
                    "responsive": True
                }
            )

            st.divider()

            # ============================================================
            # 🔎 EXPLICATION DU SCORE
            # ============================================================

            st.subheader(
                "Pourquoi ce score?"
            )

            for icone, indicateur, detail, interp in expliquer_score(ind):

                c1, c2, c3 = st.columns(
                    [1, 2, 3]
                )

                c1.write(icone)

                c2.write(
                    f"**{indicateur}**"
                )

                c3.write(
                    f"{detail} — **{interp}**"
                )

                st.divider()

            # ============================================================
            # 🤖 CONCLUSION
            # ============================================================

            st.subheader(
                "Conclusion PrediTrade AI"
            )

            if score >= 80:

                if rsi > 70:

                    st.warning(
                        f"Signal fortement haussier "
                        f"({score}/100), mais le RSI à "
                        f"{rsi:.1f} indique une zone de surachat."
                    )

                else:

                    st.success(
                        f"Configuration haussière forte : "
                        f"{score}/100."
                    )

            elif score >= 70:

                st.success(
                    f"Configuration haussière : "
                    f"{score}/100."
                )

            elif score >= 55:

                st.info(
                    f"Configuration neutre : "
                    f"{score}/100."
                )

            elif score >= 40:

                st.warning(
                    f"Configuration prudente : "
                    f"{score}/100."
                )

            else:

                st.error(
                    f"Configuration baissière : "
                    f"{score}/100."
                )

            # ============================================================
            # 📋 RÉSUMÉ TECHNIQUE
            # ============================================================

            with section_detaillee("résumé technique"):
                st.subheader(
                    "Résumé technique"
                )

                resume = pd.DataFrame(
                    [
                        {
                            "Indicateur": "EMA20",
                            "Valeur": f"{ema20:,.4f}",
                            "Lecture": (
                                "Haussière"
                                if ema20 > ema50
                                else "Baissière"
                            )
                        },
                        {
                            "Indicateur": "EMA50",
                            "Valeur": f"{ema50:,.4f}",
                            "Lecture": (
                                "Haussière"
                                if ema50 > ema200
                                else "Baissière"
                            )
                        },
                        {
                            "Indicateur": "EMA200",
                            "Valeur": f"{ema200:,.4f}",
                            "Lecture": (
                                "Prix au-dessus"
                                if prix > ema200
                                else "Prix sous"
                            )
                        },
                        {
                            "Indicateur": "RSI",
                            "Valeur": f"{rsi:.1f}",
                            "Lecture": (
                                "Suracheté"
                                if rsi > 70
                                else "Survendu"
                                if rsi < 30
                                else "Zone normale"
                            )
                        },
                        {
                            "Indicateur": "MACD",
                            "Valeur": f"{macd:.4f}",
                            "Lecture": (
                                "Haussier"
                                if macd > macd_signal
                                else "Baissier"
                            )
                        },
                        {
                            "Indicateur": "Momentum",
                            "Valeur": f"{momentum:.2f}%",
                            "Lecture": (
                                "Positif"
                                if momentum > 0
                                else "Négatif"
                            )
                        }
                    ]
                )

                st.dataframe(
                    resume,
                    use_container_width=True,
                    hide_index=True
                )
            with _zone_verdict:
                afficher_verdict(name, score, signal_final, plan, prix)


                        # ============================================================
            # 📝 HISTORIQUE
            # ============================================================

            _entree_historique = {
                "date": datetime.now().strftime(
                    "%Y-%m-%d %H:%M"
                ),
                "actif": name,
                "score": score,
                "signal": signal_final,
                "confiance": score,
                "prix": prix
            }
            st.session_state.history.append(_entree_historique)
            enregistrer_analyse(
                st.session_state.get("user_email", ""),
                _entree_historique
            )
elif menu == "🔍 Scanner intelligent":

    import re

    st.title("Scanner intelligent")
    if not (st.session_state.get("is_premium") or reglage_bool("gratuit_scanner")):
        st.warning("Le scanner intelligent est réservé aux membres Premium.")
        st.info("Passe Premium depuis la page « Abonnement » pour y accéder.")
        st.stop()
    st.caption(
        "Décrivez votre recherche en langage naturel. "
        "PrediTrade AI analyse les marchés et classe les opportunités."
    )

    # =========================================================
    # CONFIGURATION INTERNE DU SCANNER
    # =========================================================

    ordre_confiance = [
        "Faible",
        "Moyenne",
        "Élevée",
        "Très élevée"
    ]

    ordre_signal = {
        "🔴 VENTE": 1,
        "🟠 PRUDENCE": 2,
        "🟡 ATTENDRE": 3,
        "🟢 ACHAT": 4,
        "🟢 ACHAT FORT": 5
    }

    # =========================================================
    # SAISIE EN LANGAGE NATUREL
    # =========================================================

    recherche = st.text_input(
        "Que recherchez-vous ?",
        placeholder=(
            "Exemple : actions avec un score supérieur à 80 "
            "et une confiance très élevée"
        ),
        key="scanner_nl_final"
    )

    st.markdown("### Recherches rapides")

    ex1, ex2, ex3, ex4 = st.columns(4)

    with ex1:
        if st.button(
            "Meilleures opportunités",
            use_container_width=True
        ):
            recherche = "meilleures opportunités"

    with ex2:
        if st.button(
            "Achats forts",
            use_container_width=True
        ):
            recherche = "achats forts score supérieur à 80"

    with ex3:
        if st.button(
            "Haute confiance",
            use_container_width=True
        ):
            recherche = "confiance très élevée"

    with ex4:
        if st.button(
            "Qualité élevée",
            use_container_width=True
        ):
            recherche = "qualité supérieure à 75"

    # =========================================================
    # FILTRES MANUELS COMPLÉMENTAIRES
    # =========================================================

    with st.expander("Filtres avancés", expanded=False):

        f1, f2 = st.columns(2)

        with f1:

            categorie_filtre = st.selectbox(
                "Catégorie",
                [
                    "Toutes",
                    "Crypto",
                    "Forex",
                    "Matières Premières",
                    "Actions",
                    "Indices",
                    "ETF"
                ]
            )

            score_filtre = st.slider(
                "PrediScore minimum",
                0,
                100,
                0
            )

            qualite_filtre = st.slider(
                "Qualité minimum",
                0,
                100,
                0
            )

        with f2:

            confiance_filtre = st.selectbox(
                "Confiance minimum",
                [
                    "Toutes",
                    "Faible",
                    "Moyenne",
                    "Élevée",
                    "Très élevée"
                ]
            )

            signal_filtre = st.selectbox(
                "Signal",
                [
                    "Tous",
                    "🟢 ACHAT FORT",
                    "🟢 ACHAT",
                    "🟠 PRUDENCE",
                    "🔴 VENTE"
                ]
            )

            nombre_resultats = st.slider(
                "Nombre maximum de résultats",
                5,
                50,
                15
            )

    # =========================================================
    # LANCEMENT DU SCANNER
    # =========================================================

    if st.button(
        "Scanner les marchés",
        type="primary",
        use_container_width=True
    ):

        texte = recherche.lower().strip()

        # =====================================================
        # INTERPRÉTATION DU LANGAGE NATUREL
        # =====================================================

        seuil_score_nl = 0
        seuil_qualite_nl = 0

        confiance_nl = None
        signal_nl = None
        categorie_nl = None

        # -----------------------------------------------------
        # SCORE
        # -----------------------------------------------------

        match_score = re.search(
            r"(?:score|prediscore)"
            r".{0,25}"
            r"(?:supérieur|superieur|plus grand|au dessus|au-dessus|>)"
            r"\s*(?:à|a)?\s*(\d+)",
            texte
        )

        if match_score:
            seuil_score_nl = int(match_score.group(1))

        # Ex: "score 80+"
        if seuil_score_nl == 0:

            match_score_plus = re.search(
                r"(?:score|prediscore)?\s*(\d+)\s*\+",
                texte
            )

            if match_score_plus:
                seuil_score_nl = int(
                    match_score_plus.group(1)
                )

        # -----------------------------------------------------
        # QUALITÉ
        # -----------------------------------------------------

        match_qualite = re.search(
            r"(?:qualité|qualite|setup)"
            r".{0,25}"
            r"(?:supérieur|superieur|plus grand|au dessus|au-dessus|>)"
            r"\s*(?:à|a)?\s*(\d+)",
            texte
        )

        if match_qualite:
            seuil_qualite_nl = int(
                match_qualite.group(1)
            )

        # -----------------------------------------------------
        # CONFIANCE
        # -----------------------------------------------------

        if (
            "très élevée" in texte
            or "tres elevee" in texte
            or "très haute" in texte
            or "tres haute" in texte
        ):
            confiance_nl = "Très élevée"

        elif (
            "confiance élevée" in texte
            or "confiance elevee" in texte
            or "haute confiance" in texte
        ):
            confiance_nl = "Élevée"

        elif "confiance moyenne" in texte:
            confiance_nl = "Moyenne"

        elif "confiance faible" in texte:
            confiance_nl = "Faible"

        # -----------------------------------------------------
        # SIGNAL
        # -----------------------------------------------------

        if (
            "achat fort" in texte
            or "achats forts" in texte
            or "fort achat" in texte
            or "forts achats" in texte
        ):
            signal_nl = "🟢 ACHAT FORT"

        elif (
            "achat" in texte
            or "achats" in texte
            or "haussier" in texte
            or "haussière" in texte
        ):
            signal_nl = "🟢 ACHAT"

        elif (
            "vente" in texte
            or "ventes" in texte
            or "baissier" in texte
            or "baissière" in texte
        ):
            signal_nl = "🔴 VENTE"

        # -----------------------------------------------------
        # CATÉGORIE
        # -----------------------------------------------------

        if "crypto" in texte or "cryptomonnaie" in texte:
            categorie_nl = "Crypto"

        elif "forex" in texte or "devises" in texte:
            categorie_nl = "Forex"

        elif (
            "action" in texte
            or "actions" in texte
            or "stock" in texte
            or "stocks" in texte
        ):
            categorie_nl = "Actions"

        elif (
            "matière première" in texte
            or "matières premières" in texte
            or "matiere premiere" in texte
            or "matières" in texte
            or "pétrole" in texte
            or "petrole" in texte
            or "or" in texte
        ):
            categorie_nl = "Matières Premières"

        elif "indice" in texte or "indices" in texte:
            categorie_nl = "Indices"

        elif "etf" in texte:
            categorie_nl = "ETF"

        # -----------------------------------------------------
        # DEMANDE "MEILLEURES"
        # -----------------------------------------------------

        recherche_meilleures = any(
            mot in texte
            for mot in [
                "meilleures",
                "meilleurs",
                "top",
                "meilleure",
                "meilleur",
                "opportunités fortes",
                "opportunites fortes"
            ]
        )

        if recherche_meilleures:

            if seuil_score_nl == 0:
                seuil_score_nl = 75

            if seuil_qualite_nl == 0:
                seuil_qualite_nl = 70

        # =====================================================
        # COMBINAISON FILTRES NATURELS + FILTRES MANUELS
        # =====================================================

        seuil_score_final = max(
            seuil_score_nl,
            score_filtre
        )

        seuil_qualite_final = max(
            seuil_qualite_nl,
            qualite_filtre
        )

        confiance_finale = confiance_nl

        if confiance_filtre != "Toutes":

            if confiance_finale is None:
                confiance_finale = confiance_filtre

            else:

                if (
                    ordre_confiance.index(confiance_filtre)
                    >
                    ordre_confiance.index(confiance_finale)
                ):
                    confiance_finale = confiance_filtre

        signal_final = signal_nl

        if signal_filtre != "Tous":

            signal_final = signal_filtre

        categorie_finale = categorie_nl

        if categorie_filtre != "Toutes":

            categorie_finale = categorie_filtre

        # =====================================================
        # RÉSUMÉ DE LA REQUÊTE COMPRISE
        # =====================================================

        st.markdown("### Critères compris")

        criteres = []

        criteres.append(
            f"PrediScore ≥ {seuil_score_final}"
        )

        if seuil_qualite_final > 0:
            criteres.append(
                f"Qualité ≥ {seuil_qualite_final}"
            )

        if confiance_finale:
            criteres.append(
                f"Confiance ≥ {confiance_finale}"
            )

        if signal_final:
            criteres.append(
                f"Signal : {signal_final}"
            )

        if categorie_finale:
            criteres.append(
                f"Catégorie : {categorie_finale}"
            )

        st.info(
            " • ".join(criteres)
        )

        # =====================================================
        # LISTE DES ACTIFS À SCANNER
        # =====================================================

        if categorie_finale:

            categories_a_scanner = [
                (
                    categorie_finale,
                    ASSETS.get(
                        categorie_finale,
                        {}
                    )
                )
            ]

        else:

            categories_a_scanner = ASSETS.items()

        results = []

        # =====================================================
        # ANALYSE DES MARCHÉS
        # =====================================================

        with st.spinner(
            "Analyse complète des marchés..."
        ):

            for cat, assets in categories_a_scanner:

                for nom, symbole in assets.items():

                    try:

                        df = charger_donnees(
                            symbole,
                            cat
                        )

                        if df is None or df.empty:
                            continue

                        ind = indicateurs(df)

                        score, signal, conf = prediscore(
                            ind
                        )

                        # -------------------------------------------------
                        # SCORE
                        # -------------------------------------------------

                        if score < seuil_score_final:
                            continue

                        # -------------------------------------------------
                        # CONFIANCE
                        # -------------------------------------------------

                        if confiance_finale:

                            if conf not in ordre_confiance:
                                continue

                            if (
                                ordre_confiance.index(conf)
                                <
                                ordre_confiance.index(
                                    confiance_finale
                                )
                            ):
                                continue

                        # -------------------------------------------------
                        # SIGNAL
                        # -------------------------------------------------

                        if signal_final:

                            if signal != signal_final:
                                continue

                        # -------------------------------------------------
                        # TECHNIQUE
                        # -------------------------------------------------

                        strategie = selectionner_technique(
                            ind,
                            score,
                            signal
                        )

                        if not strategie:
                            continue

                        qualite = strategie.get(
                            "qualite",
                            0
                        )

                        if qualite < seuil_qualite_final:
                            continue

                        # -------------------------------------------------
                        # PLAN
                        # -------------------------------------------------

                        plan = generer_plan_trade(
                            ind,
                            strategie
                        )

                        if not plan:
                            continue

                        if plan.get("statut") != "TRADE":
                            continue

                        # -------------------------------------------------
                        # APPROCHE
                        # -------------------------------------------------

                        approche = selectionner_approche(
                            ind,
                            score,
                            strategie,
                            plan
                        )

                        # -------------------------------------------------
                        # PRIORITÉ
                        # -------------------------------------------------

                        niveau = niveau_urgence_alerte(
                            score,
                            conf,
                            qualite
                        )

                        # -------------------------------------------------
                        # DONNÉES DU PLAN
                        # -------------------------------------------------

                        entree = plan.get(
                            "entry",
                            plan.get("entree", None)
                        )

                        stop = plan.get(
                            "sl",
                            plan.get("stop_loss", None)
                        )

                        tp1 = plan.get(
                            "tp1",
                            None
                        )

                        tp2 = plan.get(
                            "tp2",
                            None
                        )

                        tp3 = plan.get(
                            "tp3",
                            None
                        )

                        rr = plan.get(
                            "rr2",
                            plan.get(
                                "rr",
                                0
                            )
                        )

                        # -------------------------------------------------
                        # RÉSULTAT
                        # -------------------------------------------------

                        results.append({
                            "Actif": nom,
                            "Catégorie": cat,
                            "Score": score,
                            "Signal": signal,
                            "Confiance": conf,
                            "Qualité": qualite,
                            "Technique": strategie.get(
                                "nom",
                                "Non définie"
                            ),
                            "Approche": approche.get(
                                "approche",
                                "ATTENDRE"
                            ),
                            "Levier": approche.get(
                                "levier",
                                "0x"
                            ),
                            "Priorité": niveau,
                            "Entrée": entree,
                            "SL": stop,
                            "TP1": tp1,
                            "TP2": tp2,
                            "TP3": tp3,
                            "R/R": rr,
                            "Raison": approche.get(
                                "raison",
                                ""
                            )
                        })

                    except Exception:
                        continue

        # =====================================================
        # TRI DES RÉSULTATS
        # =====================================================

        results = sorted(
            results,
            key=lambda x: (
                x["Score"],
                x["Qualité"]
            ),
            reverse=True
        )

        # Limitation du nombre affiché
        results_affiches = results[
            :nombre_resultats
        ]

        # =====================================================
        # RÉSULTATS
        # =====================================================

        st.markdown("### Opportunités détectées")

        if not results:

            st.warning(
                "Aucune opportunité ne correspond "
                "aux critères demandés."
            )

        else:

            st.success(
                f"{len(results)} opportunité(s) détectée(s)"
            )

            st.caption(
                f"Affichage des {len(results_affiches)} "
                f"meilleurs résultats."
            )

            # =================================================
            # TABLEAU
            # =================================================

            tableau = []

            for r in results_affiches:

                tableau.append({
                    "Actif": r["Actif"],
                    "Score": r["Score"],
                    "Signal": r["Signal"],
                    "Confiance": r["Confiance"],
                    "Qualité": r["Qualité"],
                    "Technique": r["Technique"],
                    "Approche": r["Approche"],
                    "Priorité": r["Priorité"],
                    "R/R": r["R/R"]
                })

            st.dataframe(
                pd.DataFrame(tableau),
                use_container_width=True,
                hide_index=True
            )

            # =================================================
            # DÉTAILS
            # =================================================

            st.markdown("### Détails des opportunités")

            for r in results_affiches:

                with st.expander(
                    f"{r['Actif']} — "
                    f"{r['Signal']} — "
                    f"Score {r['Score']}"
                ):

                    c1, c2, c3, c4 = st.columns(4)

                    with c1:
                        st.metric(
                            "PrediScore",
                            r["Score"]
                        )

                    with c2:
                        st.metric(
                            "Qualité",
                            f"{r['Qualité']}/100"
                        )

                    with c3:
                        st.metric(
                            "Confiance",
                            r["Confiance"]
                        )

                    with c4:
                        st.metric(
                            "R/R",
                            r["R/R"]
                        )

                    st.write(
                        f"**Signal :** {r['Signal']}"
                    )

                    st.write(
                        f"**Technique :** {r['Technique']}"
                    )

                    st.write(
                        f"**Approche :** {r['Approche']}"
                    )

                    st.write(
                        f"**Levier :** {r['Levier']}"
                    )

                    st.write(
                        f"**Priorité :** {r['Priorité']}"
                    )

                    st.divider()

                    p1, p2, p3, p4, p5 = st.columns(5)

                    with p1:
                        st.metric(
                            "Entrée",
                            r["Entrée"]
                            if r["Entrée"] is not None
                            else "—"
                        )

                    with p2:
                        st.metric(
                            "Stop Loss",
                            r["SL"]
                            if r["SL"] is not None
                            else "—"
                        )

                    with p3:
                        st.metric(
                            "TP1",
                            r["TP1"]
                            if r["TP1"] is not None
                            else "—"
                        )

                    with p4:
                        st.metric(
                            "TP2",
                            r["TP2"]
                            if r["TP2"] is not None
                            else "—"
                        )

                    with p5:
                        st.metric(
                            "TP3",
                            r["TP3"]
                            if r["TP3"] is not None
                            else "—"
                        )

                    if r["Raison"]:

                        st.info(
                            f"**Pourquoi cette opportunité ?** "
                            f"{r['Raison']}"
         )
elif menu=="⚖️ Comparaison":
    st.title("Comparaison"); c1,c2=st.columns(2)
    with c1: cat1=st.selectbox("Cat 1",list(ASSETS.keys()),key="c1"); a1=st.selectbox("Actif 1",list(ASSETS[cat1].keys()),key="a1")
    with c2: cat2=st.selectbox("Cat 2",list(ASSETS.keys()),key="c2"); a2=st.selectbox("Actif 2",list(ASSETS[cat2].keys()),key="a2")
    if st.button("Comparer",type="primary",use_container_width=True):
        df1=charger_donnees(ASSETS[cat1][a1],cat1); df2=charger_donnees(ASSETS[cat2][a2],cat2)
        s1,sig1,_=prediscore(indicateurs(df1)); s2,sig2,_=prediscore(indicateurs(df2))
        st.metric(a1,f"{s1}/100",sig1); st.metric(a2,f"{s2}/100",sig2)

elif menu=="💼 Portefeuille":
    st.title("Portefeuille démo")
    st.caption("Argent virtuel : teste tes idées sans risque. Capital de départ : 10 000 USD.")
    email_courant = st.session_state.get("user_email", "")
    portefeuille = _normaliser_portefeuille(st.session_state.portfolio)
    st.session_state.portfolio = portefeuille
    if st.session_state.get("port_message"):
        st.success(st.session_state.pop("port_message"))

    def _trouver_categorie(nom_actif):
        for categorie, actifs in ASSETS.items():
            if nom_actif in actifs:
                return categorie
        return None

    def _prix_actuel(nom_actif, categorie):
        categorie = categorie or _trouver_categorie(nom_actif)
        if not categorie:
            return None
        try:
            df_prix = charger_donnees(ASSETS[categorie][nom_actif], categorie)
            if df_prix is not None and not df_prix.empty:
                return float(df_prix["Close"].iloc[-1])
        except Exception:
            pass
        return None

    # Positions et valeur du portefeuille
    lignes = []
    valeur_positions = 0.0
    for nom_actif, pos in portefeuille.items():
        prix = _prix_actuel(nom_actif, pos.get("cat"))
        valeur = (prix or pos["pru"]) * pos["qty"]
        valeur_positions += valeur
        gain = (prix - pos["pru"]) * pos["qty"] if prix and pos["pru"] else None
        lignes.append({
            "Actif": nom_actif,
            "Quantité": round(pos["qty"], 6),
            "Prix moyen d'achat": round(pos["pru"], 4),
            "Prix actuel": round(prix, 4) if prix else None,
            "Valeur (USD)": round(valeur, 2),
            "Gain / perte (USD)": round(gain, 2) if gain is not None else None,
            "Gain / perte (%)": round((prix / pos["pru"] - 1) * 100, 2) if prix and pos["pru"] else None,
        })

    total = st.session_state.cash + valeur_positions
    performance = total - CAPITAL_DEMO_INITIAL
    c1, c2, c3 = st.columns(3)
    c1.metric("Liquidités", f"{_usd(st.session_state.cash, 2)}")
    c2.metric("Positions", f"{_usd(valeur_positions, 2)}")
    c3.metric("Valeur totale", f"{_usd(total, 2)}", f"{_usd(performance, 2, True)} ({performance / CAPITAL_DEMO_INITIAL * 100:+.2f} %)")

    st.subheader("Mes positions")
    if lignes:
        st.dataframe(pd.DataFrame(lignes), use_container_width=True, hide_index=True)
    else:
        st.info("Aucune position pour le moment.")

    # Passer un ordre
    st.subheader("Passer un ordre")
    cat = st.selectbox("Marché", list(ASSETS.keys()), key="port_cat")
    name = st.selectbox("Actif", list(ASSETS.get(cat, {}).keys()), key="port_asset")
    qty = st.number_input("Quantité", min_value=0.001, max_value=1_000_000.0, value=1.0, key="port_qty")
    b1, b2 = st.columns(2)
    acheter = b1.button("Acheter", type="primary", use_container_width=True)
    vendre = b2.button("Vendre", use_container_width=True)

    if acheter or vendre:
        prix = _prix_actuel(name, cat)
        if not prix:
            st.error("Prix indisponible pour cet actif. Réessaie dans un instant.")
        elif acheter:
            montant = prix * qty
            if montant > st.session_state.cash:
                st.error(f"Liquidités insuffisantes : il faut {_usd(montant, 2)}.")
            else:
                pos = portefeuille.get(name, {"qty": 0.0, "pru": 0.0, "cat": cat})
                nouvelle_qty = pos["qty"] + qty
                pos["pru"] = (pos["qty"] * pos["pru"] + qty * prix) / nouvelle_qty
                pos["qty"] = nouvelle_qty
                pos["cat"] = cat
                portefeuille[name] = pos
                st.session_state.cash -= montant
                operation = {"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "type": "Achat",
                             "actif": name, "quantite": qty, "prix": prix, "montant": montant, "gain": None}
                st.session_state.operations.append(operation)
                try:
                    sauvegarder_compte_demo(email_courant, st.session_state.cash, portefeuille, operation)
                except Exception as e:
                    print(f"Erreur sauvegarde du portefeuille : {e}")
                    st.warning("Achat effectué, mais il n'a pas pu être enregistré.")
                st.session_state["port_message"] = f"Achat de {qty} {name} à {_usd(prix, 4)}."
                st.rerun()
        else:
            pos = portefeuille.get(name)
            if not pos or pos["qty"] < qty - 1e-9:
                st.error("Tu ne détiens pas assez de cet actif.")
            else:
                montant = prix * qty
                gain = (prix - pos["pru"]) * qty if pos["pru"] else None
                pos["qty"] -= qty
                if pos["qty"] <= 1e-9:
                    portefeuille.pop(name)
                st.session_state.cash += montant
                operation = {"date": datetime.now().strftime("%Y-%m-%d %H:%M"), "type": "Vente",
                             "actif": name, "quantite": qty, "prix": prix, "montant": montant, "gain": gain}
                st.session_state.operations.append(operation)
                try:
                    sauvegarder_compte_demo(email_courant, st.session_state.cash, portefeuille, operation)
                except Exception as e:
                    print(f"Erreur sauvegarde du portefeuille : {e}")
                    st.warning("Vente effectuée, mais elle n'a pas pu être enregistrée.")
                st.session_state["port_message"] = f"Vente de {qty} {name} à {_usd(prix, 4)}."
                st.rerun()

    st.subheader("Historique des opérations")
    if st.session_state.operations:
        st.dataframe(pd.DataFrame(st.session_state.operations[::-1]), use_container_width=True, hide_index=True)
    else:
        st.info("Aucune opération pour le moment.")

    with st.expander("Réinitialiser le portefeuille"):
        st.write("Toutes les positions et opérations seront effacées, et le solde revient à 10 000 USD.")
        confirmer = st.checkbox("Je confirme la réinitialisation", key="port_reset_ok")
        if st.button("Réinitialiser", disabled=not confirmer, use_container_width=True):
            try:
                reinitialiser_compte_demo(email_courant)
            except Exception as e:
                print(f"Erreur réinitialisation : {e}")
            st.session_state.cash = CAPITAL_DEMO_INITIAL
            st.session_state.portfolio = {}
            st.session_state.operations = []
            st.session_state["port_message"] = "Portefeuille réinitialisé."
            st.rerun()

elif menu=="🛡️ Gestion du risque":

    st.title("Gestion du risque")
    st.info("Protège ton capital en calculant automatiquement une taille de position adaptée au risque choisi.")

    # =========================
    # CAPITAL ET RISQUE
    # =========================

    capital = st.number_input(
        "Capital",
        min_value=0.0,
        value=10000.0,
        step=100.0
    )

    risque = st.slider(
        "Risque %",
        min_value=0.1,
        max_value=5.0,
        value=1.0,
        step=0.1
    )

    risque_usd = capital * risque / 100

    st.metric(
        "Risque $",
        f"{_usd(risque_usd, 2)}"
    )

    st.divider()

    # =========================
    # CHOIX DE L'ACTIF
    # =========================

    st.subheader("Actif à analyser")

    cat_risk = st.selectbox(
        "Catégorie",
        list(ASSETS.keys()),
        key="risk_category"
    )

    assets_cat = ASSETS[cat_risk]

    if isinstance(assets_cat, dict):
        noms_risk = list(assets_cat.keys())
    else:
        noms_risk = list(assets_cat)

    name_risk = st.selectbox(
        "Actif",
        noms_risk,
        key="risk_asset"
    )

    # Récupération du symbole
    if isinstance(assets_cat, dict):
        symbol_risk = assets_cat[name_risk]
    else:
        symbol_risk = name_risk

    # =========================
    # DONNÉES RÉELLES
    # =========================

    df_risk = charger_donnees(symbol_risk, cat_risk)

    if df_risk.empty:

        st.error(
            f"Impossible de récupérer les données pour {name_risk}"
        )

    else:

        prix_entree = float(df_risk["Close"].iloc[-1])

        # =========================
        # VOLATILITÉ / STOP LOSS
        # =========================

        if len(df_risk) >= 15:

            tr = pd.concat(
                [
                    df_risk["High"] - df_risk["Low"],
                    (df_risk["High"] - df_risk["Close"].shift()).abs(),
                    (df_risk["Low"] - df_risk["Close"].shift()).abs()
                ],
                axis=1
            ).max(axis=1)

            atr = float(tr.rolling(14).mean().iloc[-1])

        else:
            atr = float(
                (df_risk["High"] - df_risk["Low"]).mean()
            )

        if atr <= 0:
            st.warning("Volatilité insuffisante pour calculer le risque.")
        else:

            # =========================
            # STOP LOSS
            # =========================

            stop_distance = atr * 1.5

            stop_loss_long = prix_entree - stop_distance
            stop_loss_short = prix_entree + stop_distance

            distance_pct = (
                stop_distance / prix_entree
            ) * 100

            # =========================
            # TAILLE DE POSITION
            # =========================

            quantite = risque_usd / stop_distance

            valeur_position = quantite * prix_entree

            # On ne dépasse pas le capital disponible
            valeur_position = min(
                valeur_position,
                capital
            )

            quantite_finale = (
                valeur_position / prix_entree
            )

            # =========================
            # OBJECTIFS
            # =========================

            objectif_long = prix_entree + (stop_distance * 2)
            objectif_short = prix_entree - (stop_distance * 2)

            # =========================
            # AFFICHAGE
            # =========================

            st.subheader("Analyse du risque")

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Prix actuel",
                f"{prix_entree:,.4f}"
            )

            c2.metric(
                "Risque maximum",
                f"{_usd(risque_usd, 2)}"
            )

            c3.metric(
                "Distance SL",
                f"{distance_pct:.2f}%"
            )

            st.divider()

            c1, c2 = st.columns(2)

            with c1:
                st.markdown("### Scénario ACHAT")

                st.write(
                    f"**Entrée :** {prix_entree:,.4f}"
                )

                st.write(
                    f"**Stop-Loss :** {stop_loss_long:,.4f}"
                )

                st.write(
                    f"**Objectif 1:2 :** {objectif_long:,.4f}"
                )

            with c2:
                st.markdown("### Scénario VENTE")

                st.write(
                    f"**Entrée :** {prix_entree:,.4f}"
                )

                st.write(
                    f"**Stop-Loss :** {stop_loss_short:,.4f}"
                )

                st.write(
                    f"**Objectif 1:2 :** {objectif_short:,.4f}"
                )

            st.divider()

            st.subheader("Taille de position")

            c1, c2 = st.columns(2)

            c1.metric(
                "Position maximale",
                f"{_usd(valeur_position, 2)}"
            )

            c2.metric(
                "Quantité",
                f"{quantite_finale:.6f}"
            )

            st.caption(
                "La taille de position est calculée à partir du capital, "
                "du risque choisi et de la volatilité récente de l'actif."
  )# ============================================================
# 📊 BACKTEST PREDITRADE AI
# ============================================================

elif menu=="📊 Backtest":

    st.title("Backtest PrediTrade AI")
    st.write("Testez les performances de PrediTrade AI sur les données historiques.")

    # --------------------------------------------------------
    # PARAMÈTRES
    # --------------------------------------------------------

    col1, col2, col3 = st.columns(3)

    with col1:
        type_actif_bt = st.selectbox(
            "Type d'actif",
            list(ASSETS.keys()),
            key="bt_type_actif"
        )

    with col2:
        actif_bt = st.selectbox(
            "Actif",
            ASSETS[type_actif_bt],
            key="bt_actif"
        )

    with col3:
        capital_bt = st.number_input(
            "Capital initial",
            min_value=100.0,
            value=10000.0,
            step=500.0,
            key="bt_capital"
        )

    col4, col5, col6 = st.columns(3)

    with col4:
        risque_bt = st.number_input(
            "Risque par trade (%)",
            min_value=0.1,
            max_value=10.0,
            value=1.0,
            step=0.1,
            key="bt_risque"
        )

    with col5:
        frais_bt = st.number_input(
            "Frais (bps)",
            min_value=0.0,
            value=5.0,
            step=1.0,
            key="bt_frais"
        )

    with col6:
        slippage_bt = st.number_input(
            "Slippage (bps)",
            min_value=0.0,
            value=2.0,
            step=1.0,
            key="bt_slippage"
        )

    st.divider()

    # --------------------------------------------------------
    # BOUTON
    # --------------------------------------------------------

    if st.button(
        "LANCER LE BACKTEST",
        type="primary",
        use_container_width=True
    ):

        try:

            with st.spinner(
                f"Analyse historique de {actif_bt}..."
            ):

                df_bt = charger_donnees(
                    actif_bt,
                    type_actif_bt
                )

                # --------------------------------------------
                # DONNÉES
                # --------------------------------------------

                if df_bt.empty:
                  st.error("Aucune donnée historique disponible.")
                  st.warning(
                    "Le téléchargement des données a échoué. "
                    "Vérifiez la connexion aux sources Binance/Yahoo."
                  )
                  st.write("Actif sélectionné :", actif_bt) 
                  st.write("Type d'actif :", type_actif_bt)
                  st.stop()

                elif len(df_bt) < 220:

                    st.warning(
                        f"Données insuffisantes : "
                        f"{len(df_bt)} bougies disponibles. "
                        f"Le moteur nécessite au moins 220 bougies."
                    )

                else:

                    # ----------------------------------------
                    # BACKTEST
                    # ----------------------------------------

                    resultat_bt = backtester_strategie(
                        df_bt,
                        capital_initial=capital_bt,
                        risque_par_trade=risque_bt / 100,
                        frais_bps=frais_bt,
                        slippage_bps=slippage_bt,
                        max_bougies_trade=50
                    )

                    # ----------------------------------------
                    # STATUT
                    # ----------------------------------------

                    if resultat_bt.get("statut") != "OK":

                        st.warning(
                            resultat_bt.get(
                                "message",
                                "Le backtest n'a produit aucun résultat."
                            )
                        )

                    else:

                        st.success(
                            "Backtest terminé."
                        )

                        # ====================================
                        # RÉSULTATS PRINCIPAUX
                        # ====================================

                        st.subheader("Résultats")

                        capital_final = float(
                            resultat_bt["capital_final"]
                        )

                        profit_total = float(
                            resultat_bt["profit_total"]
                        )

                        rendement = float(
                            resultat_bt["rendement"]
                        )

                        nb_trades = int(
                            resultat_bt["nb_trades"]
                        )

                        winrate = float(
                            resultat_bt["winrate"]
                        )

                        profit_factor = resultat_bt[
                            "profit_factor"
                        ]

                        max_drawdown = float(
                            resultat_bt["max_drawdown"]
                        )

                        score_robustesse = int(
                            resultat_bt["score_robustesse"]
                        )

                        # ------------------------------------
                        # LIGNE 1
                        # ------------------------------------

                        a, b, c, d = st.columns(4)

                        a.metric(
                            "Capital final",
                            f"{_usd(capital_final, 2)}"
                        )

                        b.metric(
                            "Profit",
                            f"{_usd(profit_total, 2)}"
                        )

                        c.metric(
                            "Rendement",
                            f"{rendement:+.2f}%"
                        )

                        d.metric(
                            "Trades",
                            nb_trades
                        )

                        # ------------------------------------
                        # LIGNE 2
                        # ------------------------------------

                        e, f, g, h = st.columns(4)

                        e.metric(
                            "Winrate",
                            f"{winrate:.1f}%"
                        )

                        if profit_factor == float("inf"):
                            pf_text = "∞"
                        else:
                            pf_text = f"{float(profit_factor):.2f}"

                        f.metric(
                            "Profit Factor",
                            pf_text
                        )

                        g.metric(
                            "Drawdown max",
                            f"{max_drawdown:.2f}%"
                        )

                        h.metric(
                            "Robustesse",
                            f"{score_robustesse}/100"
                        )

                        # ====================================
                        # COURBE D'ÉQUITÉ
                        # ====================================

                        st.subheader(
                            "Courbe d'équité"
                        )

                        equity_df = resultat_bt.get(
                            "equity_curve"
                        )

                        if (
                            equity_df is not None
                            and not equity_df.empty
                            and "capital" in equity_df.columns
                        ):

                            st.line_chart(
                                equity_df["capital"],
                                use_container_width=True
                            )

                        else:

                            trades_temp = resultat_bt.get(
                                "trades"
                            )

                            if (
                                trades_temp is not None
                                and not trades_temp.empty
                            ):

                                courbe = trades_temp[
                                    ["date_sortie", "capital"]
                                ].copy()

                                courbe = courbe.dropna(
                                    subset=["date_sortie"]
                                )

                                if not courbe.empty:

                                    courbe = courbe.set_index(
                                        "date_sortie"
                                    )

                                    st.line_chart(
                                        courbe["capital"],
                                        use_container_width=True
                                    )

                                else:

                                    st.info(
                                        "Courbe d'équité indisponible."
                                    )

                            else:

                                st.info(
                                    "Courbe d'équité indisponible."
                                )

                        # ====================================
                        # STATISTIQUES
                        # ====================================

                        st.subheader(
                            "Statistiques détaillées"
                        )

                        x1, x2, x3, x4 = st.columns(4)

                        x1.metric(
                            "Gagnants",
                            resultat_bt["gagnants"]
                        )

                        x2.metric(
                            "Perdants",
                            resultat_bt["perdants"]
                        )

                        x3.metric(
                            "Meilleur trade",
                            f"{_usd(resultat_bt['meilleur_trade'], 2)}"
                        )

                        x4.metric(
                            "Pire trade",
                            f"{_usd(resultat_bt['pire_trade'], 2)}"
                        )

                        x5, x6, x7, x8 = st.columns(4)

                        x5.metric(
                            "Expectancy",
                            f"{resultat_bt['expectancy_R']:.2f} R"
                        )

                        x6.metric(
                            "Sharpe",
                            f"{resultat_bt['sharpe']:.2f}"
                        )

                        x7.metric(
                            "Meilleure série",
                            resultat_bt[
                                "meilleure_serie_gains"
                            ]
                        )

                        x8.metric(
                            "Pire série",
                            resultat_bt[
                                "pire_serie_pertes"
                            ]
                        )

                        # ====================================
                        # STRATÉGIES
                        # ====================================

                        stats_strategies = resultat_bt.get(
                            "statistiques_strategies"
                        )

                        if (
                            stats_strategies is not None
                            and not stats_strategies.empty
                        ):

                            st.subheader(
                                "Performance par stratégie"
                            )

                            st.dataframe(
                                stats_strategies,
                                use_container_width=True,
                                hide_index=True
                            )

                        # ====================================
                        # SIGNAUX
                        # ====================================

                        stats_signaux = resultat_bt.get(
                            "statistiques_signaux"
                        )

                        if (
                            stats_signaux is not None
                            and not stats_signaux.empty
                        ):

                            st.subheader(
                                "Performance par signal"
                            )

                            st.dataframe(
                                stats_signaux,
                                use_container_width=True,
                                hide_index=True
                            )

                        # ====================================
                        # BIAIS
                        # ====================================

                        stats_biais = resultat_bt.get(
                            "statistiques_biais"
                        )

                        if (
                            stats_biais is not None
                            and not stats_biais.empty
                        ):

                            st.subheader(
                                "Performance par biais"
                            )

                            st.dataframe(
                                stats_biais,
                                use_container_width=True,
                                hide_index=True
                            )

                        # ====================================
                        # HISTORIQUE
                        # ====================================

                        trades_bt = resultat_bt.get(
                            "trades"
                        )

                        if (
                            trades_bt is not None
                            and not trades_bt.empty
                        ):

                            st.subheader(
                                "Historique des trades"
                            )

                            st.dataframe(
                                trades_bt,
                                use_container_width=True,
                                hide_index=True
                            )

                        else:

                            st.info(
                                "Aucun trade enregistré."
                            )

        except Exception as erreur:

            st.error(
                "Une erreur est survenue pendant le backtest."
            )

            st.exception(erreur)

elif menu=="📚 Historique":
    st.title("Historique")
    if st.session_state.history: st.dataframe(pd.DataFrame(st.session_state.history),use_container_width=True)
    else: st.info("Aucune analyse")

elif menu=="🤖 Assistant IA":
    st.title("Assistant IA")
    if not (st.session_state.is_premium or reglage_bool("gratuit_assistant_ia")): st.warning("Premium requis")
    else:
        q=st.text_area("Question")
        if st.button("Envoyer"):
            ctx=str(st.session_state.history[-3:])
            with st.spinner("IA..."): rep=assistant_gemini(q,ctx); st.markdown(rep)

elif menu=="📄 Rapports":
    st.title("Rapports")
    if st.session_state.history: df=pd.DataFrame(st.session_state.history); st.dataframe(df); st.download_button("CSV",df.to_csv(index=False),"rapport.csv")
    else: st.info("Aucune donnée")

elif menu=="🔔 Alertes":
    st.title("Radar intelligent")
    st.caption("Détection des opportunités avec plan de trade automatique.")

    # =========================================================
    # CONFIGURATION
    # =========================================================
    dispo = []
    for c, a in ASSETS.items():
        dispo.extend(list(a.keys()))

    choisis = st.multiselect(
        "📊 Actifs à surveiller",
        dispo,
        default=[x for x in ["Bitcoin (BTC)", "Ethereum (ETH)"] if x in dispo]
    )

    col1, col2 = st.columns(2)

    with col1:
        seuil = st.slider(
            "Score minimum",
            50, 95, 75
        )

    with col2:
        qualite_min = st.selectbox(
            "Confiance minimale",
            ["Toutes", "Moyenne", "Élevée", "Très élevée"],
            index=1
        )

    # =========================================================
    # SCANNER
    # =========================================================
    if st.button("Lancer le radar", use_container_width=True):

        if not choisis:
            st.warning("Sélectionne au moins un actif.")

        else:

            res = []

            niveaux = {
                "Faible": 0,
                "Moyenne": 1,
                "Élevée": 2,
                "Très élevée": 3
            }

            with st.spinner("Analyse intelligente des marchés..."):

                for nom in choisis:

                    for c, a in ASSETS.items():

                        if nom not in a:
                            continue

                        symbol = a[nom]

                        try:

                            # -------------------------------------------------
                            # DONNÉES
                            # -------------------------------------------------
                            df = charger_donnees(symbol, c)

                            if df.empty:
                                continue

                            # -------------------------------------------------
                            # INDICATEURS
                            # -------------------------------------------------
                            ind = indicateurs(df)

                            # -------------------------------------------------
                            # PREDISCORE
                            # -------------------------------------------------
                            score, sig, conf = prediscore(ind)

                            if score < seuil:
                                continue

                            if niveaux.get(conf, 0) < niveaux.get(qualite_min, 0):
                                continue
                            strategie = selectionner_technique(ind, score, sig)
                            plan = generer_plan_trade(ind, strategie)
                            approche = selectionner_approche(
                              ind,
                              score,
                              strategie,
                              plan
                            )
                            # Pas de trade = pas d'alerte exploitable
                            if plan.get("statut") != "TRADE":
                                continue

                            prix = float(plan["entree"])

                            # -------------------------------------------------
                            # TENDANCE
                            # -------------------------------------------------
                            tendance = "Neutre"

                            try:
                                ema20 = float(ind["EMA20"].iloc[-1])
                                ema50 = float(ind["EMA50"].iloc[-1])

                                if ema20 > ema50:
                                    tendance = "📈 Haussière"
                                elif ema20 < ema50:
                                    tendance = "📉 Baissière"
                            except Exception:
                                pass

                            # -------------------------------------------------
                            # NIVEAU D'ALERTE
                            # -------------------------------------------------
                            if score >= 85:
                                niveau = "🔥 OPPORTUNITÉ EXCEPTIONNELLE"
                            elif score >= 80:
                                niveau = "🔥 OPPORTUNITÉ FORTE"
                            else:
                                niveau = "🟢 OPPORTUNITÉ"

                            res.append({
                                "Actif": nom,
                                "Score": score,
                                "Signal": sig,
                                "Confiance": conf,
                                "Tendance": tendance,
                                "Biais": plan["biais"],
                                "Approche": approche.get("approche", "ATTENDRE"),
                                "Levier": approche.get("levier", "0x"),
                                "Raison approche": approche.get("raison", ""),
                                "Niveau approche": approche.get("niveau", ""),
                                "Stratégie": strategie.get(
                                    "nom",
                                    "Automatique"
                                ),
                                "Urgence": niveau_urgence_alerte(
                                  score,
                                  conf,
                                  strategie.get("qualite", 0)
                                ),
                                "Entrée": plan["entree"],
                                "Stop Loss": plan["stop_loss"],
                                "TP1": plan["tp1"],
                                "TP2": plan["tp2"],
                                "TP3": plan["tp3"],
                                "R/R": plan["rr2"],
                                "Qualité": plan["qualite"],
                                "Niveau": niveau
                            })

                        except Exception:
                            continue

            # =========================================================
            # AFFICHAGE
            # =========================================================
            if res:

                df_alertes = pd.DataFrame(res)

                df_alertes = df_alertes.sort_values(
                    "Score",
                    ascending=False
                )

                st.success(
                    f"{len(res)} opportunité(s) détectée(s)"
                )

                # =====================================================
                # CARTES D'ALERTES
                # =====================================================
                for _, alerte in df_alertes.iterrows():

                    st.markdown("---")

                    st.subheader(
                        f"{alerte['Niveau']} — {alerte['Actif']}"
                    )

                    c1, c2, c3, c4 = st.columns(4)

                    with c1:
                        st.metric(
                            "PrediScore",
                            f"{alerte['Score']}/100"
                        )

                    with c2:
                        st.metric(
                            "Confiance",
                            alerte["Confiance"]
                        )

                    with c3:
                        st.metric(
                            "Qualité",
                            f"{alerte['Qualité']}/100"
                        )

                    with c4:
                        st.metric(
                            "R/R",
                            f"1:{alerte['R/R']}"
                        )

                    st.write(
                        f"**Signal :** {alerte['Signal']}"
                    )
                    st.write(
                        f"**État de l'alerte :** {alerte.get('État', '🆕 NOUVELLE')}"
                    )
                    if alerte.get("État") in ("📈 RENFORCÉE", "📉 AFFAIBLIE"):
                       st.caption(
                       f"Variation du PrediScore : {alerte.get('Variation', 0):+.0f} points"
                    )

                    st.write(
                        f"**Tendance :** {alerte['Tendance']}  |  "
                        f"**Biais :** {alerte['Biais']}"
                    )

                    st.write(
                      f"**Stratégie :** {alerte['Stratégie']}"
                    ) 
                    st.write(
                      f"**Approche :** {alerte['Approche']}"
                    )
                    st.write(
                      f"**Levier :** {alerte.get('Levier', '0x')}"
                    )
                    st.write(
                      f"**Urgence :** {alerte.get('Urgence', '🟢 SURVEILLANCE')}"
                    )
                    st.info(
                      f"**Pourquoi cette approche ?** {alerte['Raison approche']}"
                   )
                   
                    st.write(
                     f"**Niveau :** {alerte['Niveau approche']}"
                   )
                    st.markdown("### Plan de trade")
                    p1, p2, p3, p4 = st.columns(4)
                    with p1:
                      st.metric(
                          "Entrée",
                          f"{_usd(alerte['Entrée'], 4)}"
                      )

                    with p2:
                      st.metric(
                          "Stop Loss",
                          f"{_usd(alerte['Stop Loss'], 4)}"
                      )

                    with p3:
                      st.metric(
                          "TP1",
                          f"{_usd(alerte['TP1'], 4)}"
                      )

                    with p4:
                      st.metric(
                          "TP2",
                          f"{_usd(alerte['TP2'], 4)}"
                      )

                st.write(
                      f"**TP3 :** {_usd(alerte['TP3'], 4)}"
                  )

                # =====================================================
                # TABLEAU
                # =====================================================
                st.markdown("---")
                st.markdown("### Vue globale des opportunités")

                st.dataframe(
                    df_alertes,
                    use_container_width=True,
                    hide_index=True
                )

            else:

                st.info(
                    "Aucune opportunité ne respecte actuellement "
                    "les critères sélectionnés."
          )
elif menu == "🔔 Notifications":

    # =========================================================
    # 🔔 CENTRE DE NOTIFICATIONS — PREDITRADE AI
    # =========================================================

    initialiser_notifications()

    notifications = st.session_state.get("notifications", [])
    pref = st.session_state.notification_preferences

    st.title("Centre de notifications")
    st.caption("Surveillance intelligente des opportunités détectées par PrediTrade AI.")

    # =========================================================
    # CONFIGURATION
    # =========================================================

    with st.expander("Configuration de la surveillance", expanded=False):

        col1, col2 = st.columns(2)

        with col1:
            pref["enabled"] = st.toggle(
                "Activer la surveillance",
                value=pref.get("enabled", True)
            )

            pref["threshold"] = st.slider(
                "Seuil PrediScore",
                50,
                95,
                pref.get("threshold", 75)
            )

        with col2:
            pref["min_confidence"] = st.selectbox(
                "Confiance minimale",
                ["Faible", "Moyenne", "Élevée", "Très élevée"],
                index=[
                    "Faible",
                    "Moyenne",
                    "Élevée",
                    "Très élevée"
                ].index(
                    pref.get("min_confidence", "Moyenne")
                )
            )

            pref["min_quality"] = st.slider(
                "Qualité minimale du setup",
                0,
                100,
                pref.get("min_quality", 60)
            )

        dispo = []

        for categorie, actifs in ASSETS.items():
            dispo.extend(list(actifs.keys()))

        pref["assets"] = st.multiselect(
            "📡 Actifs surveillés",
            dispo,
            default=[
                x for x in pref.get("assets", [])
                if x in dispo
            ]
        )

        st.session_state.notification_preferences = pref

    # =========================================================
    # ANALYSE
    # =========================================================

    col1, col2, col3 = st.columns(3)

    urgentes = [
        n for n in notifications
        if n.get("niveau") == "🔴 URGENTE"
    ]

    importantes = [
        n for n in notifications
        if n.get("niveau") == "🟠 IMPORTANTE"
    ]

    renforcees = [
        n for n in notifications
        if n.get("etat") == "📈 RENFORCÉE"
    ]

    with col1:
        st.metric(
            "Alertes",
            len(notifications)
        )

    with col2:
        st.metric(
            "Urgentes",
            len(urgentes)
        )

    with col3:
        st.metric(
            "Renforcées",
            len(renforcees)
        )

    # =========================================================
    # VERIFICATION
    # =========================================================

    st.markdown("### Surveillance")

    if st.button(
        "Vérifier les marchés maintenant",
        use_container_width=True
    ):

        with st.spinner("Analyse des marchés en cours..."):

            nouvelles_alertes = scanner_notifications_complet()

        if nouvelles_alertes:

            st.success(
                f"{len(nouvelles_alertes)} alerte(s) détectée(s)"
            )

            st.rerun()

        else:

            st.info(
                "Aucune nouvelle alerte correspondant à vos critères."
            )

    # =========================================================
    # FILTRES
    # =========================================================

    st.markdown("### Filtrer les alertes")

    filtre_col1, filtre_col2 = st.columns(2)

    with filtre_col1:

        filtre_etat = st.selectbox(
            "État",
            [
                "Toutes",
                "🆕 NOUVELLE",
                "📈 RENFORCÉE",
                "🔁 STABLE",
                "📉 AFFAIBLIE"
            ]
        )

    with filtre_col2:

        filtre_niveau = st.selectbox(
            "Priorité",
            [
                "Toutes",
                "🔴 URGENTE",
                "🟠 IMPORTANTE",
                "🟢 SURVEILLANCE"
            ]
        )

    # =========================================================
    # APPLICATION DES FILTRES
    # =========================================================

    alertes_affichees = notifications

    if filtre_etat != "Toutes":

        alertes_affichees = [
            n for n in alertes_affichees
            if n.get("etat", "🆕 NOUVELLE") == filtre_etat
        ]

    if filtre_niveau != "Toutes":

        alertes_affichees = [
            n for n in alertes_affichees
            if n.get("niveau", "") == filtre_niveau
        ]

    # =========================================================
    # LISTE DES ALERTES
    # =========================================================

    st.markdown("### Alertes détectées")

    if not alertes_affichees:

        st.info(
            "Aucune alerte à afficher avec les filtres actuels."
        )

    else:

        for n in reversed(alertes_affichees):

            actif = n.get("actif", "Actif inconnu")
            score = n.get("score", 0)
            signal = n.get("signal", "—")
            confiance = n.get("confiance", "—")
            technique = n.get("technique", "Non définie")
            qualite = n.get("qualite", 0)
            approche = n.get("approche", "ATTENDRE")
            levier = n.get("levier", "0x")
            raison = n.get("raison", "")
            niveau = n.get("niveau", "🟢 SURVEILLANCE")
            etat = n.get("etat", "🆕 NOUVELLE")
            variation = n.get("variation", 0)
            date = n.get("date", "")

            with st.container(border=True):

                titre_col, score_col = st.columns([3, 1])

                with titre_col:

                    st.subheader(actif)

                    st.write(
                        f"**{signal}** · {confiance}"
                    )

                    st.caption(date)

                with score_col:

                    st.metric(
                        "PrediScore",
                        score,
                        f"{variation:+.0f}" if variation else None
                    )

                info1, info2, info3 = st.columns(3)

                with info1:
                    st.write(
                        f"**Priorité :** {niveau}"
                    )

                with info2:
                    st.write(
                        f"**État :** {etat}"
                    )

                with info3:
                    st.write(
                        f"**Qualité :** {qualite}/100"
                    )

                st.divider()

                detail1, detail2 = st.columns(2)

                with detail1:

                    st.write(
                        f"**Technique :** {technique}"
                    )

                    st.write(
                        f"**Approche :** {approche}"
                    )

                with detail2:

                    st.write(
                        f"**Levier :** {levier}"
                    )

                    if variation:
                        st.write(
                            f"**Variation :** "
                            f"{variation:+.0f} points"
                        )

                if raison:

                    st.info(
                        f"**Analyse PrediTrade :** {raison}"
                    )

    # =========================================================
    # HISTORIQUE
    # =========================================================

    with st.expander("Historique des notifications"):

        if notifications:

            st.dataframe(
                [
                    {
                        "Date": n.get("date", ""),
                        "Actif": n.get("actif", ""),
                        "Score": n.get("score", 0),
                        "Signal": n.get("signal", ""),
                        "Confiance": n.get("confiance", ""),
                        "État": n.get("etat", "🆕 NOUVELLE"),
                        "Variation": n.get("variation", 0),
                        "Priorité": n.get("niveau", ""),
                    }
                    for n in reversed(notifications)
                ],
                use_container_width=True,
                hide_index=True
            )

        else:

            st.caption(
                "Aucun historique de notification."
)
elif menu=="⚙️ Paiement":
    st.title("Paiement Premium")
    email_courant = st.session_state.get("user_email", "")

    if not CAMPAY_OK:
        st.error("Le paiement est momentanément indisponible. Réessaie plus tard.")
    else:
        # Paiements déjà lancés et pas encore confirmés
        try:
            en_attente = paiements_en_attente(email_courant)
        except Exception:
            en_attente = []

        if en_attente:
            st.info(
                "Un paiement est en attente. Valide-le sur ton téléphone "
                "(composer le code reçu ou confirmer la notification), puis clique sur Vérifier."
            )
            if st.button("Vérifier mon paiement", type="primary", use_container_width=True):
                with st.spinner("Vérification auprès de CamPay..."):
                    if verifier_paiements_en_attente(email_courant):
                        st.success("Paiement confirmé ! Ton compte est maintenant Premium.")
                        st.balloons()
                    else:
                        restants = paiements_en_attente(email_courant)
                        if restants:
                            st.warning("Paiement toujours en attente de confirmation.")
                        else:
                            st.error("Le paiement a échoué ou a été annulé. Tu peux réessayer.")
            st.divider()

        prix_premium = str(reglage_int("premium_prix_xaf"))
        duree_premium = reglage_int("premium_duree_jours")
        fin_premium = st.session_state.get("premium_until")
        if st.session_state.get("is_premium") and fin_premium and not trial_active():
            st.success(f"Premium actif jusqu'au {fin_premium.strftime('%d/%m/%Y')}. Un nouveau paiement prolonge l'abonnement.")
        if True:
            st.write(f"Abonnement Premium : **{prix_premium} XAF pour {duree_premium} jours**")
            numero = st.text_input("Numéro Mobile Money (MTN ou Orange)", placeholder="2376XXXXXXXX")
            if st.button(f"Payer {prix_premium} XAF", use_container_width=True):
                num = numero.strip().replace(" ", "").lstrip("+")
                if not num.startswith("237") or len(num) != 12 or not num.isdigit():
                    st.error("Numéro invalide. Format attendu : 2376XXXXXXXX")
                else:
                    import uuid
                    ext = "PREDITRADE-" + str(uuid.uuid4())[:8].upper()
                    try:
                        with st.spinner("Envoi de la demande de paiement..."):
                            res = campay.initCollect({
                                "amount": prix_premium,
                                "currency": "XAF",
                                "from": num,
                                "description": "PrediTrade AI Premium",
                                "external_reference": ext
                            })
                        reference = res.get("reference") if isinstance(res, dict) else None
                        if not reference:
                            message = res.get("message", "Erreur inconnue") if isinstance(res, dict) else "Erreur inconnue"
                            st.error(f"Paiement refusé : {message}")
                        else:
                            enregistrer_paiement(reference, ext, email_courant, prix_premium)
                            st.info("Confirme le paiement sur ton téléphone. Vérification automatique pendant 1 minute...")
                            statut = "PENDING"
                            barre = st.progress(0)
                            for i in range(12):
                                time.sleep(5)
                                statut = verifier_paiement(reference, email_courant)
                                barre.progress((i + 1) / 12)
                                if statut != "PENDING":
                                    break
                            if statut == "SUCCESSFUL":
                                st.success("Paiement confirmé ! Ton compte est maintenant Premium.")
                                st.balloons()
                            elif statut == "FAILED":
                                st.error("Le paiement a échoué ou a été annulé.")
                            else:
                                st.warning(
                                    "Pas encore de confirmation. Si tu as validé sur ton téléphone, "
                                    "reviens sur cette page et clique sur « Vérifier mon paiement »."
                                )
                    except Exception as e:
                        print(f"Erreur paiement CamPay : {e}")
                        st.error("Une erreur est survenue pendant le paiement. Réessaie dans un instant.")
elif menu=="🔗 Connexions aux plateformes":
    st.title("Connexions aux plateformes")
    st.caption(
        "Connectez votre compte de trading pour voir votre solde réel dans PrediTrade AI. "
        "La connexion est en lecture seule : PrediTrade ne peut ni passer d'ordre, ni retirer, ni transférer."
    )

    email_plateformes = st.session_state.get("user_email", "")
    st.divider()

    # ==============================
    # BINANCE
    # ==============================
    st.subheader("Binance")

    if _chiffreur_binance() is None:
        st.error(
            "La connexion Binance n'est pas encore activée sur ce serveur : "
            "l'administrateur doit ajouter le secret BINANCE_CLE_CHIFFREMENT."
        )
        connexion_binance = None
    else:
        try:
            connexion_binance = charger_connexion_plateforme(email_plateformes, "binance")
        except BinanceErreur as e:
            st.error(str(e))
            connexion_binance = None
            if st.button("Supprimer la clé enregistrée", key="binance_supprimer_illisible"):
                supprimer_connexion_plateforme(email_plateformes, "binance")
                st.rerun()
        except Exception as e:
            print(f"Erreur lecture connexion Binance : {e}")
            st.error("Impossible de lire votre connexion Binance pour le moment.")
            connexion_binance = None

    if connexion_binance:
        depuis = _date_ou_none(connexion_binance.get("depuis"))
        st.success(
            "Compte Binance connecté en lecture seule"
            + (f" depuis le {depuis.strftime('%d/%m/%Y')}." if depuis else ".")
        )
        b1, b2, _ = st.columns([1, 1, 2])
        with b1:
            actualiser = st.button("Actualiser le solde", icon=":material/refresh:",
                                   use_container_width=True, key="binance_actualiser")
        with b2:
            if st.button("Déconnecter Binance", icon=":material/link_off:",
                         use_container_width=True, key="binance_deconnecter"):
                supprimer_connexion_plateforme(email_plateformes, "binance")
                st.session_state.pop("_binance_cache", None)
                st.success("Binance déconnecté. Pense aussi à supprimer la clé API sur Binance.")
                st.rerun()

        try:
            with st.spinner("Lecture du solde Binance..."):
                porte_binance = portefeuille_binance_utilisateur(email_plateformes, forcer=actualiser)
        except BinanceErreur as e:
            st.error(str(e))
            porte_binance = None
        except Exception as e:
            print(f"Erreur solde Binance : {e}")
            st.error("Binance ne répond pas pour le moment. Réessaie dans un instant.")
            porte_binance = None

        if porte_binance:
            total_txt = f"{porte_binance['total_usd']:,.2f}".replace(",", " ").replace(".", ",")
            m1, m2 = st.columns(2)
            m1.metric("Valeur totale (Spot)", f"{total_txt} $")
            m2.metric("Actifs détenus", len(porte_binance["lignes"]))
            if porte_binance["lignes"]:
                tableau = pd.DataFrame([{
                    "Actif": l["actif"],
                    "Quantité": l["quantite"],
                    "Dont bloqué (ordres)": l["bloque"],
                    "Prix (USD)": l["prix_usd"],
                    "Valeur (USD)": l["valeur_usd"],
                } for l in porte_binance["lignes"]])
                st.dataframe(
                    tableau, hide_index=True, use_container_width=True,
                    column_config={
                        "Quantité": st.column_config.NumberColumn(format="%.8g"),
                        "Dont bloqué (ordres)": st.column_config.NumberColumn(format="%.8g"),
                        "Prix (USD)": st.column_config.NumberColumn(format="%.4f"),
                        "Valeur (USD)": st.column_config.NumberColumn(format="%.2f"),
                    },
                )
            else:
                st.info("Aucun actif sur le compte Spot Binance.")
            st.caption(
                f"Mis à jour à {porte_binance['maj'].strftime('%H:%M:%S')}. "
                "Seul le compte Spot (et Simple Earn) est affiché ; les comptes Futures et Financement ne le sont pas."
            )

    elif _chiffreur_binance() is not None:
        with st.expander("Comment créer une clé API en lecture seule sur Binance", expanded=True):
            st.markdown(
                "1. Sur Binance (site ou application), ouvre **Profil → Gestion des API**.\n"
                "2. Clique sur **Créer une API**, choisis **Générée par le système** et donne-lui un nom, "
                "par exemple *PrediTrade*.\n"
                "3. Dans les autorisations, laisse **uniquement « Activer la lecture »** cochée. "
                "Ne coche ni le trading, ni les retraits, ni les transferts.\n"
                "4. Conseillé : choisis **« Restreindre l'accès aux IP de confiance »** et indique "
                "l'adresse IP publique du serveur PrediTrade.\n"
                "5. Copie la **clé API** et la **clé secrète** ci-dessous. La clé secrète n'est affichée "
                "qu'une seule fois par Binance."
            )
        with st.form("form_binance", clear_on_submit=True):
            cle_api_saisie = st.text_input("Clé API", type="password")
            secret_saisi = st.text_input("Clé secrète", type="password")
            envoyer = st.form_submit_button("Connecter Binance", type="primary", use_container_width=True)
        if envoyer:
            cle_api_saisie, secret_saisi = cle_api_saisie.strip(), secret_saisi.strip()
            if not cle_api_saisie or not secret_saisi:
                st.error("Renseigne la clé API et la clé secrète.")
            else:
                try:
                    with st.spinner("Vérification de la clé auprès de Binance..."):
                        restrictions = binance_requete_signee(
                            "/sapi/v1/account/apiRestrictions", cle_api_saisie, secret_saisi
                        )
                    acceptee, bloquants, avertissements = controler_permissions_binance(restrictions)
                    if not acceptee:
                        st.error("Clé refusée pour ta sécurité :\n\n- " + "\n- ".join(bloquants))
                    else:
                        enregistrer_connexion_plateforme(
                            email_plateformes, "binance", cle_api_saisie, secret_saisi,
                            {k: v for k, v in restrictions.items() if isinstance(v, bool)},
                        )
                        st.session_state.pop("_binance_cache", None)
                        for a in avertissements:
                            st.warning(a)
                        st.success("Binance connecté. Ton solde réel s'affiche maintenant ici et sur le tableau de bord en mode Réel.")
                        st.rerun()
                except BinanceErreur as e:
                    st.error(str(e))
                except Exception as e:
                    print(f"Erreur connexion Binance : {e}")
                    st.error("La connexion à Binance a échoué. Réessaie dans un instant.")

    st.divider()

    # ==============================
    # AUTRES PLATEFORMES
    # ==============================
    st.subheader("Autres plateformes")

    c1, c2 = st.columns(2)

    with c1:
        st.info("Bybit\n\nBientôt disponible")

    with c2:
        st.info("OKX\n\nBientôt disponible")

# ============================================================
# 👤 MON PROFIL
# ============================================================
if menu == "👤 Mon profil":
    st.title("Mon profil")
    email_courant = st.session_state.get("user_email", "")
    try:
        infos = get_user(email_courant) or {}
    except Exception:
        infos = {}

    st.subheader("Mon compte")
    st.write(f"**E-mail :** {email_courant}")

    fin_premium = _date_ou_none(infos.get("premium_until"))
    if premium_actif(infos):
        if fin_premium:
            jours_restants = max(0, (fin_premium - datetime.now()).days)
            st.success(f"Premium jusqu'au {fin_premium.strftime('%d/%m/%Y')} ({jours_restants} jours restants)")
        else:
            st.success("Premium actif")
    elif trial_active():
        st.info(f"Essai Premium jusqu'au {st.session_state.trial_until.strftime('%d/%m/%Y à %H:%M')}")
    else:
        limite = reglage_int("gratuit_analyses_par_jour")
        try:
            faites = analyses_du_jour(email_courant)
        except Exception:
            faites = 0
        st.warning(f"Version gratuite : {min(faites, limite)}/{limite} analyses utilisées aujourd'hui")
        if fin_premium and fin_premium <= datetime.now():
            st.caption(f"Ton Premium a expiré le {fin_premium.strftime('%d/%m/%Y')}.")
    st.caption(
        f"Premium : {reglage_int('premium_prix_xaf')} XAF pour {reglage_int('premium_duree_jours')} jours, "
        "depuis la page « Abonnement »."
    )

    st.divider()
    st.subheader("Changer de mot de passe")
    with st.form("form_mot_de_passe", clear_on_submit=True):
        actuel = st.text_input("Mot de passe actuel", type="password")
        nouveau = st.text_input("Nouveau mot de passe", type="password")
        confirmation = st.text_input("Confirmer le nouveau mot de passe", type="password")
        if st.form_submit_button("Changer le mot de passe", type="primary"):
            if len(nouveau) < 6:
                st.error("Le nouveau mot de passe doit contenir au moins 6 caractères.")
            elif nouveau != confirmation:
                st.error("Les deux mots de passe ne correspondent pas.")
            elif not authenticate_user(email_courant, actuel):
                st.error("Mot de passe actuel incorrect.")
            else:
                try:
                    update_password(email_courant, nouveau)
                    st.success("Mot de passe modifié.")
                except Exception as e:
                    print(f"Erreur changement de mot de passe : {e}")
                    st.error("Impossible de changer le mot de passe. Réessaie.")

    st.divider()
    st.subheader("Sécurité")
    st.write("Tu restes connecté 30 jours sur chaque appareil. En cas de doute, déconnecte-les tous.")
    if st.button("Se déconnecter de tous les appareils", use_container_width=True):
        try:
            supprimer_toutes_les_sessions(email_courant)
        except Exception as e:
            print(f"Erreur suppression des sessions : {e}")
        # Cette session-ci obtiendra un nouveau jeton au prochain affichage
        st.session_state.pop("session_token", None)
        st.success("Tous les autres appareils ont été déconnectés.")

# ============================================================
# 🛠️ BACK-OFFICE (administrateurs uniquement)
# ============================================================
if menu == "🛠️ Administration" and st.session_state.get("is_admin"):
    st.title("Administration")
    onglet_reglages, onglet_users, onglet_paiements = st.tabs(["Réglages", "Utilisateurs", "Paiements"])

    with onglet_reglages:
        st.subheader("Abonnement et version gratuite")
        with st.form("form_reglages"):
            c1, c2 = st.columns(2)
            prix = c1.number_input("Prix du Premium (XAF)", min_value=0, step=100, value=reglage_int("premium_prix_xaf"))
            duree = c2.number_input("Durée du Premium (jours)", min_value=1, step=1, value=reglage_int("premium_duree_jours"))
            essai = c1.number_input("Essai gratuit à l'inscription (jours)", min_value=0, step=1, value=reglage_int("essai_jours"))
            analyses = c2.number_input("Analyses gratuites par jour", min_value=0, step=1, value=reglage_int("gratuit_analyses_par_jour"))
            assistant = st.checkbox("Assistant IA accessible en version gratuite", value=reglage_bool("gratuit_assistant_ia"))
            scanner = st.checkbox("Scanner accessible en version gratuite", value=reglage_bool("gratuit_scanner"))
            st.markdown("**Alertes automatiques sur téléphone**")
            alertes_auto = st.checkbox("Surveiller les marchés automatiquement (toutes les 15 min)", value=reglage_bool("alertes_auto"))
            alertes_gratuit = st.checkbox("Alertes automatiques aussi pour les comptes gratuits", value=reglage_bool("gratuit_alertes_auto"))
            if st.form_submit_button("Enregistrer les réglages", type="primary"):
                try:
                    sauver_reglages({
                        "premium_prix_xaf": int(prix), "premium_duree_jours": int(duree),
                        "essai_jours": int(essai), "gratuit_analyses_par_jour": int(analyses),
                        "gratuit_assistant_ia": "1" if assistant else "0",
                        "gratuit_scanner": "1" if scanner else "0",
                        "alertes_auto": "1" if alertes_auto else "0",
                        "gratuit_alertes_auto": "1" if alertes_gratuit else "0",
                    })
                    st.success("Réglages enregistrés. Ils s'appliquent immédiatement.")
                except Exception as e:
                    print(f"Erreur sauvegarde des réglages : {e}")
                    st.error("Impossible d'enregistrer les réglages.")

        try:
            dernier_passage = _lire_reglages_base().get("surveillance_dernier_passage")
        except Exception:
            dernier_passage = None
        if dernier_passage:
            st.caption(f"Dernière surveillance automatique : {dernier_passage}")
        else:
            st.caption("La surveillance automatique n'a pas encore tourné sur ce serveur (voir deploiement/surveillance-alertes.md).")

    with onglet_users:
        st.subheader("Utilisateurs")
        recherche = st.text_input("Rechercher un e-mail", key="admin_recherche").strip().lower()
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """SELECT email, premium, premium_until, trial_until, is_admin, created_at
                           FROM users WHERE email LIKE %s ORDER BY created_at DESC LIMIT 200""",
                        (f"%{recherche}%",)
                    )
                    utilisateurs = cur.fetchall()
        except Exception as e:
            print(f"Erreur liste utilisateurs : {e}")
            utilisateurs = []

        st.dataframe(pd.DataFrame([
            {"E-mail": u[0],
             "Premium": "Oui" if premium_actif({"premium": u[1], "premium_until": u[2]}) else "Non",
             "Premium jusqu'au": (u[2] or "")[:10], "Essai jusqu'au": (u[3] or "")[:10],
             "Admin": "Oui" if u[4] else "", "Inscrit le": (u[5] or "")[:10]}
            for u in utilisateurs
        ]), use_container_width=True, hide_index=True)

        if utilisateurs:
            st.markdown("**Modifier un compte**")
            cible = st.selectbox("Utilisateur", [u[0] for u in utilisateurs], key="admin_cible")
            a1, a2 = st.columns(2)
            jours = a1.number_input("Jours de Premium à offrir", min_value=1, step=1,
                                    value=reglage_int("premium_duree_jours"), key="admin_jours")
            if a1.button("Offrir du Premium", use_container_width=True):
                fin = prolonger_premium(cible, jours)
                st.success(f"Premium de {cible} prolongé jusqu'au {fin.strftime('%d/%m/%Y')}.")
            if a2.button("Retirer le Premium", use_container_width=True):
                retirer_premium(cible)
                st.success(f"Premium retiré pour {cible}.")
            if a1.button("Envoyer une notification de test", use_container_width=True):
                if not _firebase_app():
                    st.error("Firebase n'est pas configuré : ajoute [firebase_service_account] dans les secrets.")
                else:
                    envoyes = envoyer_push(cible, "PrediTrade AI", "Notification de test : tout fonctionne ✅")
                    if envoyes:
                        st.success(f"Notification envoyée sur {envoyes} appareil(s).")
                    else:
                        st.warning("Aucun appareil enregistré pour cet utilisateur (il doit se connecter depuis l'application Android).")
            est_cible_admin = next((bool(u[4]) for u in utilisateurs if u[0] == cible), False)
            if a2.button("Retirer les droits admin" if est_cible_admin else "Donner les droits admin", use_container_width=True):
                with get_db_connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute("UPDATE users SET is_admin = %s WHERE email = %s", (not est_cible_admin, cible))
                st.success("Droits mis à jour.")

    with onglet_paiements:
        st.subheader("Derniers paiements")
        try:
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """SELECT created_at, email, amount, status, reference
                           FROM payments ORDER BY created_at DESC LIMIT 100"""
                    )
                    paiements = cur.fetchall()
        except Exception:
            paiements = []
        if paiements:
            st.dataframe(pd.DataFrame(paiements, columns=["Date", "E-mail", "Montant (XAF)", "Statut", "Référence"]),
                         use_container_width=True, hide_index=True)
        else:
            st.info("Aucun paiement pour le moment.")

# Enregistrement des alertes et préférences modifiées pendant ce rendu
synchroniser_etat_utilisateur(st.session_state.get("user_email", ""))
