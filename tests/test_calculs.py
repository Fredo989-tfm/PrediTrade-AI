"""Tests des calculs du moteur d'analyse : indicateurs, PrediScore, gestion du risque."""
import numpy as np
import pandas as pd
import pytest

from conftest import serie_prix


def test_indicateurs_presents(calculs):
    ind = calculs["indicateurs"](serie_prix())
    for cle in ("close", "ema20", "ema50", "ema200", "rsi", "macd", "signal",
                "histogram", "momentum", "volatility", "atr"):
        assert cle in ind
        assert len(ind[cle]) == 300


def test_ema_identique_a_pandas(calculs):
    df = serie_prix()
    ind = calculs["indicateurs"](df)
    for span in (20, 50, 200):
        attendu = df["Close"].ewm(span=span, adjust=False).mean()
        pd.testing.assert_series_equal(ind[f"ema{span}"], attendu, check_names=False)


def test_rsi_entre_0_et_100(calculs):
    rsi = calculs["indicateurs"](serie_prix(bruit=2.0))["rsi"].dropna()
    assert len(rsi) > 0
    assert rsi.between(0, 100).all()


def test_rsi_tendance_purement_haussiere_vaut_100(calculs):
    close = np.linspace(100, 200, 300)
    df = pd.DataFrame({"Close": close, "High": close * 1.01, "Low": close * 0.99})
    assert calculs["indicateurs"](df)["rsi"].iloc[-1] == pytest.approx(100.0)


def test_rsi_tendance_purement_baissiere_vaut_0(calculs):
    close = np.linspace(200, 100, 300)
    df = pd.DataFrame({"Close": close, "High": close * 1.01, "Low": close * 0.99})
    assert calculs["indicateurs"](df)["rsi"].iloc[-1] == pytest.approx(0.0)


def test_macd_histogramme_coherent(calculs):
    ind = calculs["indicateurs"](serie_prix())
    pd.testing.assert_series_equal(ind["histogram"], ind["macd"] - ind["signal"], check_names=False)


def test_atr_egal_a_l_ecart_constant(calculs):
    close = pd.Series([100.0] * 50)
    df = pd.DataFrame({"Close": close, "High": close + 2, "Low": close - 2})
    assert calculs["indicateurs"](df)["atr"].iloc[-1] == pytest.approx(4.0)


def test_prediscore_donnees_insuffisantes(calculs):
    ind = calculs["indicateurs"](serie_prix(n=100))
    assert calculs["prediscore"](ind) == (50, "🟡 ATTENDRE", "Faible")


def test_prediscore_borne_entre_0_et_100(calculs):
    for graine in range(5):
        for tendance in (-0.5, 0.0, 0.5):
            score, signal, confiance = calculs["prediscore"](
                calculs["indicateurs"](serie_prix(tendance=tendance, graine=graine))
            )
            assert 0 <= score <= 100
            assert isinstance(signal, str) and signal


def test_prediscore_hausse_superieur_a_baisse(calculs):
    hausse = calculs["prediscore"](calculs["indicateurs"](serie_prix(tendance=0.5, bruit=0.5)))
    baisse = calculs["prediscore"](calculs["indicateurs"](serie_prix(tendance=-0.5, bruit=0.5)))
    assert hausse[0] > baisse[0]
    assert "ACHAT" in hausse[1]
    assert "VENTE" in baisse[1]


def test_risque_taille_de_position(calculs):
    plan = {"statut": "TRADE", "entree": 100, "stop_loss": 95}
    r = calculs["calculer_risque_trade"](plan, capital=10000, risque_pct=1.0)
    assert r["risque_montant"] == pytest.approx(100)
    assert r["distance_sl"] == pytest.approx(5)
    assert r["taille_position"] == pytest.approx(20)


@pytest.mark.parametrize("plan", [
    {"statut": "NO_TRADE"},
    {"statut": "TRADE", "entree": 100, "stop_loss": 100},
])
def test_risque_sans_trade(calculs, plan):
    r = calculs["calculer_risque_trade"](plan)
    assert r["statut"] == "NO_TRADE"
    assert r["taille_position"] == 0
