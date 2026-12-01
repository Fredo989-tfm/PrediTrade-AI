"""PrediTrade AI — point d'entrée Streamlit (streamlit run app.py).

Ce fichier assemble l'application : session, barre latérale, en-tête et choix de la page.
Les fonctions sont dans le paquet preditrade/ (un module par domaine) et chaque page
dans preditrade/vues/ (une fonction afficher() par page).
"""
import streamlit as st
import html
import extra_streamlit_components as stx
from datetime import datetime, timedelta

from preditrade.base_de_donnees import init_db
from preditrade.comptes import (
    SESSION_COOKIE,
    SESSION_DUREE_JOURS,
    actualiser_statut_premium,
    creer_session_persistante,
    restaurer_session,
    supprimer_session,
    trial_active,
)
from preditrade.config import APP_VERSION
from preditrade.donnees_utilisateur import (
    CAPITAL_DEMO_INITIAL,
    ETAT_PERSISTANT,
    charger_donnees_utilisateur,
    charger_etat_utilisateur,
    synchroniser_etat_utilisateur,
)
from preditrade.interface import (
    PAGE_ACCUEIL,
    TITRES_PAGES,
    aller_a,
    construire_navigation,
    logo_html,
)
from preditrade.notifications import (
    enregistrer_jeton_push,
    initialiser_notifications,
    supprimer_jeton_push,
)
from preditrade.paiements import verifier_paiements_en_attente
from preditrade.reglages import est_admin, reglage_int
from preditrade.style import CSS
from preditrade.vues import administration as vues_administration
from preditrade.vues import alertes as vues_alertes
from preditrade.vues import analyse_ia as vues_analyse_ia
from preditrade.vues import assistant as vues_assistant
from preditrade.vues import backtest as vues_backtest
from preditrade.vues import comparaison as vues_comparaison
from preditrade.vues import connexion as vues_connexion
from preditrade.vues import gestion_risque as vues_gestion_risque
from preditrade.vues import historique as vues_historique
from preditrade.vues import notifications as vues_notifications
from preditrade.vues import paiement as vues_paiement
from preditrade.vues import plateformes as vues_plateformes
from preditrade.vues import portefeuille as vues_portefeuille
from preditrade.vues import profil as vues_profil
from preditrade.vues import rapports as vues_rapports
from preditrade.vues import scanner as vues_scanner
from preditrade.vues import tableau_de_bord as vues_tableau_de_bord

cookie_manager = stx.CookieManager()


# --- PREDITRADE AI — THÈME DE L'INTERFACE ---
st.markdown(CSS, unsafe_allow_html=True)

init_db()

for k, v in [("logged_in", False),("is_premium", False),("user_email", ""),("cash", 10000.0),("history", []),("operations", []),("show_landing", True),("show_login", True),("trial_until", None),("portfolio", {})]:
    if k not in st.session_state: st.session_state[k] = v

initialiser_notifications()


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
    vues_connexion.afficher()  # se termine par st.stop()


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


# =========================================================
# PAGES — une page par module dans preditrade/vues/
# =========================================================
PAGES = {
    "📊 Tableau de bord": vues_tableau_de_bord.afficher,
    "🧠 Analyse IA Pro": vues_analyse_ia.afficher,
    "🔍 Scanner intelligent": vues_scanner.afficher,
    "⚖️ Comparaison": vues_comparaison.afficher,
    "💼 Portefeuille": vues_portefeuille.afficher,
    "🛡️ Gestion du risque": vues_gestion_risque.afficher,
    "📊 Backtest": vues_backtest.afficher,
    "📚 Historique": vues_historique.afficher,
    "🤖 Assistant IA": vues_assistant.afficher,
    "📄 Rapports": vues_rapports.afficher,
    "🔔 Alertes": vues_alertes.afficher,
    "🔔 Notifications": vues_notifications.afficher,
    "⚙️ Paiement": vues_paiement.afficher,
    "🔗 Connexions aux plateformes": vues_plateformes.afficher,
    "👤 Mon profil": vues_profil.afficher,
}

if menu == "🛠️ Administration":
    if st.session_state.get("is_admin"):
        vues_administration.afficher()
elif menu in PAGES:
    PAGES[menu]()


# Enregistrement des alertes et préférences modifiées pendant ce rendu
synchroniser_etat_utilisateur(st.session_state.get("user_email", ""))
