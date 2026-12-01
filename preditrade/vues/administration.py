"""Page « Administration » (réservée aux administrateurs)."""
import streamlit as st
import pandas as pd

from preditrade.base_de_donnees import get_db_connection
from preditrade.notifications import _firebase_app, envoyer_push
from preditrade.reglages import (
    _lire_reglages_base,
    premium_actif,
    prolonger_premium,
    reglage_bool,
    reglage_int,
    retirer_premium,
    sauver_reglages,
)


def afficher():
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
