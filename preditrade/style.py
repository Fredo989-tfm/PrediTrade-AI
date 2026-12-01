"""Feuille de style (thème « terminal sobre ») injectée au démarrage."""

CSS = """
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
/* Indicateur de chargement : barre animée + pastille pendant que la page se calcule
   (n'apparaît qu'après 0,4 s pour ne pas clignoter sur les actions rapides) */
.stApp[data-test-script-state="running"]::before {
    content: "";
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 3px;
    z-index: 1000001;
    opacity: 0;
    background: linear-gradient(90deg, transparent, #2DD4BF, transparent) no-repeat;
    background-size: 40% 100%;
    animation: pt-apparition 0.2s ease 0.4s forwards, pt-barre-chargement 1.1s linear infinite;
}
.stApp[data-test-script-state="running"]::after {
    content: "Chargement…";
    position: fixed;
    top: 14px;
    left: 50%;
    transform: translateX(-50%);
    z-index: 1000001;
    opacity: 0;
    padding: 6px 14px 6px 32px;
    border-radius: 999px;
    border: 1px solid #1F2A36;
    background: #111922 radial-gradient(circle at 16px 50%, #2DD4BF 0 4px, transparent 5px);
    color: #E6EDF3;
    font-size: 13px;
    font-weight: 500;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
    animation: pt-apparition 0.2s ease 0.4s forwards;
}
@keyframes pt-apparition {
    from { opacity: 0; }
    to { opacity: 1; }
}
@keyframes pt-barre-chargement {
    from { background-position: -40% 0; }
    to { background-position: 140% 0; }
}
</style>
"""
