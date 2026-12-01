"""Moteur d'analyse : indicateurs, PrediScore, techniques, plans de trade, multi-timeframe."""
import pandas as pd
import numpy as np

from preditrade.marche import charger_donnees


def indicateurs(df):
    close=df["Close"]; ema20=close.ewm(span=20,adjust=False).mean(); ema50=close.ewm(span=50,adjust=False).mean(); ema200=close.ewm(span=200,adjust=False).mean()
    delta=close.diff(); gain=delta.clip(lower=0).rolling(14).mean(); loss=-delta.clip(upper=0).rolling(14).mean(); rs=gain/loss.replace(0,np.nan); rsi=100-(100/(1+rs))
    # Aucune baisse sur 14 bougies : RSI = 100 (et 50 si le prix n'a pas bougé du tout)
    rsi=rsi.mask((loss==0)&(gain>0),100.0).mask((loss==0)&(gain==0),50.0)
    ema12=close.ewm(span=12,adjust=False).mean(); ema26=close.ewm(span=26,adjust=False).mean(); macd=ema12-ema26; signal=macd.ewm(span=9,adjust=False).mean(); histogram=macd-signal; momentum=close.pct_change(10)*100; volatility=close.pct_change().rolling(14).std()*100
    tr1=df["High"]-df["Low"]
    tr2=(df["High"]-close.shift(1)).abs()
    tr3=(df["Low"]-close.shift(1)).abs()
    true_range=pd.concat([tr1,tr2,tr3],axis=1).max(axis=1)
    atr=true_range.rolling(14).mean()
    return {
    "close": close,
    "ema20": ema20,
    "ema50": ema50,
    "ema200": ema200,
    "rsi": rsi,
    "macd": macd,
    "signal": signal,
    "histogram": histogram,
    "momentum": momentum,
    "volatility": volatility,
    "atr": atr
    }

def prediscore(ind):
    close = ind["close"]

    # Vérification des données
    if len(close) < 200:
        return 50, "🟡 ATTENDRE", "Faible"

    try:
        prix = float(close.iloc[-1])
        ema20 = float(ind["ema20"].iloc[-1])
        ema50 = float(ind["ema50"].iloc[-1])
        ema200 = float(ind["ema200"].iloc[-1])
        rsi = float(ind["rsi"].iloc[-1])
        macd = float(ind["macd"].iloc[-1])
        signal = float(ind["signal"].iloc[-1])
        momentum = float(ind["momentum"].iloc[-1])

        valeurs = [prix, ema20, ema50, ema200, rsi, macd, signal, momentum]

        if not all(np.isfinite(v) for v in valeurs):
            return 50, "🟡 ATTENDRE", "Faible"

    except Exception:
        return 50, "🟡 ATTENDRE", "Faible"

    # =========================================================
    # SCORE DE BASE
    # =========================================================
    score = 50.0

    # =========================================================
    # 1. TENDANCE COURT TERME
    # =========================================================
    if ema20 > ema50:
        score += 7
    else:
        score -= 7

    # =========================================================
    # 2. ÉCART EMA20 / EMA50
    # =========================================================
    ecart = ((ema20 - ema50) / ema50) * 100

    if ecart >= 3:
        score += 6
    elif ecart >= 1:
        score += 4
    elif ecart > 0:
        score += 2
    elif ecart <= -3:
        score -= 6
    elif ecart <= -1:
        score -= 4
    else:
        score -= 2

    # =========================================================
    # 3. POSITION PAR RAPPORT À EMA200
    # =========================================================
    if prix > ema200:
        score += 7
    else:
        score -= 7

    # =========================================================
    # 4. STRUCTURE LONG TERME
    # =========================================================
    if ema50 > ema200:
        score += 6
    else:
        score -= 6

    # =========================================================
    # 5. RSI
    # =========================================================
    # On privilégie une zone saine plutôt que de récompenser
    # automatiquement un RSI extrêmement bas.
    if 52 <= rsi <= 65:
        score += 8
    elif 65 < rsi <= 70:
        score += 4
    elif 45 <= rsi < 52:
        score += 1
    elif 40 <= rsi < 45:
        score -= 2
    elif 30 <= rsi < 40:
        score -= 4
    elif rsi < 30:
        score -= 5
    elif 70 < rsi <= 75:
        score -= 5
    elif rsi > 75:
        score -= 8

    # =========================================================
    # 6. MACD
    # =========================================================
    if macd > signal:
        score += 7

        # Bonus si le MACD est également positif
        if macd > 0:
            score += 2
    else:
        score -= 7

        if macd < 0:
            score -= 2

    # =========================================================
    # 7. MOMENTUM
    # =========================================================
    if momentum >= 5:
        score += 7
    elif momentum >= 3:
        score += 5
    elif momentum > 0:
        score += 2
    elif momentum <= -5:
        score -= 7
    elif momentum <= -3:
        score -= 5
    else:
        score -= 2

    # =========================================================
    # LIMITATION DU SCORE
    # =========================================================
    score = int(np.clip(round(score), 15, 95))

    # =========================================================
    # SIGNAL
    # =========================================================
    if score >= 88:
        sig = "🟢 ACHAT FORT"
    elif score >= 76:
        sig = "🟢 ACHAT"
    elif score >= 60:
        sig = "🟡 ATTENDRE"
    elif score >= 45:
        sig = "🟠 PRUDENCE"
    else:
        sig = "🔴 VENTE"

    # =========================================================
    # CONFIANCE
    # =========================================================
    distance = abs(score - 50)

    if distance >= 35:
        conf = "Très élevée"
    elif distance >= 25:
        conf = "Élevée"
    elif distance >= 12:
        conf = "Moyenne"
    else:
        conf = "Faible"

    return score, sig, conf

def expliquer_score(ind):
    prix=float(ind["close"].iloc[-1]); ema20=float(ind["ema20"].iloc[-1]); ema50=float(ind["ema50"].iloc[-1]); ema200=float(ind["ema200"].iloc[-1]); rsi=float(ind["rsi"].iloc[-1]); macd=float(ind["macd"].iloc[-1]); signal=float(ind["signal"].iloc[-1]); momentum=float(ind["momentum"].iloc[-1]); ex=[]
    ex.append(("✅","Tendance court terme","EMA20 au-dessus EMA50","Haussier") if ema20>ema50 else ("🔴","Tendance court terme","EMA20 sous EMA50","Baissier"))
    ex.append(("✅","Tendance long terme","Prix au-dessus EMA200","Haussier") if prix>ema200 else ("🔴","Tendance long terme","Prix sous EMA200","Baissier"))
    ex.append(("✅","Structure","EMA50 au-dessus EMA200","Haussière") if ema50>ema200 else ("🔴","Structure","EMA50 sous EMA200","Baissière"))
    if 50<=rsi<=65: ex.append(("✅","RSI",f"RSI {rsi:.1f} sain","Positif"))
    elif rsi<30: ex.append(("🟢","RSI",f"RSI {rsi:.1f} survendu","Opportunité"))
    elif rsi>70: ex.append(("⚠️","RSI",f"RSI {rsi:.1f} suracheté","Risque"))
    else: ex.append(("⚠️","RSI",f"RSI {rsi:.1f} neutre","Neutre"))
    ex.append(("✅","MACD","MACD > signal","Haussier") if macd>signal else ("🔴","MACD","MACD < signal","Baissier"))
    ex.append(("✅","Momentum",f"{momentum:.2f}%","Fort") if momentum>3 else ("🟢","Momentum",f"{momentum:.2f}%","Positif") if momentum>0 else ("🔴","Momentum",f"{momentum:.2f}%","Faible") if momentum<-3 else ("⚠️","Momentum",f"{momentum:.2f}%","Neutre"))
    return ex

def detecter_regime_marche(ind):
    prix = float(ind["close"].iloc[-1])
    ema20 = float(ind["ema20"].iloc[-1])
    ema50 = float(ind["ema50"].iloc[-1])
    ema200 = float(ind["ema200"].iloc[-1])
    rsi = float(ind["rsi"].iloc[-1])
    momentum = float(ind["momentum"].iloc[-1])
    volatilite = float(ind["volatility"].iloc[-1])
    if np.isnan(rsi): rsi = 50.0
    if np.isnan(momentum): momentum = 0.0
    if np.isnan(volatilite): volatilite = 0.0
    if ema20 > ema50 > ema200 and prix > ema200:
        regime = "📈 Tendance haussière forte" if momentum > 2 else "📈 Tendance haussière"
    elif ema20 < ema50 < ema200 and prix < ema200:
        regime = "📉 Tendance baissière forte" if momentum < -2 else "📉 Tendance baissière"
    elif volatilite > 4: regime = "⚡ Forte volatilité"
    elif abs(ema20 - ema50) / max(abs(ema50), 1e-9) < 0.005: regime = "↔️ Marché en consolidation"
    else: regime = "🟡 Marché mixte"
    return {"regime": regime, "prix": prix, "ema20": ema20, "ema50": ema50, "ema200": ema200, "rsi": rsi, "momentum": momentum, "volatilite": volatilite}

def selectionner_technique(ind, score, signal):
    ctx = detecter_regime_marche(ind)

    prix = ctx["prix"]
    ema20 = ctx["ema20"]
    ema50 = ctx["ema50"]
    ema200 = ctx["ema200"]
    rsi = ctx["rsi"]
    momentum = ctx["momentum"]
    volatilite = ctx["volatilite"]
       # La décision finale reste prioritaire sur la sélection de technique
    # Aucun plan de trade ne doit être généré lorsque le signal final est
    # ATTENDRE ou PRUDENCE.
    if signal in ("🟡 ATTENDRE", "🟠 PRUDENCE"):
        return {
            "technique": "🚫 Aucune technique",
            "nom": "Attendre",
            "raison": (
                "La confluence finale ne fournit pas suffisamment "
                "de confirmation pour générer un plan de trade."
            ),
            "biais": "Neutre",
            "qualite": score,
            "regime": ctx["regime"]
               }

    if volatilite > 6:
        return {
            "technique": "🚫 Aucune technique",
            "nom": "Pas de trade",
            "raison": "Volatilité extrêmement élevée.",
            "biais": "Neutre",
            "qualite": 30,
            "regime": ctx["regime"]
        }

    if score >= 75 and momentum > 3 and rsi < 70:
        return {
            "technique": "🚀 Breakout + Retest",
            "nom": "Breakout + Retest",
            "raison": (
                "Momentum fort et configuration haussière. "
                "Une cassure suivie d'un retest peut offrir "
                "une entrée plus propre."
            ),
            "biais": "Haussier",
            "qualite": min(95, score),
            "regime": ctx["regime"]
        }

    if score <= 25 and momentum < -3 and rsi > 30:
        return {
            "technique": "🚀 Breakout + Retest",
            "nom": "Breakout + Retest",
            "raison": (
                "Momentum fortement baissier. "
                "Une cassure suivie d'un retest peut confirmer "
                "la poursuite du mouvement."
            ),
            "biais": "Baissier",
            "qualite": min(95, 100 - score),
            "regime": ctx["regime"]
        }

    distance_ema20 = (
        abs(prix - ema20) / max(abs(ema20), 1e-9) * 100
    )

    if (
        ema20 > ema50 > ema200
        and prix >= ema50
        and distance_ema20 < 3
        and 45 <= rsi <= 68
        and momentum > 0
    ):
        return {
            "technique": "🔄 EMA Pullback",
            "nom": "EMA Pullback",
            "raison": (
                "Tendance haussière confirmée avec un prix proche "
                "des moyennes mobiles. Attendre un rebond confirmé."
            ),
            "biais": "Haussier",
            "qualite": min(95, score + 5),
            "regime": ctx["regime"]
        }

    if (
        ema20 < ema50 < ema200
        and prix <= ema50
        and distance_ema20 < 3
        and 32 <= rsi <= 55
        and momentum < 0
    ):
        return {
            "technique": "🔄 EMA Pullback",
            "nom": "EMA Pullback",
            "raison": (
                "Tendance baissière confirmée avec un prix proche "
                "des moyennes mobiles. Attendre un rejet confirmé."
            ),
            "biais": "Baissier",
            "qualite": min(95, 100 - score + 5),
            "regime": ctx["regime"]
        }

    if abs(momentum) > 4 and volatilite < 5:
        biais = "Haussier" if momentum > 0 else "Baissier"

        return {
            "technique": "⚡ Momentum Trading",
            "nom": "Momentum Trading",
            "raison": (
                "Le momentum est suffisamment fort pour privilégier "
                "une stratégie basée sur la poursuite du mouvement."
            ),
            "biais": biais,
            "qualite": min(90, max(score, 100 - score)),
            "regime": ctx["regime"]
        }

    if (
        abs(ema20 - ema50) / max(abs(ema50), 1e-9) < 0.01
        and 35 <= rsi <= 45
        and momentum < 0
    ):
        return {
            "technique": "↔️ Range Trading",
            "nom": "Range Trading",
            "raison": (
                "Le marché est en consolidation et le prix montre "
                "un biais baissier modéré. Une entrée proche du support "
                "peut être envisagée après confirmation."
            ),
            "biais": "Baissier",
            "qualite": 70,
            "regime": ctx["regime"]
        }

    if (
        abs(ema20 - ema50) / max(abs(ema50), 1e-9) < 0.01
        and 55 <= rsi <= 65
        and momentum > 0
    ):
        return {
            "technique": "↔️ Range Trading",
            "nom": "Range Trading",
            "raison": (
                "Le marché est en consolidation et le prix montre "
                "un biais haussier modéré. Une entrée proche du support "
                "peut être envisagée après confirmation."
            ),
            "biais": "Haussier",
            "qualite": 70,
            "regime": ctx["regime"]
        }

    if (
        (rsi < 40 or rsi > 60)
        and abs(momentum) < 3
        and volatilite < 5
    ):
        biais = "Haussier" if score >= 70 else "Baissier"
        return {
            "technique": "🧱 Support / Resistance Bounce",
            "nom": "Support / Resistance Bounce",
            "raison": (
                "Le momentum ralentit et le RSI suggère une zone "
                "où un rejet du prix peut apparaître."
            ),
            "biais": biais,
            "qualite": 65,
            "regime": ctx["regime"]
        }

    return {
        "technique": "🚫 Aucune technique",
        "nom": "Attendre",
        "raison": (
            "Les conditions actuelles ne permettent pas de sélectionner "
            "une stratégie avec suffisamment de confiance."
        ),
        "biais": "Neutre",
        "qualite": 45,
        "regime": ctx["regime"]
    }

def generer_plan_trade(ind, strategie):
    prix = float(ind["close"].iloc[-1])

    try:
        atr = float(ind["atr"].iloc[-1])
    except (KeyError, TypeError, ValueError):
        atr = float("nan")

    if not np.isfinite(atr) or atr <= 0:
        atr = prix * 0.01

    technique = strategie.get("nom", "Attendre")
    biais = strategie.get("biais", "Neutre")
    qualite = strategie.get("qualite", 0)

    # Aucun trade
    if technique in ("Attendre", "Pas de trade") or biais == "Neutre":
        return {
            "statut": "NO_TRADE",
            "entree": prix,
            "stop_loss": None,
            "tp1": None,
            "tp2": None,
            "tp3": None,
            "rr1": None,
            "rr2": None,
            "rr3": None,
            "qualite": qualite,
            "biais": biais
        }

    entree = prix

    # Scénario haussier
    if biais == "Haussier":
        stop_loss = entree - (atr * 1.5)
        risque = entree - stop_loss

        tp1 = entree + (risque * 1.5)
        tp2 = entree + (risque * 2.5)
        tp3 = entree + (risque * 3.5)

    # Scénario baissier
    elif biais == "Baissier":
        stop_loss = entree + (atr * 1.5)
        risque = stop_loss - entree

        tp1 = entree - (risque * 1.5)
        tp2 = entree - (risque * 2.5)
        tp3 = entree - (risque * 3.5)

    # Sécurité
    else:
        return {
            "statut": "NO_TRADE",
            "entree": prix,
            "stop_loss": None,
            "tp1": None,
            "tp2": None,
            "tp3": None,
            "rr1": None,
            "rr2": None,
            "rr3": None,
            "qualite": qualite,
            "biais": biais
        }

    return {
        "statut": "TRADE",
        "entree": entree,
        "stop_loss": stop_loss,
        "tp1": tp1,
        "tp2": tp2,
        "tp3": tp3,
        "rr1": 1.5,
        "rr2": 2.5,
        "rr3": 3.5,
        "qualite": qualite,
        "biais": biais
        }

def selectionner_approche(ind, score, strategie, plan):
    """
    Détermine l'approche d'exécution la plus adaptée
    après l'analyse technique et la génération du plan.
    """

    # Aucun setup valide
    if plan["statut"] != "TRADE":
        return {
            "approche": "ATTENDRE",
            "levier": "Aucun",
            "niveau": "Aucun trade",
            "raison": "Le setup n'est pas suffisamment clair pour prendre une position."
        }

    prix = float(ind["close"].iloc[-1])

    atr = float(ind["atr"].iloc[-1]) if "atr" in ind else np.nan
    if np.isnan(atr) or atr <= 0:
        atr = prix * 0.01

    volatilite_atr = (atr / prix) * 100

    qualite = float(strategie["qualite"])
    biais = strategie["biais"]
    technique = strategie["nom"]

    # Setup faible
    if qualite < 60:
        return {
            "approche": "ATTENDRE",
            "levier": "Aucun",
            "niveau": "Setup faible",
            "raison": "La qualité du setup est insuffisante pour justifier une exposition supplémentaire."
        }

    # Volatilité trop élevée
    if volatilite_atr > 5:
        return {
            "approche": "SPOT PRUDENT",
            "levier": "0x",
            "niveau": "Risque élevé",
            "raison": "La volatilité est élevée. PrediTrade AI privilégie une exposition sans levier."
        }

    # Très bon setup + volatilité maîtrisée
    if qualite >= 85 and volatilite_atr < 2.5:
        return {
            "approche": "LEVIER MODÉRÉ",
            "levier": "2x",
            "niveau": "Setup premium",
            "raison": (
                f"Le setup {technique} présente une qualité élevée ({qualite:.0f}/100) "
                "avec une volatilité maîtrisée. Un levier modéré peut être envisagé, "
                "tout en conservant le même risque monétaire."
            )
        }

    # Bon setup mais pas assez exceptionnel pour justifier du levier
    if qualite >= 75:
        return {
            "approche": "SPOT",
            "levier": "0x",
            "niveau": "Bon setup",
            "raison": (
                f"Le setup {technique} est suffisamment intéressant ({qualite:.0f}/100), "
                "mais le levier n'apporte pas suffisamment d'avantage supplémentaire. "
                "PrediTrade AI privilégie donc une position classique."
            )
        }

    # Setup intermédiaire
    if qualite >= 60:
        return {
            "approche": "SPOT PRUDENT",
            "levier": "0x",
            "niveau": "Setup moyen",
            "raison": (
                "Le setup présente un potentiel intéressant mais pas suffisamment "
                "de confirmation pour augmenter l'exposition."
            )
        }

    return {
        "approche": "ATTENDRE",
        "levier": "Aucun",
        "niveau": "Indéterminé",
        "raison": "Les conditions ne justifient pas une prise de position."
    }

def evaluer_qualite_setup(ind, score, strategie, plan):
    """
    Évalue la qualité réelle d'une opportunité de trading.

    Cette fonction ne choisit pas la stratégie et ne décide pas du levier.
    Elle mesure uniquement si le setup sélectionné présente une confluence
    suffisante pour être considéré comme exploitable.
    """

    # ---------------------------------------------------------
    # 1. Vérification du plan
    # ---------------------------------------------------------
    if plan.get("statut") != "TRADE":
        return {
            "qualite": 0,
            "niveau": "🚫 Aucune opportunité",
            "decision": "NO_TRADE",
            "confluence": 0,
            "risque": "Élevé",
            "raison": "Aucun plan de trade valide n'a été généré."
        }

    # ---------------------------------------------------------
    # 2. Récupération sécurisée des indicateurs
    # ---------------------------------------------------------
    def dernier(nom, valeur_defaut=0.0):
        try:
            valeur = float(ind[nom].iloc[-1])
            return valeur if np.isfinite(valeur) else valeur_defaut
        except Exception:
            return valeur_defaut

    prix = dernier("close")
    ema20 = dernier("ema20", prix)
    ema50 = dernier("ema50", prix)
    ema200 = dernier("ema200", prix)
    rsi = dernier("rsi", 50.0)
    momentum = dernier("momentum")
    macd = dernier("macd")
    macd_signal = dernier("signal")
    atr = dernier("atr", prix * 0.01)
    volatilite = dernier("volatility")

    biais = strategie.get("biais", "Neutre")
    qualite_strategie = float(strategie.get("qualite", 50))

    # ---------------------------------------------------------
    # 3. Volatilité normalisée
    # ---------------------------------------------------------
    atr_pct = (atr / prix * 100) if prix > 0 else 0.0

    # La volatilité historique peut être exprimée en pourcentage.
    # On utilise également l'ATR pour éviter de dépendre d'une
    # seule mesure.
    volatilite_effective = max(
        abs(volatilite),
        abs(atr_pct)
    )

    # ---------------------------------------------------------
    # 4. Score de base
    # ---------------------------------------------------------
    qualite = 50.0
    points_confluence = 0
    confirmations = []
    contradictions = []

    # ---------------------------------------------------------
    # 5. Qualité de la stratégie choisie
    # ---------------------------------------------------------
    qualite += (qualite_strategie - 50) * 0.35

    if qualite_strategie >= 80:
        confirmations.append("La stratégie sélectionnée présente une forte qualité.")
        points_confluence += 1
    elif qualite_strategie < 55:
        contradictions.append("La qualité de la stratégie sélectionnée est faible.")

    # ---------------------------------------------------------
    # 6. Structure EMA
    # ---------------------------------------------------------
    tendance_haussiere = ema20 > ema50 > ema200 and prix > ema200
    tendance_baissiere = ema20 < ema50 < ema200 and prix < ema200

    if biais == "Haussier":
        if tendance_haussiere:
            qualite += 12
            points_confluence += 1
            confirmations.append("Les EMA20/50/200 confirment la tendance haussière.")
        else:
            qualite -= 8
            contradictions.append("La structure des moyennes mobiles ne confirme pas complètement le biais haussier.")

    elif biais == "Baissier":
        if tendance_baissiere:
            qualite += 12
            points_confluence += 1
            confirmations.append("Les EMA20/50/200 confirment la tendance baissière.")
        else:
            qualite -= 8
            contradictions.append("La structure des moyennes mobiles ne confirme pas complètement le biais baissier.")

    # ---------------------------------------------------------
    # 7. RSI
    # ---------------------------------------------------------
    if biais == "Haussier":
        if 45 <= rsi <= 68:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"RSI {rsi:.1f} favorable au scénario haussier.")
        elif rsi > 75:
            qualite -= 10
            contradictions.append(f"RSI {rsi:.1f} : risque de surachat.")
        elif rsi < 30:
            qualite -= 3
            contradictions.append(f"RSI {rsi:.1f} : marché fortement survendu.")

    elif biais == "Baissier":
        if 32 <= rsi <= 55:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"RSI {rsi:.1f} favorable au scénario baissier.")
        elif rsi < 25:
            qualite -= 10
            contradictions.append(f"RSI {rsi:.1f} : risque de survente excessive.")
        elif rsi > 70:
            qualite -= 3
            contradictions.append(f"RSI {rsi:.1f} : marché fortement suracheté.")

    # ---------------------------------------------------------
    # 8. Momentum
    # ---------------------------------------------------------
    if biais == "Haussier":
        if momentum > 0:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"Momentum positif ({momentum:.2f}%).")
        elif momentum < -2:
            qualite -= 10
            contradictions.append(f"Momentum négatif ({momentum:.2f}%).")

    elif biais == "Baissier":
        if momentum < 0:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"Momentum négatif ({momentum:.2f}%).")
        elif momentum > 2:
            qualite -= 10
            contradictions.append(f"Momentum positif ({momentum:.2f}%).")

    # ---------------------------------------------------------
    # 9. MACD
    # ---------------------------------------------------------
    if biais == "Haussier":
        if macd > macd_signal:
            qualite += 7
            points_confluence += 1
            confirmations.append("MACD supérieur à sa ligne de signal.")
        else:
            qualite -= 6
            contradictions.append("MACD ne confirme pas le biais haussier.")

    elif biais == "Baissier":
        if macd < macd_signal:
            qualite += 7
            points_confluence += 1
            confirmations.append("MACD inférieur à sa ligne de signal.")
        else:
            qualite -= 6
            contradictions.append("MACD ne confirme pas le biais baissier.")

    # ---------------------------------------------------------
    # 10. Volatilité / ATR
    # ---------------------------------------------------------
    if atr_pct <= 2.5:
        qualite += 5
        confirmations.append(f"Volatilité maîtrisée (ATR ≈ {atr_pct:.2f}%).")
    elif atr_pct <= 5:
        qualite += 0
    elif atr_pct <= 8:
        qualite -= 8
        contradictions.append(f"Volatilité élevée (ATR ≈ {atr_pct:.2f}%).")
    else:
        qualite -= 18
        contradictions.append(f"Volatilité extrêmement élevée (ATR ≈ {atr_pct:.2f}%).")

    # ---------------------------------------------------------
    # 11. Cohérence du signal PrediScore
    # ---------------------------------------------------------
    if biais == "Haussier":
        if score >= 70:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"PrediScore haussier confirmé ({score}/100).")
        elif score < 50:
            qualite -= 10
            contradictions.append(f"PrediScore contradictoire ({score}/100).")

    elif biais == "Baissier":
        if score <= 30:
            qualite += 8
            points_confluence += 1
            confirmations.append(f"PrediScore baissier confirmé ({score}/100).")
        elif score > 50:
            qualite -= 10
            contradictions.append(f"PrediScore contradictoire ({score}/100).")

    # ---------------------------------------------------------
    # 12. Pénalité en cas de forte contradiction
    # ---------------------------------------------------------
    nb_contradictions = len(contradictions)

    if nb_contradictions >= 4:
        qualite -= 10
    elif nb_contradictions >= 3:
        qualite -= 6

    # ---------------------------------------------------------
    # 13. Bornage final
    # ---------------------------------------------------------
    qualite = int(round(max(0, min(100, qualite))))

    # ---------------------------------------------------------
    # 14. Niveau de qualité
    # ---------------------------------------------------------
    if qualite >= 85:
        niveau = "🟢 Excellente"
        decision = "TRADE_FAVORABLE"
    elif qualite >= 75:
        niveau = "🟢 Bonne"
        decision = "TRADE_FAVORABLE"
    elif qualite >= 65:
        niveau = "🟡 Correcte"
        decision = "TRADE_PRUDENT"
    elif qualite >= 50:
        niveau = "🟠 Faible"
        decision = "ATTENDRE_CONFIRMATION"
    else:
        niveau = "🔴 Très faible"
        decision = "NO_TRADE"

    # ---------------------------------------------------------
    # 15. Évaluation du risque
    # ---------------------------------------------------------
    if volatilite_effective > 8:
        risque = "Très élevé"
    elif volatilite_effective > 5:
        risque = "Élevé"
    elif volatilite_effective > 2.5:
        risque = "Modéré"
    else:
        risque = "Maîtrisé"

    # ---------------------------------------------------------
    # 16. Confluence
    # ---------------------------------------------------------
    confluence = min(100, points_confluence * 16)

    # ---------------------------------------------------------
    # 17. Explication finale
    # ---------------------------------------------------------
    if decision == "NO_TRADE":
        raison = (
            "La confluence entre les indicateurs est insuffisante. "
            "PrediTrade AI recommande de ne pas engager de position."
        )

    elif decision == "ATTENDRE_CONFIRMATION":
        raison = (
            "Le setup présente certains éléments favorables, "
            "mais plusieurs confirmations manquent encore."
        )

    elif decision == "TRADE_PRUDENT":
        raison = (
            "Le setup est exploitable mais présente encore quelques "
            "éléments de risque ou de contradiction. Une exécution prudente "
            "est préférable."
        )

    else:
        raison = (
            "Plusieurs éléments indépendants convergent dans le même sens. "
            "Le setup présente une confluence suffisante pour être considéré "
            "comme favorable."
        )

    return {
        "qualite": qualite,
        "niveau": niveau,
        "decision": decision,
        "confluence": confluence,
        "risque": risque,
        "atr_pct": atr_pct,
        "confirmations": confirmations,
        "contradictions": contradictions,
        "raison": raison
    }

def generer_scenarios(ind, score, strategie, plan, setup):
    """
    Génère les scénarios principaux du marché à partir de l'analyse
    technique, du setup et du plan de trade.
    """

    # ---------------------------------------------------------
    # 1. Aucun trade
    # ---------------------------------------------------------
    if plan.get("statut") != "TRADE":
        return {
            "principal": {
                "direction": "⏸️ Neutre",
                "probabilite": 0,
                "condition": "Attendre une configuration plus claire."
            },
            "adverse": {
                "direction": "⚠️ Risque",
                "probabilite": 0,
                "condition": "Le marché reste indécis."
            },
            "neutre": {
                "direction": "↔️ Consolidation",
                "probabilite": 100,
                "condition": "Absence de configuration exploitable."
            },
            "decision": "ATTENDRE"
        }

    # ---------------------------------------------------------
    # 2. Lecture sécurisée des indicateurs
    # ---------------------------------------------------------
    def dernier(nom, defaut=0.0):
        try:
            valeur = float(ind[nom].iloc[-1])
            return valeur if np.isfinite(valeur) else defaut
        except Exception:
            return defaut

    prix = dernier("close")
    ema20 = dernier("ema20", prix)
    ema50 = dernier("ema50", prix)
    ema200 = dernier("ema200", prix)
    rsi = dernier("rsi", 50)
    momentum = dernier("momentum")
    macd = dernier("macd")
    macd_signal = dernier("signal")
    atr = dernier("atr", prix * 0.01)

    biais = strategie.get("biais", "Neutre")
    qualite = int(setup.get("qualite", 50))
    confluence = int(setup.get("confluence", 0))

    # ---------------------------------------------------------
    # 3. Score de confirmation du scénario
    # ---------------------------------------------------------
    confirmations = 0

    if biais == "Haussier":

        if ema20 > ema50:
            confirmations += 1

        if ema50 > ema200:
            confirmations += 1

        if prix > ema200:
            confirmations += 1

        if momentum > 0:
            confirmations += 1

        if macd > macd_signal:
            confirmations += 1

        if 45 <= rsi <= 68:
            confirmations += 1

    elif biais == "Baissier":

        if ema20 < ema50:
            confirmations += 1

        if ema50 < ema200:
            confirmations += 1

        if prix < ema200:
            confirmations += 1

        if momentum < 0:
            confirmations += 1

        if macd < macd_signal:
            confirmations += 1

        if 32 <= rsi <= 55:
            confirmations += 1

    # ---------------------------------------------------------
    # 4. Probabilité du scénario principal
    # ---------------------------------------------------------
    probabilite_principale = (
        35
        + (qualite * 0.35)
        + (confluence * 0.15)
        + (confirmations * 2)
    )

    probabilite_principale = int(
        max(35, min(85, probabilite_principale))
    )

    # ---------------------------------------------------------
    # 5. Scénario adverse
    # ---------------------------------------------------------
    probabilite_adverse = int(
        max(8, min(45, 100 - probabilite_principale))
    )

    # ---------------------------------------------------------
    # 6. Scénario neutre
    # ---------------------------------------------------------
    probabilite_neutre = max(
        5,
        100 - probabilite_principale - probabilite_adverse
    )

    # ---------------------------------------------------------
    # 7. Conditions du scénario principal
    # ---------------------------------------------------------
    if biais == "Haussier":

        condition_principale = (
            f"Maintien du prix au-dessus de {ema50:,.4f} "
            f"avec momentum positif et maintien de la structure haussière."
        )

        condition_adverse = (
            f"Perte de {ema50:,.4f} suivie d'une détérioration du momentum "
            f"et d'un affaiblissement de la structure haussière."
        )

        direction_principale = "🟢 Poursuite haussière"
        direction_adverse = "🔴 Invalidation haussière"

    elif biais == "Baissier":

        condition_principale = (
            f"Maintien du prix sous {ema50:,.4f} "
            f"avec momentum négatif et maintien de la structure baissière."
        )

        condition_adverse = (
            f"Reprise de {ema50:,.4f} accompagnée d'un momentum positif "
            f"et d'un affaiblissement de la structure baissière."
        )

        direction_principale = "🔴 Poursuite baissière"
        direction_adverse = "🟢 Invalidation baissière"

    else:

        direction_principale = "↔️ Consolidation"
        direction_adverse = "⚠️ Mouvement imprévisible"

        condition_principale = (
            "Le marché reste sans direction dominante et évolue dans une zone "
            "de consolidation."
        )

        condition_adverse = (
            "Une accélération soudaine du prix peut provoquer une sortie "
            "de la zone actuelle."
        )

    # ---------------------------------------------------------
    # 8. Scénario neutre
    # ---------------------------------------------------------
    condition_neutre = (
        f"Le prix oscille autour des niveaux actuels sans confirmation "
        f"suffisante pour poursuivre le mouvement."
    )

    # ---------------------------------------------------------
    # 9. Ajustement selon l'ATR
    # ---------------------------------------------------------
    atr_pct = (atr / prix * 100) if prix > 0 else 0

    if atr_pct > 5:
        condition_adverse += (
            " La volatilité élevée augmente le risque de mouvements brusques."
        )

    # ---------------------------------------------------------
    # 10. Décision globale
    # ---------------------------------------------------------
    if probabilite_principale >= 70 and qualite >= 75:
        decision = "SCENARIO_PRINCIPAL_FORT"
    elif probabilite_principale >= 60:
        decision = "SCENARIO_PRINCIPAL"
    else:
        decision = "ATTENDRE_CONFIRMATION"
    # ---------------------------------------------------------
    # 11. Retour des scénarios
    # ---------------------------------------------------------
    probabilite_adverse = max(0, 100 - probabilite_principale)
    probabilite_neutre = 0

    return {
        "principal": {
            "direction": direction_principale,
            "probabilite": round(probabilite_principale, 1),
            "condition": condition_principale
        },
        "adverse": {
            "direction": direction_adverse,
            "probabilite": round(probabilite_adverse, 1),
            "condition": condition_adverse
        },
        "neutre": {
            "direction": "↔️ Neutre",
            "probabilite": probabilite_neutre,
            "condition": condition_neutre
        },
        "decision": decision
    } 

# ============================================================
# 🛡️ GESTIONNAIRE DE RISQUE — PREDITRADE AI V1
# ============================================================
def calculer_risque_trade(plan, capital=10000, risque_pct=1.0):
    if plan["statut"]!= "TRADE":
        return {"statut": "NO_TRADE", "capital": capital, "risque_pct": risque_pct, "risque_montant": 0, "distance_sl": 0, "taille_position": 0}
    entree = float(plan["entree"])
    stop_loss = float(plan["stop_loss"])
    distance_sl = abs(entree - stop_loss)
    if distance_sl <= 0:
        return {"statut": "NO_TRADE", "capital": capital, "risque_pct": risque_pct, "risque_montant": 0, "distance_sl": 0, "taille_position": 0}
    risque_montant = capital * (risque_pct / 100)
    taille_position = risque_montant / distance_sl
    return {"statut": "TRADE", "capital": capital, "risque_pct": risque_pct, "risque_montant": risque_montant, "distance_sl": distance_sl, "taille_position": taille_position}

def analyser_multi_timeframe(symbole, categorie):
   """
   Analyse Multi-Timeframe de PrediTrade AI.

   Timeframes :
   - 15M : court terme
   - 1H  : intraday
   - 4H  : tendance principale
   - 1D  : contexte général

   Le PrediScore de chaque timeframe est calculé
   par la fonction officielle prediscore().
   """

   # =====================================================
   # CONFIGURATION DES TIMEFRAMES
   # =====================================================

   timeframes = {
      "15M": "15m",
      "1H": "1h",
      "4H": "4h",
      "1D": "1d"
   }

   resultats = []
   scores = []

   # =====================================================
   # ANALYSE DE CHAQUE TIMEFRAME
   # =====================================================

   for nom_tf, intervalle in timeframes.items():

      try:

         # -------------------------------------------------
         # CHARGEMENT DES DONNÉES
         # -------------------------------------------------

         df_tf = charger_donnees(
               symbole,
               categorie,
               interval=intervalle
         )

         if df_tf is None or df_tf.empty:
               continue

         # -------------------------------------------------
         # VÉRIFICATION DES DONNÉES
         # -------------------------------------------------

         if len(df_tf) < 50:
               continue

         # -------------------------------------------------
         # CALCUL DES INDICATEURS
         # -------------------------------------------------

         ind_tf = indicateurs(df_tf)

         if ind_tf is None:
               continue

         # -------------------------------------------------
         # CALCUL DU VRAI PREDITRADE SCORE
         # -------------------------------------------------

         try:

               score_tf, signal_tf, confiance_tf = prediscore(
                  ind_tf
               )

               score_tf = float(score_tf)

         except Exception:

               continue

         # -------------------------------------------------
         # SÉCURISATION DU SCORE
         # -------------------------------------------------

         score_tf = max(
               0.0,
               
            
         min(100.0, score_tf)
         )

         # -------------------------------------------------
         # SÉCURISATION DU SIGNAL
         # -------------------------------------------------

         if signal_tf is None:
               signal_tf = "NEUTRE"

         signal_tf = str(
               signal_tf
         )

         # -------------------------------------------------
         # DÉTERMINATION DU BIAIS
         # -------------------------------------------------

         if score_tf >= 80:

               biais_tf = "Haussier"

         elif score_tf >= 70:

               biais_tf = "Haussier"

         elif score_tf >= 55:

               biais_tf = "Neutre"

         elif score_tf >= 40:

               biais_tf = "Prudent"

         else:

               biais_tf = "Baissier"

         # -------------------------------------------------
         # AJUSTEMENT DU BIAIS SELON LE SIGNAL
         # -------------------------------------------------

         if "ACHAT" in signal_tf.upper():

               biais_tf = "Haussier"

         elif "VENTE" in signal_tf.upper():

               biais_tf = "Baissier"

         elif (
               "ATTENDRE" in signal_tf.upper()
               or "NEUTRE" in signal_tf.upper()
         ):

               biais_tf = "Neutre"

         # -------------------------------------------------
         # ENREGISTREMENT
         # -------------------------------------------------

         resultats.append(
               {
                  "timeframe": nom_tf,
                  "interval": intervalle,
                  "score": round(
                     score_tf,
                     1
                  ),
                  "signal": signal_tf,
                  "biais": biais_tf,
                  "confiance": confiance_tf
               }
         )

         scores.append(
               score_tf
         )

      except Exception:

         # Un timeframe défaillant ne doit pas
         # empêcher les autres de fonctionner.
         continue

   # =====================================================
   # AUCUNE DONNÉE DISPONIBLE
   # =====================================================

   if not scores:

      return {
         "resultats": [],
         "concordance": "⚪ DONNÉES INSUFFISANTES",
         "biais": "Neutre",
         "force": 0,
         "score_global": 0,
         "etat_global": "DONNÉES INSUFFISANTES",
         "confiance": "Faible",
         "timeframes_analyses": 0,
         "timeframes_total": 4,
         "achats": 0,
         "ventes": 0,
         "neutres": 0
      }

   # =====================================================
   # SCORE GLOBAL MULTI-TIMEFRAME
   # =====================================================

   score_global = round(
      sum(scores) / len(scores),
      1
   )

   # =====================================================
   # COMPTAGE DES SIGNAUX
   # =====================================================

   achats = sum(
      1
      for resultat in resultats
      if resultat["signal"].upper()
      in [
         "ACHAT",
         "ACHAT FORT"
      ]
      or "ACHAT" in resultat["signal"].upper()
   )

   ventes = sum(
      1
      for resultat in resultats
      if (
         resultat["signal"].upper() == "VENTE"
         or "VENTE" in resultat["signal"].upper()
      )
   )

   neutres = (
      len(resultats)
      - achats
      - ventes
   )

   # Sécurité
   neutres = max(
      0,
      neutres
   )

   # =====================================================
   # BIAIS GLOBAL
   # =====================================================

   if achats > ventes:

      biais = "Haussier"

      force = round(
         (achats / len(resultats)) * 100
      )

   elif ventes > achats:

      biais = "Baissier"

      force = round(
         (ventes / len(resultats)) * 100
      )

   else:

      biais = "Mixte"
      force = 50

   # =====================================================
   # CONCORDANCE
   # =====================================================

   if len(resultats) == 1:

      concordance = "🟡 MODÉRÉE"

   elif achats == len(resultats):

      concordance = "🟢 TRÈS FORTE"

   elif ventes == len(resultats):

      concordance = "🔴 TRÈS FORTE"

   elif achats > ventes:

      concordance = "🟡 HAUSSIÈRE"

   elif ventes > achats:

      concordance = "🟠 BAISSIÈRE"

   else:

      concordance = "🟠 MIXTE"

   # =====================================================
   # NIVEAU DE CONFIANCE MTF
   # =====================================================

   if len(resultats) < 2:

      confiance = "Faible"

   elif len(resultats) == 2:

      confiance = "Modérée"

   elif len(resultats) == 3:

      confiance = "Bonne"

   else:

      confiance = "Élevée"

   # =====================================================
   # ÉTAT GLOBAL
   # =====================================================

   if score_global >= 80:

      etat_global = "ACHAT FORT"

   elif score_global >= 70:

      etat_global = "ACHAT"

   elif score_global >= 55:

      etat_global = "ATTENDRE"

   elif score_global >= 40:

      etat_global = "PRUDENCE"

   else:

      etat_global = "VENTE"

   # =====================================================
  # RÉSULTAT FINAL
   # =====================================================

   return {
      "resultats": resultats,

      "concordance": concordance,

      "biais": biais,

      "force": force,

      "score_global": score_global,

      "etat_global": etat_global,

      "confiance": confiance,

      "timeframes_analyses": len(resultats),

      "timeframes_total": 4,

      "achats": achats,

      "ventes": ventes,

      "neutres": neutres
         }                                                                   
