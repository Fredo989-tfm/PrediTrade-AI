import requests

def detecter_baleines(symbol="BTCUSDT", seuil_usd=100000, limite=200):
    """
    Détecte les mouvements de baleines sur Binance
    """
    try:
        url = "https://api.binance.com/api/v3/trades"
        params = {"symbol": symbol, "limit": limite}
        r = requests.get(url, params=params, timeout=10)
        trades = r.json()

        gros_achats = 0
        grosses_ventes = 0
        volume_achat = 0
        volume_vente = 0

        for t in trades:
            valeur = float(t["price"]) * float(t["qty"])
            if valeur >= seuil_usd:
                if t["isBuyerMaker"]:
                    grosses_ventes += 1
                    volume_vente += valeur
                else:
                    gros_achats += 1
                    volume_achat += valeur

        total = volume_achat + volume_vente
        if total == 0:
            return {"score": 50, "biais": "Neutre", "pression_achat": 50, "achats": 0, "ventes": 0}

        pression_achat = volume_achat / total * 100

        if pression_achat >= 65:
            biais = "Haussier"
            score = 75
        elif pression_achat <= 35:
            biais = "Baissier"
            score = 25
        else:
            biais = "Neutre"
            score = 50

        return {
            "score": score,
            "biais": biais,
            "pression_achat": round(pression_achat, 1),
            "achats": gros_achats,
            "ventes": grosses_ventes,
        }
    except Exception:
        return {"score": 50, "biais": "Neutre", "pression_achat": 50, "achats": 0, "ventes": 0}
