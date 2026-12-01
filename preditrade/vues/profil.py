"""Page « Mon profil »."""
import streamlit as st
from datetime import datetime

from preditrade.comptes import (
    authenticate_user,
    get_user,
    supprimer_toutes_les_sessions,
    trial_active,
    update_password,
)
from preditrade.reglages import _date_ou_none, analyses_du_jour, premium_actif, reglage_int


def afficher():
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
