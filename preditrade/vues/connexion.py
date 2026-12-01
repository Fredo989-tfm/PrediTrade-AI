"""Écran de connexion / inscription / mot de passe oublié."""
import streamlit as st
import hashlib
from datetime import datetime, timedelta
import hmac

from preditrade.comptes import (
    authenticate_user,
    create_user,
    demarrer_verification,
    demarrer_verification_factice,
    get_user,
    update_password,
)
from preditrade.interface import logo_html
from preditrade.reglages import reglage_int


def afficher():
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
