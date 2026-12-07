"""Page « Tableau de bord »."""
import streamlit as st
import pandas as pd
import html
import re
import plotly.graph_objects as go

from preditrade.analyse import expliquer_score, indicateurs, prediscore
from preditrade.config import ASSETS, AVERTISSEMENT_LEGAL
from preditrade.donnees_utilisateur import CAPITAL_DEMO_INITIAL, _normaliser_portefeuille
from preditrade.interface import aller_a
from preditrade.marche import charger_donnees
from preditrade.plateformes import (
    BinanceErreur,
    _chiffreur_binance,
    portefeuille_binance_utilisateur,
)


def afficher():
    st.title("Tableau de bord")

    mode_demo = st.session_state.get("mode_demo", True)
    mode_expert = st.session_state.get("niveau_affichage") == "Expert"
    historique = st.session_state.get("history", [])
    notifications_tdb = st.session_state.get("notifications", [])

    if mode_demo:
        st.markdown(
            '<div class="pt-banner pt-banner-demo">Compte démo : les montants sont virtuels '
            f'(capital de départ {CAPITAL_DEMO_INITIAL:,.0f} USD).</div>'.replace(",", " "),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="pt-banner pt-banner-real">Mode réel : connectez une plateforme dans '
            '« Plateformes » pour afficher votre solde. Aucun montant fictif n\'est présenté '
            'comme un solde réel.</div>',
            unsafe_allow_html=True,
        )

    # ---------------------------------------------------------
    # INDICATEURS CLÉS
    # ---------------------------------------------------------
    def _fmt_usd(valeur, signe=False):
        texte = f"{valeur:+,.2f}" if signe else f"{valeur:,.2f}"
        return texte.replace(",", " ").replace(".", ",") + " $"

    def _kpi(libelle, valeur, sous_titre="", classe_valeur="", classe_sous=""):
        return (
            f'<div class="pt-card"><div class="pt-kpi-label">{libelle}</div>'
            f'<div class="pt-kpi-value {classe_valeur}">{valeur}</div>'
            f'<div class="pt-kpi-sub {classe_sous}">{sous_titre}</div></div>'
        )

    portefeuille_tdb = _normaliser_portefeuille(st.session_state.get("portfolio", {}))
    valeur_positions_tdb = 0.0
    for _nom, _pos in portefeuille_tdb.items():
        _prix = None
        _cat = _pos.get("cat") or next((c for c, a in ASSETS.items() if _nom in a), None)
        if _cat and _nom in ASSETS.get(_cat, {}):
            try:
                _df = charger_donnees(ASSETS[_cat][_nom], _cat)
                if _df is not None and not _df.empty:
                    _prix = float(_df["Close"].iloc[-1])
            except Exception:
                _prix = None
        valeur_positions_tdb += (_prix or _pos["pru"]) * _pos["qty"]

    total_tdb = float(st.session_state.get("cash", CAPITAL_DEMO_INITIAL)) + valeur_positions_tdb
    perf_tdb = total_tdb - CAPITAL_DEMO_INITIAL
    perf_pct_tdb = perf_tdb / CAPITAL_DEMO_INITIAL * 100
    non_lues_tdb = sum(1 for n in notifications_tdb if not n.get("lu"))
    urgentes_tdb = sum(
        1 for n in notifications_tdb
        if not n.get("lu") and "URGENTE" in str(n.get("niveau", ""))
    )

    solde_reel_tdb, erreur_reel_tdb = None, None
    if not mode_demo and _chiffreur_binance() is not None:
        try:
            solde_reel_tdb = portefeuille_binance_utilisateur(st.session_state.get("user_email", ""))
        except BinanceErreur as e:
            erreur_reel_tdb = "Binance : voir la page Plateformes"
            print(f"Erreur solde Binance (tableau de bord) : {e}")
        except Exception as e:
            erreur_reel_tdb = "Binance ne répond pas"
            print(f"Erreur solde Binance (tableau de bord) : {e}")

    with st.container(key="pt_kpis"):
        k1, k2, k3, k4 = st.columns(4)
        with k1:
            if mode_demo:
                st.markdown(_kpi(
                    "Valeur du compte démo", _fmt_usd(total_tdb),
                    f"{perf_pct_tdb:+.2f} % depuis le départ".replace(".", ","),
                    classe_sous="pt-up" if perf_tdb >= 0 else "pt-down",
                ), unsafe_allow_html=True)
            elif solde_reel_tdb is not None:
                st.markdown(_kpi(
                    "Solde réel Binance", _fmt_usd(solde_reel_tdb["total_usd"]),
                    f"{len(solde_reel_tdb['lignes'])} actif(s) · compte Spot",
                ), unsafe_allow_html=True)
            else:
                st.markdown(_kpi("Solde réel", "—", erreur_reel_tdb or "Aucune plateforme connectée"),
                            unsafe_allow_html=True)
        with k2:
            if mode_demo:
                st.markdown(_kpi(
                    "Résultat global", _fmt_usd(perf_tdb, signe=True),
                    f"{len(portefeuille_tdb)} position(s) ouverte(s)",
                    classe_valeur="pt-up" if perf_tdb >= 0 else "pt-down",
                ), unsafe_allow_html=True)
            else:
                st.markdown(_kpi(
                    "Résultat", "—",
                    "Non calculé pour un compte réel" if solde_reel_tdb is not None else "Disponible après connexion",
                ), unsafe_allow_html=True)
        with k3:
            st.markdown(_kpi(
                "Analyses réalisées", str(len(historique)),
                "Illimitées avec Premium" if not st.session_state.get("is_premium") else "Compte Premium",
            ), unsafe_allow_html=True)
        with k4:
            st.markdown(_kpi(
                "Alertes non lues", str(non_lues_tdb),
                f"{urgentes_tdb} urgente(s) à consulter" if urgentes_tdb else "Rien d'urgent",
                classe_sous="pt-warn" if urgentes_tdb else "",
            ), unsafe_allow_html=True)

    st.write("")

    # ---------------------------------------------------------
    # MARCHÉ + PREDISCORE
    # ---------------------------------------------------------
    col_graph, col_score = st.columns([2, 1])

    with col_graph:
        with st.container(border=True):
            s1, s2, s3 = st.columns([1.2, 1.6, 1.8], vertical_alignment="bottom")
            with s1:
                cat_tdb = st.selectbox("Marché", list(ASSETS.keys()), key="tdb_categorie")
            with s2:
                actif_tdb = st.selectbox("Actif", list(ASSETS[cat_tdb].keys()), key="tdb_actif")
            with s3:
                unite_tdb = st.segmented_control(
                    "Unité de temps", ["15m", "1h", "4h", "1d"],
                    default="4h", key="tdb_unite",
                ) or "4h"

            df_tdb = None
            try:
                df_tdb = charger_donnees(ASSETS[cat_tdb][actif_tdb], cat_tdb, unite_tdb)
            except Exception as e:
                print(f"Erreur chargement tableau de bord : {e}")

            ind_tdb = None
            if df_tdb is not None and not df_tdb.empty and len(df_tdb) > 30:
                ind_tdb = indicateurs(df_tdb)
                prix_tdb = float(df_tdb["Close"].iloc[-1])
                ref_tdb = float(df_tdb["Close"].iloc[-25]) if len(df_tdb) > 25 else float(df_tdb["Close"].iloc[0])
                var_tdb = (prix_tdb / ref_tdb - 1) * 100 if ref_tdb else 0.0
                decimales = 2 if prix_tdb >= 100 else 4
                prix_txt = f"{prix_tdb:,.{decimales}f}".replace(",", " ").replace(".", ",")
                classe_var = "pt-up" if var_tdb >= 0 else "pt-down"
                var_txt = f"{var_tdb:+.2f}".replace(".", ",")
                st.markdown(
                    f'<div style="display:flex;align-items:baseline;gap:10px;margin-top:4px">'
                    f'<span class="pt-mono" style="font-size:24px;font-weight:600;color:#E6EDF3">{prix_txt}</span>'
                    f'<span class="{classe_var}" style="font-size:13px;font-weight:600">'
                    f'{var_txt} % sur 24 bougies</span></div>',
                    unsafe_allow_html=True,
                )

                vue = df_tdb.tail(120)
                x_vals = vue.index if not isinstance(vue.index, pd.RangeIndex) else list(range(len(vue)))
                fig_tdb = go.Figure()
                fig_tdb.add_trace(go.Scatter(
                    x=x_vals, y=vue["Close"], mode="lines", name="Prix",
                    line=dict(color="#2DD4BF", width=2),
                    fill="tozeroy", fillcolor="rgba(45,212,191,0.08)",
                ))
                if mode_expert:
                    fig_tdb.add_trace(go.Scatter(
                        x=x_vals, y=ind_tdb["ema20"].tail(120), mode="lines", name="EMA 20",
                        line=dict(color="#FBBF24", width=1.2),
                    ))
                    fig_tdb.add_trace(go.Scatter(
                        x=x_vals, y=ind_tdb["ema50"].tail(120), mode="lines", name="EMA 50",
                        line=dict(color="#A78BFA", width=1.2),
                    ))
                y_min, y_max = float(vue["Close"].min()), float(vue["Close"].max())
                marge = (y_max - y_min) * 0.08 or y_max * 0.01
                fig_tdb.update_layout(
                    height=300, margin=dict(l=0, r=0, t=10, b=0),
                    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#8D9AA8", size=11),
                    showlegend=mode_expert,
                    legend=dict(orientation="h", y=1.08, x=0),
                    xaxis=dict(showgrid=False, zeroline=False),
                    yaxis=dict(gridcolor="#1F2A36", zeroline=False, range=[y_min - marge, y_max + marge], side="right"),
                    hovermode="x unified",
                )
                st.plotly_chart(fig_tdb, use_container_width=True, config={"displayModeBar": False})

                if mode_expert:
                    rsi_v = float(ind_tdb["rsi"].iloc[-1])
                    macd_haussier = float(ind_tdb["macd"].iloc[-1]) > float(ind_tdb["signal"].iloc[-1])
                    vol_v = float(ind_tdb["volatility"].iloc[-1])
                    st.markdown(
                        f'<div style="display:flex;flex-wrap:wrap;gap:18px;font-size:12px;color:#8D9AA8">'
                        f'<span>RSI 14 <b class="pt-mono" style="color:#E6EDF3">{rsi_v:.1f}</b></span>'
                        f'<span>MACD <b class="{"pt-up" if macd_haussier else "pt-down"}">'
                        f'{"haussier" if macd_haussier else "baissier"}</b></span>'
                        f'<span>Volatilité <b class="pt-mono" style="color:#E6EDF3">{vol_v:.2f} %</b></span>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
            else:
                st.info("Données de marché indisponibles pour cet actif pour le moment.")

    with col_score:
        with st.container(border=True):
            st.markdown("#### PrediScore")
            if ind_tdb is not None:
                score_tdb, signal_tdb, conf_tdb = prediscore(ind_tdb)
                signal_txt = re.sub(r"^[^\wÀ-ÿ]+", "", str(signal_tdb)).strip().capitalize()
                if score_tdb >= 60:
                    couleur_tdb = "#34D399"
                elif score_tdb <= 40:
                    couleur_tdb = "#F87171"
                else:
                    couleur_tdb = "#FBBF24"
                st.markdown(
                    f'<div class="pt-score">'
                    f'<div class="pt-ring" style="background:conic-gradient({couleur_tdb} {score_tdb * 3.6:.0f}deg, #1F2A36 0)">'
                    f'<div>{int(score_tdb)}</div></div>'
                    f'<div><div class="pt-signal" style="color:{couleur_tdb}">{html.escape(signal_txt)}</div>'
                    f'<div class="pt-kpi-sub">Confiance {html.escape(str(conf_tdb)).lower()}</div></div></div>',
                    unsafe_allow_html=True,
                )

                facteurs = expliquer_score(ind_tdb)
                if mode_expert:
                    lignes_f = "".join(
                        f'<li><span>{html.escape(nom)} · {html.escape(detail)}</span>'
                        f'<span class="{"pt-down" if icone == "🔴" else "pt-warn" if icone == "⚠️" else "pt-up"}">'
                        f'{html.escape(verdict)}</span></li>'
                        for icone, nom, detail, verdict in facteurs
                    )
                    st.markdown(f'<ul class="pt-factors">{lignes_f}</ul>', unsafe_allow_html=True)
                else:
                    positifs = sum(1 for f in facteurs if f[0] in ("✅", "🟢"))
                    negatifs = sum(1 for f in facteurs if f[0] == "🔴")
                    if positifs > negatifs + 1:
                        resume = "La majorité des indicateurs sont favorables à une hausse."
                    elif negatifs > positifs + 1:
                        resume = "La majorité des indicateurs signalent une baisse."
                    else:
                        resume = "Les indicateurs sont partagés : mieux vaut attendre un signal plus net."
                    st.markdown(
                        f'<p style="font-size:13px;line-height:1.55;margin:12px 0 0">{resume} '
                        f'{positifs} indicateur(s) positif(s), {negatifs} négatif(s) sur {len(facteurs)}.</p>',
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown('<div class="pt-empty">Choisissez un actif disponible pour calculer le score.</div>',
                            unsafe_allow_html=True)

            st.button(
                "Voir l'analyse complète",
                type="primary",
                use_container_width=True,
                key="tdb_vers_analyse",
                on_click=aller_a,
                args=("🧠 Analyse IA Pro",),
            )

    st.write("")

    # ---------------------------------------------------------
    # DERNIÈRES ANALYSES + DERNIÈRES ALERTES
    # ---------------------------------------------------------
    col_analyses, col_alertes = st.columns([2, 1])

    with col_analyses:
        with st.container(border=True):
            st.markdown("#### Dernières analyses")
            if historique:
                lignes = []
                for analyse in reversed(historique[-6:]):
                    lignes.append({
                        "Actif": analyse.get("actif", analyse.get("symbole", analyse.get("asset", "—"))),
                        "Signal": re.sub(r"^[^\wÀ-ÿ]+", "", str(analyse.get("signal", "—"))).strip(),
                        "Score": analyse.get("confiance", analyse.get("score", "—")),
                        "Date": analyse.get("date", ""),
                    })
                st.dataframe(pd.DataFrame(lignes), use_container_width=True, hide_index=True)
            else:
                st.markdown(
                    '<div class="pt-empty">Aucune analyse pour le moment. '
                    'Lancez-en une depuis « Analyse IA ».</div>',
                    unsafe_allow_html=True,
                )
            st.button("Ouvrir le scanner", icon=":material/radar:", key="tdb_vers_scanner",
                      on_click=aller_a, args=("🔍 Scanner intelligent",))

    with col_alertes:
        with st.container(border=True):
            st.markdown("#### Dernières alertes")
            if notifications_tdb:
                blocs = []
                for n in reversed(notifications_tdb[-4:]):
                    niveau = str(n.get("niveau", ""))
                    couleur = "#FBBF24" if "URGENTE" in niveau else "#2DD4BF" if "IMPORTANTE" in niveau else "#5B6B7C"
                    actif = n.get("actif", "")
                    signal_nettoye = re.sub(r"^[^\wÀ-ÿ]+", "", str(n.get("signal", ""))).strip()
                    titre = f'{actif} : {signal_nettoye}'
                    meta = f'PrediScore {n.get("score", "—")} · {str(n.get("date", ""))[:16]}'
                    blocs.append(
                        f'<div class="pt-alert"><span class="pt-dot" style="background:{couleur}"></span>'
                        f'<div><div class="pt-alert-title">{html.escape(titre)}</div>'
                        f'<div class="pt-alert-meta">{html.escape(meta)}</div></div></div>'
                    )
                st.markdown("".join(blocs), unsafe_allow_html=True)
            else:
                st.markdown('<div class="pt-empty">Aucune alerte pour le moment.</div>',
                            unsafe_allow_html=True)
            st.button("Radar & alertes", icon=":material/notifications:", key="tdb_vers_alertes",
                      on_click=aller_a, args=("🔔 Alertes",))

    st.caption(AVERTISSEMENT_LEGAL)
