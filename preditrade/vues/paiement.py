"""Page « Abonnement » (paiement CamPay)."""
import streamlit as st
import time

from preditrade.comptes import trial_active
from preditrade.paiements import (
    CAMPAY_OK,
    campay,
    enregistrer_paiement,
    paiements_en_attente,
    verifier_paiement,
    verifier_paiements_en_attente,
)
from preditrade.reglages import reglage_int


def afficher():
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
