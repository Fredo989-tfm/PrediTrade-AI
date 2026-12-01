"""Page « Radar & alertes », vue Radar."""
import streamlit as st
import pandas as pd

from preditrade.analyse import (
    generer_plan_trade,
    indicateurs,
    prediscore,
    selectionner_approche,
    selectionner_technique,
)
from preditrade.config import ASSETS
from preditrade.interface import _usd
from preditrade.marche import charger_donnees
from preditrade.notifications import niveau_urgence_alerte


def afficher():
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
