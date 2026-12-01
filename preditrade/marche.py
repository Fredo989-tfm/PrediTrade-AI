"""Données de marché : prix, baleines, bougies via le proxy."""
import streamlit as st
import requests
import urllib.parse
import pandas as pd


PROXY="https://preditrade-proxy.fredoblong6.workers.dev"

def proxy_url(target_url): return f"{PROXY}?url={urllib.parse.quote(target_url, safe='')}"

# --- DETECTEUR DE BALEINES - FONCTIONS ---

def get_prix_btc():
    try:
        import requests

        url = (
            "https://fapi.binance.com/fapi/v1/klines"
            "?symbol=BTCUSDT&interval=15m&limit=100"
        )

        data = requests.get(
            url,
            timeout=5
        ).json()

        prix = float(data[-1][4])

        return prix

    except Exception:
        return None

def check_baleine():
    prix = get_prix_btc()

    if prix:
        print(f"BTC Prix actuel: {prix}")
        return prix

    else:
        print("Erreur connexion Binance")
        return None

def get_whale_alert():
    try:
        import requests

        url = (
            "https://api.binance.com/api/v3/ticker/24hr"
            "?symbol=BTCUSDT"
        )

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        d = requests.get(
            url,
            headers=headers,
            timeout=5
        ).json()

        volume = float(
            d["quoteVolume"]
        )

        if volume > 20000000000:
            return (
                f"🚨 ACTIVITÉ BALEINE : "
                f"Volume 24h = {volume / 1e9:.1f} Milliards $"
            )

        else:
            return (
                f"✅ Volume normal : "
                f"Volume 24h = {volume / 1e9:.1f} Milliards $"
            )

    except Exception:
        return "Volume indisponible"

@st.cache_data(ttl=300, show_spinner=False)
def charger_donnees(symbol, asset_type, interval="4h"):
    try:
        # =====================================================
        # NORMALISATION DU SYMBOLE
        # =====================================================
        if "(" in symbol and ")" in symbol:
            symbol = symbol.split("(")[-1].split(")")[0].strip()

        # =====================================================
        # INTERVALLES AUTORISÉS
        # =====================================================
        intervalles_valides = ["15m", "1h", "4h", "1d"]

        if interval not in intervalles_valides:
            interval = "4h"

        # =====================================================
        # CRYPTO — BINANCE
        # =====================================================
        if asset_type == "Crypto":

            try:
                bs = f"{symbol}USDT"

                url_binance = proxy_url(
                    f"https://data-api.binance.vision/api/v3/klines"
                    f"?symbol={bs}"
                    f"&interval={interval}"
                    f"&limit=500"
                )

                r = requests.get(
                    url_binance,
                    timeout=15
                )

                if r.ok:
                    data = r.json()

                    if isinstance(data, list) and len(data) > 0:

                        df = pd.DataFrame(data)

                        df = df.iloc[:, :6]

                        df.columns = [
                            "timestamp",
                            "Open",
                            "High",
                            "Low",
                            "Close",
                            "Volume"
                        ]

                        for col in [
                            "Open",
                            "High",
                            "Low",
                            "Close",
                            "Volume"
                        ]:
                            df[col] = pd.to_numeric(
                                df[col],
                                errors="coerce"
                            )

                        df["timestamp"] = pd.to_datetime(
                            df["timestamp"],
                            unit="ms",
                            errors="coerce"
                        )

                        df = df.dropna(
                            subset=[
                                "Open",
                                "High",
                                "Low",
                                "Close"
                            ]
                        )

                        df = df.set_index("timestamp")
                        df = df.sort_index()

                        if len(df) >= 220:
                            return df

            except Exception:
                pass

        # =====================================================
        # YAHOO FINANCE
        # =====================================================

        ymap = {
            "EURUSD": "EURUSD=X",
            "GBPUSD": "GBPUSD=X",
            "USDJPY": "USDJPY=X",
            "USDCHF": "USDCHF=X",
            "AUDUSD": "AUDUSD=X",
            "USDCAD": "USDCAD=X",
            "XAU": "GC=F",
            "WTI": "CL=F",
            "BRENT": "BZ=F",
            "XAG": "SI=F"
        }

        ys = ymap.get(symbol, symbol)

        if asset_type == "Crypto":
            ys = f"{symbol}-USD"

        # =====================================================
        # PÉRIODE YAHOO SELON LE TIMEFRAME
        # =====================================================

        if interval == "15m":
            range_yahoo = "60d"

        elif interval == "1h":
            range_yahoo = "730d"

        elif interval == "4h":
            range_yahoo = "2y"

        else:
            range_yahoo = "2y"

        url = (
            f"https://query1.finance.yahoo.com/v8/finance/chart/"
            f"{ys}"
            f"?range={range_yahoo}"
            f"&interval={interval}"
        )

        headers = {
            "User-Agent": "Mozilla/5.0"
        }

        r = requests.get(
            url,
            headers=headers,
            timeout=15
        )

        if not r.ok:
            return pd.DataFrame()

        data = r.json()

        result = data.get(
            "chart",
            {}
        ).get(
            "result"
        )

        if not result:
            return pd.DataFrame()

        result = result[0]

        timestamps = result.get("timestamp")

        quotes = result.get(
            "indicators",
            {}
        ).get(
            "quote",
            [{}]
        )[0]

        if not timestamps or not quotes:
            return pd.DataFrame()

        df = pd.DataFrame({
            "Open": quotes.get("open", []),
            "High": quotes.get("high", []),
            "Low": quotes.get("low", []),
            "Close": quotes.get("close", []),
            "Volume": quotes.get("volume", [])
        })

        df["timestamp"] = pd.to_datetime(
            timestamps,
            unit="s",
            errors="coerce"
        )

        for col in [
            "Open",
            "High",
            "Low",
            "Close",
            "Volume"
        ]:
            df[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            )

        df = df.dropna(
            subset=[
                "Open",
                "High",
                "Low",
                "Close"
            ]
        )

        df = df.set_index("timestamp")
        df = df.sort_index()

        # =====================================================
        # VALIDATION DES DONNÉES
        # =====================================================

        if len(df) < 220:
            return pd.DataFrame()

        return df

    except Exception:
        return pd.DataFrame()
