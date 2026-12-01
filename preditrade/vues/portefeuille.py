"""Page « Portefeuille » (compte démo)."""
import streamlit as st
import pandas as pd
from datetime import datetime

from preditrade.config import ASSETS
from preditrade.donnees_utilisateur import (
    CAPITAL_DEMO_INITIAL,
    _normaliser_portefeuille,
    reinitialiser_compte_demo,
    sauvegarder_compte_demo,
)
from preditrade.interface import _usd
from preditrade.marche import charger_donnees


def afficher():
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
