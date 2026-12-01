"""Mise en forme commune : montants, logo, navigation, verdict."""
import streamlit as st
import html
import re

from preditrade.config import FICHIER_LOGO


def _usd(valeur, decimales=2, signe=False):
    """Montant au format français : 10 000,00 $"""
    try:
        valeur = float(valeur)
    except (TypeError, ValueError):
        return "—"
    texte = f"{valeur:+,.{decimales}f}" if signe else f"{valeur:,.{decimales}f}"
    return texte.replace(",", " ").replace(".", ",") + " $"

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
