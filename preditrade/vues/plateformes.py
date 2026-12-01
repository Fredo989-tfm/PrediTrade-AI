"""Page « Plateformes » (connexion Binance)."""
import streamlit as st
import pandas as pd

from preditrade.plateformes import (
    BinanceErreur,
    _chiffreur_binance,
    binance_requete_signee,
    charger_connexion_plateforme,
    controler_permissions_binance,
    enregistrer_connexion_plateforme,
    portefeuille_binance_utilisateur,
    supprimer_connexion_plateforme,
)
from preditrade.reglages import _date_ou_none


def afficher():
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
