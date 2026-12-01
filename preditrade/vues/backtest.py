"""Page « Backtest »."""
import streamlit as st

from preditrade.backtest import backtester_strategie
from preditrade.config import ASSETS
from preditrade.interface import _usd
from preditrade.marche import charger_donnees


def afficher():
    st.title("Backtest PrediTrade AI")
    st.write("Testez les performances de PrediTrade AI sur les données historiques.")

    # --------------------------------------------------------
    # PARAMÈTRES
    # --------------------------------------------------------

    col1, col2, col3 = st.columns(3)

    with col1:
        type_actif_bt = st.selectbox(
            "Type d'actif",
            list(ASSETS.keys()),
            key="bt_type_actif"
        )

    with col2:
        actif_bt = st.selectbox(
            "Actif",
            ASSETS[type_actif_bt],
            key="bt_actif"
        )

    with col3:
        capital_bt = st.number_input(
            "Capital initial",
            min_value=100.0,
            value=10000.0,
            step=500.0,
            key="bt_capital"
        )

    col4, col5, col6 = st.columns(3)

    with col4:
        risque_bt = st.number_input(
            "Risque par trade (%)",
            min_value=0.1,
            max_value=10.0,
            value=1.0,
            step=0.1,
            key="bt_risque"
        )

    with col5:
        frais_bt = st.number_input(
            "Frais (bps)",
            min_value=0.0,
            value=5.0,
            step=1.0,
            key="bt_frais"
        )

    with col6:
        slippage_bt = st.number_input(
            "Slippage (bps)",
            min_value=0.0,
            value=2.0,
            step=1.0,
            key="bt_slippage"
        )

    st.divider()

    # --------------------------------------------------------
    # BOUTON
    # --------------------------------------------------------

    if st.button(
        "LANCER LE BACKTEST",
        type="primary",
        use_container_width=True
    ):

        try:

            with st.spinner(
                f"Analyse historique de {actif_bt}..."
            ):

                df_bt = charger_donnees(
                    actif_bt,
                    type_actif_bt
                )

                # --------------------------------------------
                # DONNÉES
                # --------------------------------------------

                if df_bt.empty:
                  st.error("Aucune donnée historique disponible.")
                  st.warning(
                    "Le téléchargement des données a échoué. "
                    "Vérifiez la connexion aux sources Binance/Yahoo."
                  )
                  st.write("Actif sélectionné :", actif_bt) 
                  st.write("Type d'actif :", type_actif_bt)
                  st.stop()

                elif len(df_bt) < 220:

                    st.warning(
                        f"Données insuffisantes : "
                        f"{len(df_bt)} bougies disponibles. "
                        f"Le moteur nécessite au moins 220 bougies."
                    )

                else:

                    # ----------------------------------------
                    # BACKTEST
                    # ----------------------------------------

                    resultat_bt = backtester_strategie(
                        df_bt,
                        capital_initial=capital_bt,
                        risque_par_trade=risque_bt / 100,
                        frais_bps=frais_bt,
                        slippage_bps=slippage_bt,
                        max_bougies_trade=50
                    )

                    # ----------------------------------------
                    # STATUT
                    # ----------------------------------------

                    if resultat_bt.get("statut") != "OK":

                        st.warning(
                            resultat_bt.get(
                                "message",
                                "Le backtest n'a produit aucun résultat."
                            )
                        )

                    else:

                        st.success(
                            "Backtest terminé."
                        )

                        # ====================================
                        # RÉSULTATS PRINCIPAUX
                        # ====================================

                        st.subheader("Résultats")

                        capital_final = float(
                            resultat_bt["capital_final"]
                        )

                        profit_total = float(
                            resultat_bt["profit_total"]
                        )

                        rendement = float(
                            resultat_bt["rendement"]
                        )

                        nb_trades = int(
                            resultat_bt["nb_trades"]
                        )

                        winrate = float(
                            resultat_bt["winrate"]
                        )

                        profit_factor = resultat_bt[
                            "profit_factor"
                        ]

                        max_drawdown = float(
                            resultat_bt["max_drawdown"]
                        )

                        score_robustesse = int(
                            resultat_bt["score_robustesse"]
                        )

                        # ------------------------------------
                        # LIGNE 1
                        # ------------------------------------

                        a, b, c, d = st.columns(4)

                        a.metric(
                            "Capital final",
                            f"{_usd(capital_final, 2)}"
                        )

                        b.metric(
                            "Profit",
                            f"{_usd(profit_total, 2)}"
                        )

                        c.metric(
                            "Rendement",
                            f"{rendement:+.2f}%"
                        )

                        d.metric(
                            "Trades",
                            nb_trades
                        )

                        # ------------------------------------
                        # LIGNE 2
                        # ------------------------------------

                        e, f, g, h = st.columns(4)

                        e.metric(
                            "Winrate",
                            f"{winrate:.1f}%"
                        )

                        if profit_factor == float("inf"):
                            pf_text = "∞"
                        else:
                            pf_text = f"{float(profit_factor):.2f}"

                        f.metric(
                            "Profit Factor",
                            pf_text
                        )

                        g.metric(
                            "Drawdown max",
                            f"{max_drawdown:.2f}%"
                        )

                        h.metric(
                            "Robustesse",
                            f"{score_robustesse}/100"
                        )

                        # ====================================
                        # COURBE D'ÉQUITÉ
                        # ====================================

                        st.subheader(
                            "Courbe d'équité"
                        )

                        equity_df = resultat_bt.get(
                            "equity_curve"
                        )

                        if (
                            equity_df is not None
                            and not equity_df.empty
                            and "capital" in equity_df.columns
                        ):

                            st.line_chart(
                                equity_df["capital"],
                                use_container_width=True
                            )

                        else:

                            trades_temp = resultat_bt.get(
                                "trades"
                            )

                            if (
                                trades_temp is not None
                                and not trades_temp.empty
                            ):

                                courbe = trades_temp[
                                    ["date_sortie", "capital"]
                                ].copy()

                                courbe = courbe.dropna(
                                    subset=["date_sortie"]
                                )

                                if not courbe.empty:

                                    courbe = courbe.set_index(
                                        "date_sortie"
                                    )

                                    st.line_chart(
                                        courbe["capital"],
                                        use_container_width=True
                                    )

                                else:

                                    st.info(
                                        "Courbe d'équité indisponible."
                                    )

                            else:

                                st.info(
                                    "Courbe d'équité indisponible."
                                )

                        # ====================================
                        # STATISTIQUES
                        # ====================================

                        st.subheader(
                            "Statistiques détaillées"
                        )

                        x1, x2, x3, x4 = st.columns(4)

                        x1.metric(
                            "Gagnants",
                            resultat_bt["gagnants"]
                        )

                        x2.metric(
                            "Perdants",
                            resultat_bt["perdants"]
                        )

                        x3.metric(
                            "Meilleur trade",
                            f"{_usd(resultat_bt['meilleur_trade'], 2)}"
                        )

                        x4.metric(
                            "Pire trade",
                            f"{_usd(resultat_bt['pire_trade'], 2)}"
                        )

                        x5, x6, x7, x8 = st.columns(4)

                        x5.metric(
                            "Expectancy",
                            f"{resultat_bt['expectancy_R']:.2f} R"
                        )

                        x6.metric(
                            "Sharpe",
                            f"{resultat_bt['sharpe']:.2f}"
                        )

                        x7.metric(
                            "Meilleure série",
                            resultat_bt[
                                "meilleure_serie_gains"
                            ]
                        )

                        x8.metric(
                            "Pire série",
                            resultat_bt[
                                "pire_serie_pertes"
                            ]
                        )

                        # ====================================
                        # STRATÉGIES
                        # ====================================

                        stats_strategies = resultat_bt.get(
                            "statistiques_strategies"
                        )

                        if (
                            stats_strategies is not None
                            and not stats_strategies.empty
                        ):

                            st.subheader(
                                "Performance par stratégie"
                            )

                            st.dataframe(
                                stats_strategies,
                                use_container_width=True,
                                hide_index=True
                            )

                        # ====================================
                        # SIGNAUX
                        # ====================================

                        stats_signaux = resultat_bt.get(
                            "statistiques_signaux"
                        )

                        if (
                            stats_signaux is not None
                            and not stats_signaux.empty
                        ):

                            st.subheader(
                                "Performance par signal"
                            )

                            st.dataframe(
                                stats_signaux,
                                use_container_width=True,
                                hide_index=True
                            )

                        # ====================================
                        # BIAIS
                        # ====================================

                        stats_biais = resultat_bt.get(
                            "statistiques_biais"
                        )

                        if (
                            stats_biais is not None
                            and not stats_biais.empty
                        ):

                            st.subheader(
                                "Performance par biais"
                            )

                            st.dataframe(
                                stats_biais,
                                use_container_width=True,
                                hide_index=True
                            )

                        # ====================================
                        # HISTORIQUE
                        # ====================================

                        trades_bt = resultat_bt.get(
                            "trades"
                        )

                        if (
                            trades_bt is not None
                            and not trades_bt.empty
                        ):

                            st.subheader(
                                "Historique des trades"
                            )

                            st.dataframe(
                                trades_bt,
                                use_container_width=True,
                                hide_index=True
                            )

                        else:

                            st.info(
                                "Aucun trade enregistré."
                            )

        except Exception as erreur:

            st.error(
                "Une erreur est survenue pendant le backtest."
            )

            st.exception(erreur)
