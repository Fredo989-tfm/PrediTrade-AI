"""Page « Analyse IA »."""
import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime
import plotly.graph_objects as go

from preditrade.analyse import (
    analyser_multi_timeframe,
    calculer_risque_trade,
    evaluer_qualite_setup,
    expliquer_score,
    generer_plan_trade,
    indicateurs,
    prediscore,
    selectionner_approche,
    selectionner_technique,
)
from preditrade.baleines import detecter_baleines
from preditrade.config import ASSETS
from preditrade.donnees_utilisateur import enregistrer_analyse
from preditrade.interface import _usd, afficher_verdict, section_detaillee
from preditrade.marche import charger_donnees
from preditrade.reglages import analyses_du_jour, reglage_int

def afficher():
    # MODE TEST = True -> limite 3/jour désactivée, tu peux tester illimité
    # MODE TEST = False -> limite 3/jour + Premium réactivés
    MODE_TEST = True

    st.title("Analyse IA Pro")
    cat = st.selectbox(
        "Catégorie",
        list(ASSETS.keys()),
        key="ia_cat"
    )

    name = st.selectbox(
        "Actif",
        list(ASSETS[cat].keys()),
        key="ia_asset"
    )
    _limite_gratuite = 3
    try:
        _limite_gratuite = reglage_int("gratuit_analyses_par_jour")
    except Exception:
        pass

    try:
        _deja_faites = analyses_du_jour(
            st.session_state.get("user_email", "")
        )
        _deja_faites = int(_deja_faites or 0)
    except Exception:
        _deja_faites = 0

    if not MODE_TEST:
        st.caption(
            f"Version gratuite : "
            f"{min(_deja_faites, _limite_gratuite)}/"
            f"{_limite_gratuite} analyses utilisées aujourd'hui."
        )
        if st.button(
        "Lancer l'analyse",
        type="primary",
        use_container_width=True,
        key="lancer_analysis"
        ):
            if not MODE_TEST and _limite_gratuite is not None and _deja_faites >= _limite_gratuite:
                st.warning(
                    f"Tu as utilisé tes {_limite_gratuite} analyses gratuites du jour. "
                    "Reviens demain ou passe Premium pour des analyses illimitées."
                )
                st.stop()
            with st.spinner("PrediTrade AI analyse..."):
                # ============================================================
                # ANALYSE PRINCIPALE
                # ============================================================
                df = charger_donnees(
                    ASSETS[cat][name],
                    cat
                )
                if df.empty:
                    st.error(
                        f"Impossible de récupérer les données pour {name}"
                    )
                    st.stop()
                    ind = indicateurs(df)
            # ============================================================
            # 📐 RECONNAISSANCE DES PATTERNS GRAPHIQUES — ÉTAPE 5
            # ===========================================================

            def detecter_patterns_graphiques(df_pattern):
                """
                Détecte plusieurs configurations graphiques à partir des
                dernières bougies disponibles.
                
                Module autonome :
                - ne remplace pas le PrediScore
                - ne remplace pas le Multi-Timeframe
                - sert de confluence technique
                """

                resultats = []

                if df_pattern is None or df_pattern.empty or len(df_pattern) < 60:
                    return {
                        "patterns": [],
                        "principal": None,
                        "confiance_globale": 0
                    }

                data = df_pattern.copy()

                # Compatibilité avec les noms de colonnes
                cols = {
                    str(c).lower(): c
                    for c in data.column
                }

                if not all(
                    k in cols
                    for k in ["open", "high", "low", "close"]
                ):
                    return {
                        "patterns": [],
                        "principal": None,
                        "confiance_globale": 0
                    }

                close = pd.to_numeric(
                    data[cols["close"]],
                    errors="coerce"
                )

                high = pd.to_numeric(
                    data[cols["high"]],
                    errors="coerce"
                )

                low = pd.to_numeric(
                    data[cols["low"]],
                    errors="coerce"
                )

                work = pd.DataFrame({
                    "close": close,
                    "high": high,
                    "low": low
                }).dropna()

                if len(work) < 60:
                    return {
                        "patterns": [],
                        "principal": None,
                        "confiance_globale": 0
                    }

                # --------------------------------------------------------
                # STRUCTURE RÉCENTE
                # --------------------------------------------------------

                w = work.tail(
                    min(180, len(work))
                ).reset_index(drop=True)

                c = w["close"].to_numpy(dtype=float)
                h = w["high"].to_numpy(dtype=float)
                l = w["low"].to_numpy(dtype=float)

                prix = float(c[-1])

                # --------------------------------------------------------
                # FONCTION UTILITAIRE
                # --------------------------------------------------------

                def pct_distance(a, b):
                    base = max(abs(float(b)), 1e-12)
                    return (
                        abs(float(a) - float(b))
                        / base
                        * 100.0
                    )

                def ajouter(
                    nom,
                    direction,
                    confiance,
                    description,
                    confirmation,
                    invalidation
                ):

                    confiance = int(
                        max(
                            0,
                            min(
                                100,
                                round(confiance)
                            )
                        )
                    )

                    resultats.append({
                        "pattern": nom,
                        "direction": direction,
                        "confiance": confiance,
                        "description": description,
                        "confirmation": float(
                            confirmation
                        ),
                        "invalidation": float(
                            invalidation
                        )
                    })

                # ========================================================
                # PIVOTS
                # ========================================================

                look = 3

                pivots_high = []
                pivots_low = []

                for i in range(
                    look,
                    len(w) - look
                ):

                    if h[i] >= np.max(
                        h[i-look:i+look+1]
                    ):
                        pivots_high.append(
                            (i, h[i])
                        )

                    if l[i] <= np.min(
                        l[i-look:i+look+1]
                    ):
                        pivots_low.append(
                            (i, l[i])
                        )

                # ========================================================
                # 1️⃣ DOUBLE BOTTOM
                # ========================================================

                if (
                    len(pivots_low) >= 2
                    and len(pivots_high) >= 1
                ):

                    p1, v1 = pivots_low[-2]
                    p2, v2 = pivots_low[-1]

                    if p2 > p1 + 5:

                        tol = pct_distance(
                            v1,
                            v2
                        )

                        entre_deux = h[p1:p2+1]

                        neckline = (
                            float(
                                np.max(
                                    entre_deux
                                )
                            )
                            if len(entre_deux)
                            else max(v1, v2)
                        )

                        distance_recent = (
                            len(w) - 1
                        ) - p2

                        if (
                            tol <= 3.5
                            and distance_recent <= 45
                            and neckline > max(v1, v2)
                        ):

                            conf = 68

                            if prix >= neckline:
                                conf += 12

                            elif pct_distance(
                                prix,
                                neckline
                            ) <= 2.0:
                                conf += 7

                            ajouter(
                                "Double Bottom",
                                "Haussier",
                                conf,
                                "Deux creux proches avec une zone de résistance commune.",
                                neckline,
                                min(v1, v2)
                            )

                # ========================================================
                # 2️⃣ DOUBLE TOP
                # ========================================================

                if (
                    len(pivots_high) >= 2
                    and len(pivots_low) >= 1
                ):

                    p1, v1 = pivots_high[-2]
                    p2, v2 = pivots_high[-1]

                    if p2 > p1 + 5:

                        tol = pct_distance(
                            v1,
                            v2
                        )

                        entre_deux = l[p1:p2+1]

                        neckline = (
                            float(
                                np.min(
                                    entre_deux
                                )
                            )
                            if len(entre_deux)
                            else min(v1, v2)
                        )

                        distance_recent = (
                            len(w) - 1
                        ) - p2

                        if (
                            tol <= 3.5
                            and distance_recent <= 45
                            and neckline < min(v1, v2)
                        ):

                            conf = 68

                            if prix <= neckline:
                                conf += 12

                            elif pct_distance(
                                prix,
                                neckline
                            ) <= 2.0:
                                conf += 7

                            ajouter(
                                "Double Top",
                                "Baissier",
                                conf,
                                "Deux sommets proches avec une zone de support commune.",
                                neckline,
                                max(v1, v2)
                            )

                # ========================================================
                # 3️⃣ HEAD & SHOULDERS
                # ========================================================

                if (
                    len(pivots_high) >= 3
                    and len(pivots_low) >= 2
                ):

                    (a, va), (b, vb), (d, vd) = (
                        pivots_high[-3:]
                    )

                    lows_between = [
                        (i, v)
                        for i, v in pivots_low
                        if a < i < d
                    ]

                    if (
                        b > a
                        and d > b
                        and lows_between
                    ):

                        epaule_g = va
                        tete = vb
                        epaule_d = vd

                        sym = pct_distance(
                            epaule_g,
                            epaule_d
                        )

                        dominance = (
                            (
                                tete
                                - max(
                                    epaule_g,
                                    epaule_d
                                )
                            )
                            / max(
                                tete,
                                1e-12
                            )
                            * 100
                        )

                        neckline = float(
                            np.mean(
                                [
                                    x[1]
                                    for x in lows_between[-2:]
                                ]
                            )
                        )

                        if (
                            sym <= 12
                            and dominance >= 1.0
                        ):

                            conf = (
                                65
                                + min(
                                    15,
                                    dominance * 3
                                )
                            )

                            if prix < neckline:
                                conf += 10

                            ajouter(
                                "Head & Shoulders",
                                "Baissier",
                                conf,
                                "Épaule gauche, tête dominante et épaule droite détectées.",
                                neckline,
                                tete
                            )

                # ========================================================
                # 4️⃣ INVERSE HEAD & SHOULDERS
                # ========================================================

                if (
                    len(pivots_low) >= 3
                    and len(pivots_high) >= 2
                ):

                    (a, va), (b, vb), (d, vd) = (
                        pivots_low[-3:]
                    )

                    highs_between = [
                        (i, v)
                        for i, v in pivots_high
                        if a < i < d
                    ]

                    if (
                        b > a
                        and d > b
                        and highs_between
                    ):

                        epaule_g = va
                        tete = vb
                        epaule_d = vd

                        sym = pct_distance(
                            epaule_g,
                            epaule_d
                        )

                        dominance = (
                            (
                                min(
                                    epaule_g,
                                    epaule_d
                                )
                                - tete
                            )
                            / max(
                                abs(tete),
                                1e-12
                            )
                            * 100
                        )

                        neckline = float(
                            np.mean(
                                [
                                    x[1]
                                    for x in highs_between[-2:]
                                ]
                            )
                        )

                        if (
                            sym <= 12
                            and dominance >= 1.0
                        ):

                            conf = (
                                65
                                + min(
                                    15,
                                    dominance * 3
                                )
                            )

                            if prix > neckline:
                                conf += 10

                            ajouter(
                                "Inverse Head & Shoulders",
                                "Haussier",
                                conf,
                                "Deux épaules autour d'un creux central plus profond.",
                                neckline,
                                tete
                            )

                # ========================================================
                # 5️⃣ TRIANGLES
                # ========================================================

                n = min(
                    70,
                    len(w)
                )

                t = np.arange(
                    n,
                    dtype=float
                )

                hh = h[-n:]
                ll = l[-n:]

                if n >= 30:

                    resistance = float(
                        np.max(hh)
                    )

                    support = float(
                        np.min(ll)
                    )

                    try:

                        slope_high = float(
                            np.polyfit(
                                t,
                                hh,
                                1
                            )[0]
                        )

                        slope_low = float(
                            np.polyfit(
                                t,
                                ll,
                                1
                            )[0]
                        )

                    except Exception:

                        slope_high = 0.0
                        slope_low = 0.0

                    range_pct = (
                        (
                            resistance
                            - support
                        )
                        / max(
                            abs(prix),
                            1e-12
                        )
                        * 100
                    )

                    if range_pct >= 0.5:

                        if (
                            abs(slope_high)
                            <= abs(slope_low) * 0.35
                            + abs(prix) * 0.00001
                            and slope_low > 0
                        ):

                            conf = 70

                            if prix >= resistance * 0.99:
                                conf += 8

                            ajouter(
                                "Triangle Ascendant",
                                "Haussier",
                                conf,
                                "Résistance relativement horizontale et creux ascendants.",
                                resistance,
                                support
                            )

                        elif (
                            abs(slope_low)
                            <= abs(slope_high) * 0.35
                            + abs(prix) * 0.00001
                            and slope_high < 0
                        ):

                            conf = 70

                            if prix <= support * 1.01:
                                conf += 8

                            ajouter(
                                "Triangle Descendant",
                                "Baissier",
                                conf,
                                "Support relativement horizontal et sommets descendants.",
                                support,
                                resistance
                            )

                # ========================================================
                # 6️⃣ BREAKOUT RÉCENT
                # ========================================================

                if len(c) >= 25:

                    zone = 20

                    resistance = float(
                        np.max(
                            h[-zone-1:-1]
                        )
                    )

                    support = float(
                        np.min(
                            l[-zone-1:-1]
                        )
                    )

                    if prix > resistance:

                        ecart = (
                            (
                                prix
                                - resistance
                            )
                            / max(
                                resistance,
                                1e-12
                            )
                            * 100
                        )

                        if ecart <= 5:

                            ajouter(
                                "Breakout haussier",
                                "Haussier",
                                72 + min(
                                    18,
                                    ecart * 4
                                ),
                                "Le prix vient de dépasser la résistance récente.",
                                resistance,
                                resistance * 0.985
                            )

                    elif prix < support:

                        ecart = (
                            (
                                support
                                - prix
                            )
                            / max(
                                support,
                                1e-12
                            )
                            * 100
                        )

                        if ecart <= 5:

                            ajouter(
                                "Breakout baissier",
                                "Baissier",
                                72 + min(
                                    18,
                                    ecart * 4
                                ),
                                "Le prix vient de casser le support récent.",
                                support,
                                support * 1.015
                            )

                # ========================================================
                # 7️⃣ RANGE / CONSOLIDATION
                # ========================================================

                if len(c) >= 30:

                    recent = c[-30:]

                    range_recent = (
                        (
                            np.max(recent)
                            - np.min(recent)
                        )
                        / max(
                            abs(prix),
                            1e-12
                        )
                        * 100
                    )

                    if range_recent <= 4.0:

                        ajouter(
                            "Range / Consolidation",
                            "Neutre",
                            min(
                                88,
                                72
                                + (
                                    4.0
                                    - range_recent
                                ) * 4
                            ),
                            "Le prix évolue dans une zone relativement compacte.",
                            float(
                                np.max(recent)
                            ),
                            float(
                                np.min(recent)
                            )
                        )

                # ========================================================
                # CLASSEMENT
                # ========================================================

                resultats.sort(
                    key=lambda x: x["confiance"],
                    reverse=True
                )

                principal = (
                    resultats[0]
                    if resultats
                    else None
                )

                confiance_globale = (
                    principal["confiance"]
                    if principal
                    else 0
                )

                return {
                    "patterns": resultats[:5],
                    "principal": principal,
                    "confiance_globale": confiance_globale
                }

            # ============================================================
            # EXÉCUTION
            # ============================================================

            _zone_verdict = st.container()

            patterns_info = detecter_patterns_graphiques(df)

            with section_detaillee("patterns graphiques"):
                st.markdown(
                    "### Reconnaissance des patterns graphiques"
                )

                pattern_principal = patterns_info.get(
                    "principal"
                )

                if pattern_principal:

                    pc1, pc2, pc3 = st.columns(3)

                    pc1.metric(
                        "Pattern principal",
                        pattern_principal["pattern"]
                    )

                    pc2.metric(
                        "Confiance",
                        f'{pattern_principal["confiance"]}/100'
                    )

                    pc3.metric(
                        "Direction",
                        pattern_principal["direction"]
                    )

                    st.info(
                        f'💡 **Lecture :** '
                        f'{pattern_principal["description"]}\n\n'
                        f'**Confirmation :** '
                        f'{pattern_principal["confirmation"]:,.4f}'
                        f'  •  '
                        f'**Invalidation :** '
                        f'{pattern_principal["invalidation"]:,.4f}'
                    )

                    if len(
                        patterns_info["patterns"]
                    ) > 1:

                        lignes_patterns = []

                        for p in patterns_info["patterns"]:

                            lignes_patterns.append({
                                "Pattern": p["pattern"],
                                "Direction": p["direction"],
                                "Confiance": f'{p["confiance"]}/100',
                                "Confirmation": round(
                                    p["confirmation"],
                                    4
                                ),
                                "Invalidation": round(
                                    p["invalidation"],
                                    4
                                )
                            })

                        st.dataframe(
                            pd.DataFrame(
                                lignes_patterns
                            ),
                            use_container_width=True,
                            hide_index=True
                        )

                else:

                    st.warning(
                        "Aucun pattern graphique "
                        "suffisamment fiable n'a été identifié "
                        "sur la structure récente."
                    )

                st.caption(
                    "ℹ️ La reconnaissance des patterns est une "
                    "confluence technique : elle ne constitue pas "
                    "à elle seule un signal de trading et ne remplace "
                    "pas le PrediScore ni le MTF."
                   )

                # ============================================================
                # 🧠 ANALYSE MULTI-TIMEFRAME
                # ============================================================

                multi_tf = analyser_multi_timeframe(
                    ASSETS[cat][name],
                    cat
                )

                resultats_tf = multi_tf.get(
                    "resultats",
                    []
                )

                concordance_tf = multi_tf.get(
                    "concordance",
                    "⚪ DONNÉES INSUFFISANTES"
                )

                biais_tf = multi_tf.get(
                    "biais",
                    "Neutre"
                )

                force_tf = multi_tf.get(
                    "force",
                    0
                )

                score_global_tf = multi_tf.get(
                    "score_global",
                    0
                )

                confiance_tf = multi_tf.get(
                    "confiance",
                    "Faible"
                )

                etat_global_tf = multi_tf.get(
                    "etat_global",
                    "PRUDENCE"
                )

                timeframes_analyses = multi_tf.get(
                    "timeframes_analyses",
                    0
                )

                timeframes_total = multi_tf.get(
                    "timeframes_total",
                    4
                )

                # ============================================================
                # 🎯 SCORE PRINCIPAL
                # ============================================================

                            # ============================================================
                # 🎯 SCORE PRINCIPAL + CONFLUENCE PATTERN / MTF
                # ============================================================
                                # 🐋 DÉTECTION BALEINES
                try:
                    baleine_info = detecter_baleines(ASSETS[cat][name])
                except Exception:
                    baleine_info = {"score": 50, "biais": "Neutre", "pression_achat": 50, "achats": 0, "ventes": 0}
                baleine_score = float(baleine_info.get("score", 50))

                # Score technique de base
                score_base, signal_base, conf_base = prediscore(ind)

                # ------------------------------------------------------------
                # 📐 CONTRIBUTION DU PATTERN
                # ------------------------------------------------------------

                pattern_principal = (
                    patterns_info.get("principal")
                    if "patterns_info" in locals()
                    else None
                )

                pattern_score = 50.0
                pattern_direction = "Neutre"
                pattern_confiance = 0

                if pattern_principal:

                    pattern_score = float(
                        pattern_principal.get(
                            "confiance",
                            50
                        )
                    )

                    pattern_direction = pattern_principal.get(
                        "direction",
                        "Neutre"
                    )

                    pattern_confiance = pattern_score

                # ------------------------------------------------------------
                # 🧠 CONTRIBUTION DU MULTI-TIMEFRAME
                # ------------------------------------------------------------

                mtf_score = float(
                    score_global_tf
                    if timeframes_analyses >= 2
                    else 50.0
                )
                score_confluence = (
                    (float(score_base) * 0.50)
                    + (pattern_score * 0.20)
                    + (mtf_score * 0.15)
                    + (baleine_score * 0.15)
                )
                # ------------------------------------------------------------
                # 🔄 COHÉRENCE DES DIRECTIONS
                # ------------------------------------------------------------

                direction_base = "Neutre"

                if score_base >= 70:
                    direction_base = "Haussier"

                elif score_base < 40:
                    direction_base = "Baissier"

                if (
                    pattern_direction == direction_base
                    and pattern_direction != "Neutre"
                ):

                    score_confluence += 4

                elif (
                    pattern_direction != "Neutre"
                    and direction_base != "Neutre"
                    and pattern_direction != direction_base
                ):

                    score_confluence -= 4

                # ------------------------------------------------------------
                # 🧠 COHÉRENCE MTF
                # ------------------------------------------------------------

                if (
                    biais_tf in ["Haussier", "Baissier"]
                    and direction_base != "Neutre"
                ):

                    if biais_tf == direction_base:
                        score_confluence += 4

                    else:
                        score_confluence -= 4

                # Limitation du score
                score = float(
                    max(
                        0,
                        min(
                            100,
                            score_confluence
                        )
                    )
                )

                # ------------------------------------------------------------
                # 🎯 NOUVELLE DÉCISION FINALE
                # ------------------------------------------------------------
                if score >= 88:
                   signal_final = "🟢 ACHAT FORT"
                elif score >= 76:
                   signal_final = "🟢 ACHAT"
                elif score >= 60:
                   signal_final = "🟡 ATTENDRE"
                elif score >= 45:
                   signal_final = "🟠 PRUDENCE"
                else:
                   signal_final = "🔴 VENTE"
                # ------------------------------------------------------------
                # 🧭 AJUSTEMENT PAR LA CONFLUENCE
                # ------------------------------------------------------------

                if (
                    pattern_direction == "Baissier"
                    and biais_tf == "Baissier"
                    and signal_final in [
                        "ACHAT",
                        "ACHAT FORT"
                    ]
                ):

                    signal = "PRUDENCE"

                elif (
                    pattern_direction == "Haussier"
                    and biais_tf == "Haussier"
                    and score >= 70
                ):

                    if score >= 80:
                        signal = "ACHAT FORT"
                    else:
                        signal = "ACHAT"

            # ------------------------------------------------------------
            # 📊 RÉSUMÉ DE LA CONFLUENCE
            # ------------------------------------------------------------

            with section_detaillee("confluence technique"):
                st.markdown(
                    "### Confluence technique finale"
                )

                cc1, cc2, cc3, cc4 = st.columns(4)

                cc1.metric(
                    "PrediScore",
                    f"{score_base:.1f}/100"
                )

                cc2.metric(
                    "Pattern",
                    f"{pattern_confiance:.0f}/100"
                )

                cc3.metric(
                    "MTF",
                    f"{mtf_score:.1f}/100"
                )

                cc4.metric(
                    "Score final",
                    f"{score:.1f}/100"
                )

                if (
                    pattern_principal
                    and biais_tf in [
                        "Haussier",
                        "Baissier"
                    ]
                ):

                    direction_pattern = pattern_direction

                    if (
                        direction_pattern == biais_tf
                        and direction_pattern != "Neutre"
                    ):

                        st.success(
                            f"**Confluence confirmée :** "
                            f"le pattern **{pattern_principal['pattern']}** "
                            f"et le MTF présentent un biais "
                            f"**{biais_tf.lower()}**."
                        )

                    elif (
                        direction_pattern != "Neutre"
                        and direction_pattern != biais_tf
                    ):

                        st.warning(
                            f"**Confluence contradictoire :** "
                            f"le pattern **{pattern_principal['pattern']}** "
                            f"est **{direction_pattern.lower()}**, "
                            f"tandis que le MTF est **{biais_tf.lower()}**."
                        )

                st.info(
                    f"**Décision finale PrediTrade AI : "
                    f"{signal_final} — {score:.1f}/100**"
        )
                            # ============================================================
                # 🧠 STRATÉGIE
                # ============================================================

                strategie = selectionner_technique(
                    ind,
                    score,
                    signal_final
                )

                plan = generer_plan_trade(
                    ind,
                    strategie
                )

                approche = selectionner_approche(
                    ind,
                    score,
                    strategie,
                    plan
                )

                setup = evaluer_qualite_setup(
                    ind,
                    score,
                    strategie,
                    plan
                )
                # ============================================================
                # 📊 VALEURS TECHNIQUES
                # ============================================================

                prix = float(
                    ind["close"].iloc[-1]
                )

                rsi = float(
                    ind["rsi"].iloc[-1]
                )

                momentum = float(
                    ind["momentum"].iloc[-1]
                )

                macd = float(
                    ind["macd"].iloc[-1]
                )

                macd_signal = float(
                    ind["signal"].iloc[-1]
                )

                ema20 = float(
                    ind["ema20"].iloc[-1]
                )

                ema50 = float(
                    ind["ema50"].iloc[-1]
                )

                ema200 = float(
                    ind["ema200"].iloc[-1]
                )

                # ============================================================
                # 🛡️ GESTION DU RISQUE
                # ============================================================

                risque_info = calculer_risque_trade(
                    plan,
                    capital=float(
                        st.session_state.cash
                    ),
                    risque_pct=1.0
                )

            # ============================================================
            # ✅ ANALYSE TERMINÉE
            # ============================================================

            st.success(
                f"Analyse terminée — {name}"
            )

            # ============================================================
            # 🧠 ANALYSE MULTI-TIMEFRAME
            # ============================================================

            with section_detaillee("analyse multi-timeframe"):
                st.markdown(
                    "### Analyse Multi-Timeframe"
                )

                col1, col2, col3 = st.columns(3)

                with col1:
                    st.metric(
                        "Score global MTF",
                        f"{score_global_tf:.1f}/100"
                    )

                with col2:
                    st.metric(
                        "Concordance",
                        concordance_tf
                    )

                with col3:
                    st.metric(
                        "Biais dominant",
                        biais_tf,
                        f"{force_tf}%"
                    )

                # Informations complémentaires MTF

                c1, c2, c3 = st.columns(3)

                with c1:
                    st.metric(
                        "Confiance MTF",
                        confiance_tf
                    )

                with c2:
                    st.metric(
                        "État global",
                        etat_global_tf
                    )

                with c3:
                    st.metric(
                        "Timeframes",
                        f"{timeframes_analyses}/{timeframes_total}"
                    )

                # ============================================================
                # 📊 LECTURE DES TIMEFRAMES
                # ============================================================

                if resultats_tf:

                    st.markdown(
                        "#### Lecture des différentes périodes"
                    )

                    lignes_tf = []

                    ordre_tf = [
                        "15M",
                        "1H",
                        "4H",
                        "1D"
                    ]

                    for nom_tf in ordre_tf:

                        resultat = next(
                            (
                                r
                                for r in resultats_tf
                                if r.get("timeframe") == nom_tf
                            ),
                            None
                        )

                        if resultat is None:
                            continue

                        lignes_tf.append(
                            {
                                "Timeframe": resultat.get(
                                    "timeframe",
                                    nom_tf
                                ),
                                "Intervalle": resultat.get(
                                    "interval",
                                    ""
                                ),
                                "PrediScore": resultat.get(
                                    "score",
                                    0
                                ),
                                "Signal": resultat.get(
                                    "signal",
                                    "N/A"
                                ),
                                "Biais": resultat.get(
                                    "biais",
                                    "N/A"
                                )
                            }
                        )

                    if lignes_tf:

                        st.dataframe(
                            pd.DataFrame(lignes_tf),
                            use_container_width=True,
                            hide_index=True
                        )

                else:

                    st.warning(
                        "Aucune timeframe exploitable n'a pu être analysée."
                    )

                # ============================================================
                # 📡 INTERPRÉTATION DE LA CONCORDANCE
                # ============================================================

                if biais_tf == "Haussier":

                    st.success(
                        f"Concordance multi-timeframe "
                        f"{concordance_tf} : le biais dominant est "
                        f"haussier sur {force_tf}% des périodes analysées."
                    )

                elif biais_tf == "Baissier":

                    st.error(
                        f"Concordance multi-timeframe "
                        f"{concordance_tf} : le biais dominant est "
                        f"baissier sur {force_tf}% des périodes analysées."
                    )

                else:

                    st.warning(
                        "Les différentes périodes présentent "
                        "des signaux mixtes. La confirmation "
                        "multi-timeframe est limitée."
                    )

            # ============================================================
            # 🎯 PLAN DE TRADE
            # ============================================================

            st.subheader(
                "Plan de trade PrediTrade AI"
            )

            if plan["statut"] == "NO_TRADE":

                st.info(
                    "Aucun trade recommandé : les conditions "
                    "actuelles ne sont pas suffisamment claires."
                )

            else:

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Point d'entrée",
                    f"{plan['entree']:,.4f}"
                )

                c2.metric(
                    "Stop Loss",
                    f"{plan['stop_loss']:,.4f}"
                )

                c3.metric(
                    "TP1",
                    f"{plan['tp1']:,.4f}"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "TP2",
                    f"{plan['tp2']:,.4f}"
                )

                c2.metric(
                    "TP3",
                    f"{plan['tp3']:,.4f}"
                )

                c3.metric(
                    "R/R TP2",
                    f"1:{plan['rr2']:.1f}"
                )

                st.caption(
                    f"Plan basé sur la technique "
                    f"**{strategie['nom']}** avec un biais "
                    f"**{strategie['biais']}**."
                )

            # ============================================================
            # 🛡️ GESTION DU RISQUE
            # ============================================================

            st.subheader(
                "Gestion du risque"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Risque $",
                f"{_usd(risque_info['risque_montant'], 2)}"
            )

            c2.metric(
                "Distance SL",
                f"{risque_info['distance_sl']:.4f}"
            )

            c3.metric(
                "Taille position",
                f"{risque_info['taille_position']:.4f}"
            )

            # ============================================================
            # 🧠 STRATÉGIE
            # ============================================================

            with section_detaillee("stratégie, approche, qualité et scénarios"):
                st.subheader(
                    "Stratégie sélectionnée par PrediTrade AI"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Régime",
                    strategie["regime"]
                )

                c2.metric(
                    "Technique",
                    strategie["nom"]
                )

                c3.metric(
                    "Qualité",
                    f'{strategie["qualite"]}/100'
                )

                st.info(
                    f'💡 **Pourquoi cette technique ?** '
                    f'{strategie["raison"]}\n\n'
                    f'**Biais du marché :** '
                    f'{strategie["biais"]}'
                )

                # ============================================================
                # ⚙️ APPROCHE
                # ============================================================

                st.subheader(
                    "Approche recommandée par PrediTrade AI"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Approche",
                    approche["approche"]
                )

                c2.metric(
                    "Levier",
                    approche["levier"]
                )

                c3.metric(
                    "Niveau",
                    approche["niveau"]
                )

                st.info(
                    f'🧠 **Pourquoi cette approche ?** '
                    f'{approche["raison"]}'
                )

                # ============================================================
                # ⭐ QUALITÉ DU SETUP
                # ============================================================

                st.subheader(
                    "Qualité du setup"
                )

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Qualité",
                    f'{setup["qualite"]}/100'
                )

                c2.metric(
                    "Confluence",
                    f'{setup["confluence"]}/100'
                )

                c3.metric(
                    "Risque",
                    setup["risque"]
                )

                st.info(
                    f'🧠 **Évaluation :** {setup["niveau"]}\n\n'
                    f'{setup["raison"]}'
                )

                            # ============================================================
                # 🎯 PREDITRADE SCORE
                # ============================================================

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "PrediScore",
                    f"{score:.1f}/100"
                )

                c2.metric(
                    "Signal",
                    signal_final
                )

                c3.metric(
                    "Confiance",
                    f"{score:.1f}/100"
                )

                # ============================================================
                # 📊 INDICATEURS PRINCIPAUX
                # ============================================================

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Prix",
                    f"{prix:,.4f}"
                )

                c2.metric(
                    "RSI",
                    f"{rsi:.1f}"
                )

                c3.metric(
                    "Momentum",
                    f"{momentum:.2f}%"
                )

                st.divider()

                            # ============================================================
                # 🔮 SCÉNARIOS
                # ============================================================

                st.subheader(
                    "Scénarios du marché"
                )

                # Construction des scénarios à partir du score final
                probabilite_principal = int(round(score))

                probabilite_adverse = int(
                    round(
                        max(
                            0,
                            min(
                                100,
                                100 - score
                            )
                        )
                    )
                )

                probabilite_neutre = int(
                    round(
                        max(
                            0,
                            min(
                                100,
                                100 - abs(score - 50) * 2
                            )
                        )
                    )
                )

                # Normalisation pour éviter une somme > 100
                total_scenarios = (
                    probabilite_principal
                    + probabilite_adverse
                    + probabilite_neutre
                )

                if total_scenarios > 100:
                    facteur = 100 / total_scenarios

                    probabilite_principal = int(
                        round(probabilite_principal * facteur)
                    )

                    probabilite_adverse = int(
                        round(probabilite_adverse * facteur)
                    )

                    probabilite_neutre = (
                        100
                        - probabilite_principal
                        - probabilite_adverse
                    )

                direction_principale = (
                    pattern_direction
                    if pattern_direction != "Neutre"
                    else biais_tf
                )

                if direction_principale == "Haussier":
                    condition_principale = (
                        "Le biais technique et/ou le pattern "
                        "favorise une poursuite haussière."
                    )

                    direction_adverse = "Baissier"

                elif direction_principale == "Baissier":
                    condition_principale = (
                        "Le biais technique et/ou le pattern "
                        "favorise une poursuite baissière."
                    )

                    direction_adverse = "Haussier"

                else:
                    direction_principale = "Neutre"
                    condition_principale = (
                        "Les signaux restent insuffisamment alignés."
                    )

                    direction_adverse = "Neutre"

                scenarios = {
                    "principal": {
                        "probabilite": probabilite_principal,
                        "direction": direction_principale,
                        "condition": condition_principale
                    },
                    "adverse": {
                        "probabilite": probabilite_adverse,
                        "direction": direction_adverse,
                        "condition": (
                            "Le scénario principal est invalidé "
                            "ou le biais s'inverse."
                        )
                    },
                    "neutre": {
                        "probabilite": probabilite_neutre,
                        "direction": "Neutre",
                        "condition": (
                            "Le marché reste en consolidation "
                            "ou les signaux deviennent contradictoires."
                        )
                    }
                }

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Scénario principal",
                    f'{scenarios["principal"]["probabilite"]}%'
                )

                c2.metric(
                    "Scénario adverse",
                    f'{scenarios["adverse"]["probabilite"]}%'
                )

                c3.metric(
                    "Scénario neutre",
                    f'{scenarios["neutre"]["probabilite"]}%'
                )

                st.write(
                    f'**{scenarios["principal"]["direction"]}** — '
                    f'{scenarios["principal"]["condition"]}'
                )

                st.write(
                    f'**{scenarios["adverse"]["direction"]}** — '
                    f'{scenarios["adverse"]["condition"]}'
                )

                st.write(
                    f'**{scenarios["neutre"]["direction"]}** — '
                    f'{scenarios["neutre"]["condition"]}'
                )

                st.divider()
            # ============================================================
            # 📊 GRAPHIQUE DU MARCHÉ
            # ============================================================

            st.subheader(
                "Graphique du marché"
            )

            chart = df.tail(150).copy()

            fig = go.Figure()

            fig.add_trace(
                go.Candlestick(
                    x=chart.index,
                    open=chart["Open"],
                    high=chart["High"],
                    low=chart["Low"],
                    close=chart["Close"],
                    name="Prix"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=chart.index,
                    y=ind["ema20"].tail(150),
                    name="EMA20",
                    mode="lines"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=chart.index,
                    y=ind["ema50"].tail(150),
                    name="EMA50",
                    mode="lines"
                )
            )

            fig.add_trace(
                go.Scatter(
                    x=chart.index,
                    y=ind["ema200"].tail(150),
                    name="EMA200",
                    mode="lines"
                )
            )

            if plan["statut"] == "TRADE":

                fig.add_hline(
                    y=plan["entree"],
                    line_dash="dash",
                    annotation_text="📍 Entrée",
                    annotation_position="top left"
                )

                fig.add_hline(
                    y=plan["stop_loss"],
                    line_dash="dash",
                    annotation_text="🛑 Stop Loss",
                    annotation_position="bottom left"
                )

                fig.add_hline(
                    y=plan["tp1"],
                    line_dash="dot",
                    annotation_text="🎯 TP1",
                    annotation_position="top left"
                )

                fig.add_hline(
                    y=plan["tp2"],
                    line_dash="dot",
                    annotation_text="🎯 TP2",
                    annotation_position="top left"
                )

                fig.add_hline(
                    y=plan["tp3"],
                    line_dash="dot",
                    annotation_text="🎯 TP3",
                    annotation_position="top left"
                )

            fig.update_layout(
                height=500,
                template="plotly_dark",
                xaxis_rangeslider_visible=False,
                margin=dict(
                    l=5,
                    r=5,
                    t=30,
                    b=5
                ),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="left",
                    x=0
                )
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
                config={
                    "displaylogo": False,
                    "responsive": True
                }
            )

            st.divider()

            # ============================================================
            # 🔎 EXPLICATION DU SCORE
            # ============================================================

            st.subheader(
                "Pourquoi ce score?"
            )

            for icone, indicateur, detail, interp in expliquer_score(ind):

                c1, c2, c3 = st.columns(
                    [1, 2, 3]
                )

                c1.write(icone)

                c2.write(
                    f"**{indicateur}**"
                )

                c3.write(
                    f"{detail} — **{interp}**"
                )

                st.divider()

            # ============================================================
            # 🤖 CONCLUSION
            # ============================================================

            st.subheader(
                "Conclusion PrediTrade AI"
            )

            if score >= 80:

                if rsi > 70:

                    st.warning(
                        f"Signal fortement haussier "
                        f"({score}/100), mais le RSI à "
                        f"{rsi:.1f} indique une zone de surachat."
                    )

                else:

                    st.success(
                        f"Configuration haussière forte : "
                        f"{score}/100."
                    )

            elif score >= 70:

                st.success(
                    f"Configuration haussière : "
                    f"{score}/100."
                )

            elif score >= 55:

                st.info(
                    f"Configuration neutre : "
                    f"{score}/100."
                )

            elif score >= 40:

                st.warning(
                    f"Configuration prudente : "
                    f"{score}/100."
                )

            else:

                st.error(
                    f"Configuration baissière : "
                    f"{score}/100."
                )

            # ============================================================
            # 📋 RÉSUMÉ TECHNIQUE
            # ============================================================

            with section_detaillee("résumé technique"):
                st.subheader(
                    "Résumé technique"
                )

                resume = pd.DataFrame(
                    [
                        {
                            "Indicateur": "EMA20",
                            "Valeur": f"{ema20:,.4f}",
                            "Lecture": (
                                "Haussière"
                                if ema20 > ema50
                                else "Baissière"
                            )
                        },
                        {
                            "Indicateur": "EMA50",
                            "Valeur": f"{ema50:,.4f}",
                            "Lecture": (
                                "Haussière"
                                if ema50 > ema200
                                else "Baissière"
                            )
                        },
                        {
                            "Indicateur": "EMA200",
                            "Valeur": f"{ema200:,.4f}",
                            "Lecture": (
                                "Prix au-dessus"
                                if prix > ema200
                                else "Prix sous"
                            )
                        },
                        {
                            "Indicateur": "RSI",
                            "Valeur": f"{rsi:.1f}",
                            "Lecture": (
                                "Suracheté"
                                if rsi > 70
                                else "Survendu"
                                if rsi < 30
                                else "Zone normale"
                            )
                        },
                        {
                            "Indicateur": "MACD",
                            "Valeur": f"{macd:.4f}",
                            "Lecture": (
                                "Haussier"
                                if macd > macd_signal
                                else "Baissier"
                            )
                        },
                        {
                            "Indicateur": "Momentum",
                            "Valeur": f"{momentum:.2f}%",
                            "Lecture": (
                                "Positif"
                                if momentum > 0
                                else "Négatif"
                            )
                        }
                    ]
                )

                st.dataframe(
                    resume,
                    use_container_width=True,
                    hide_index=True
                )
            with _zone_verdict:
                afficher_verdict(name, score, signal_final, plan, prix)

                        # ============================================================
            # 📝 HISTORIQUE
            # ============================================================

            _entree_historique = {
                "date": datetime.now().strftime(
                    "%Y-%m-%d %H:%M"
                ),
                "actif": name,
                "score": score,
                "signal": signal_final,
                "confiance": score,
                "prix": prix
            }
            st.session_state.history.append(_entree_historique)
            enregistrer_analyse(
                st.session_state.get("user_email", ""),
                _entree_historique
            )
