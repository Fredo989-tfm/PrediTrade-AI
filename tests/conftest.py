"""Outils communs aux tests de PrediTrade AI.

Les fonctions de l'application sont dans le paquet preditrade/ (un module par
domaine). Certaines utilisent Streamlit (cache, session) : pour les tester sans
lancer l'application, on extrait uniquement les fonctions voulues des fichiers source.
"""
import ast
import hashlib
import hmac
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PAQUET = Path(__file__).resolve().parent.parent / "preditrade"
_ARBRES = [(f, ast.parse(f.read_text(encoding="utf-8"))) for f in sorted(PAQUET.glob("*.py"))]


def charger_fonctions(*noms, **globales):
    """Retourne un espace de noms contenant les fonctions demandées de preditrade/."""
    ns = {"np": np, "pd": pd, "datetime": datetime, "timedelta": timedelta,
          "hashlib": hashlib, "hmac": hmac}
    ns.update(globales)
    trouvees = set()
    for fichier, arbre in _ARBRES:
        for noeud in arbre.body:
            if isinstance(noeud, ast.FunctionDef) and noeud.name in noms:
                noeud.decorator_list = []
                exec(compile(ast.Module([noeud], []), str(fichier), "exec"), ns)
                trouvees.add(noeud.name)
    manquantes = set(noms) - trouvees
    assert not manquantes, f"Fonctions introuvables dans preditrade/ : {manquantes}"
    return ns


def serie_prix(n=300, tendance=0.0, bruit=1.0, depart=100.0, graine=1):
    """Données OHLC synthétiques : tendance en % par bougie, bruit en %."""
    rng = np.random.default_rng(graine)
    rendements = tendance / 100 + rng.normal(0, bruit / 100, n)
    close = depart * np.cumprod(1 + rendements)
    high = close * (1 + np.abs(rng.normal(0, 0.003, n)))
    low = close * (1 - np.abs(rng.normal(0, 0.003, n)))
    open_ = np.concatenate([[depart], close[:-1]])
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close})


@pytest.fixture
def calculs():
    return charger_fonctions("indicateurs", "prediscore", "calculer_risque_trade")
