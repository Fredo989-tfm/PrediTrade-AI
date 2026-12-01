"""Notifications, alertes et envoi push (Firebase)."""
import streamlit as st
import requests
import hashlib
from datetime import datetime

from preditrade.analyse import (
    generer_plan_trade,
    indicateurs,
    prediscore,
    selectionner_approche,
    selectionner_technique,
)
from preditrade.base_de_donnees import get_db_connection
from preditrade.config import ASSETS
from preditrade.marche import charger_donnees


FIREBASE_FUNCTIONS="https://europe-west1-preditrade-ai-3edb0.cloudfunctions.net"

def firebase_request(function_name, data):
    try:
        r=requests.post(f"{FIREBASE_FUNCTIONS}/{function_name}", json=data, timeout=15)
        try: return r.json()
        except: return {"success": False, "error": r.text[:200]}
    except Exception as e:
        return {"success": False, "error": str(e)}

# ============================================================
# NOTIFICATIONS PUSH (application Android, Firebase Cloud Messaging)
# ============================================================
@st.cache_resource(show_spinner=False)
def _firebase_app():
    """Initialise Firebase Admin avec le secret [firebase_service_account]. None si absent."""
    try:
        import firebase_admin
        from firebase_admin import credentials
        compte = st.secrets.get("firebase_service_account")
        if not compte:
            return None
        compte = dict(compte)
        if "private_key" in compte:
            compte["private_key"] = compte["private_key"].replace("\\n", "\n")
        try:
            return firebase_admin.get_app("preditrade")
        except ValueError:
            return firebase_admin.initialize_app(credentials.Certificate(compte), name="preditrade")
    except Exception as e:
        print(f"Firebase non configuré : {e}")
        return None

def enregistrer_jeton_push(email, token):
    maintenant = datetime.now().isoformat()
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO push_tokens (token, email, created_at, updated_at) VALUES (%s, %s, %s, %s)
                ON CONFLICT (token) DO UPDATE SET email = EXCLUDED.email, updated_at = EXCLUDED.updated_at
                """,
                (token, email.strip().lower(), maintenant, maintenant)
            )

def supprimer_jeton_push(token):
    if not token:
        return
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM push_tokens WHERE token = %s", (token,))

def envoyer_push(email, titre, message):
    """Envoie une notification à tous les téléphones de l'utilisateur. Retourne le nombre d'envois réussis."""
    app_firebase = _firebase_app()
    if not app_firebase or not email:
        return 0
    try:
        from firebase_admin import messaging
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT token FROM push_tokens WHERE email = %s", (email.strip().lower(),))
                jetons = [ligne[0] for ligne in cur.fetchall()]
        if not jetons:
            return 0
        reponse = messaging.send_each_for_multicast(
            messaging.MulticastMessage(
                tokens=jetons,
                notification=messaging.Notification(title=titre, body=message),
                android=messaging.AndroidConfig(priority="high"),
            ),
            app=app_firebase,
        )
        # Les jetons des applications désinstallées sont retirés
        for jeton, resultat in zip(jetons, reponse.responses):
            if not resultat.success and isinstance(
                resultat.exception, (messaging.UnregisteredError, messaging.SenderIdMismatchError)
            ):
                supprimer_jeton_push(jeton)
        return reponse.success_count
    except Exception as e:
        print(f"Erreur envoi push : {e}")
        return 0

# --- FIN FONCTIONS DÉTECTEUR DE BALEINES ---

def initialiser_notifications():
    if "notifications" not in st.session_state: st.session_state.notifications=[]
    if "notification_preferences" not in st.session_state: st.session_state.notification_preferences={"enabled":True,"threshold":75,"assets":["Bitcoin (BTC)","Ethereum (ETH)","NVIDIA (NVDA)"],"buy_strong":True,"buy":True,"sell":False}

def ajouter_notification(
    actif,
    score,
    signal,
    confiance,
    technique="",
    qualite=0,
    approche="",
    levier="0x",
    raison="",
    niveau=""
):
    initialiser_notifications()

    notifications = st.session_state.notifications

    # =====================================================
    # ANTI-SPAM INTELLIGENT
    # =====================================================

    for ancienne in reversed(notifications):

        if ancienne.get("actif") != actif:
            continue

        ancien_score = ancienne.get("score", score)
        ancien_signal = ancienne.get("signal", signal)

        variation = score - ancien_score

        # Même signal + petite variation :
        # on ne crée PAS une nouvelle notification.
        if (
            ancien_signal == signal
            and abs(variation) < 5
        ):
            return False

        break

    # =====================================================
    # ÉTAT DE L'ALERTE
    # =====================================================

    etat = "🆕 NOUVELLE"

    if notifications:

        for ancienne in reversed(notifications):

            if ancienne.get("actif") != actif:
                continue

            ancien_score = ancienne.get("score", score)
            variation = score - ancien_score

            if variation >= 5:
                etat = "📈 RENFORCÉE"

            elif variation <= -5:
                etat = "📉 AFFAIBLIE"

            else:
                etat = "🔁 STABLE"

            break

    # =====================================================
    # NOUVELLE NOTIFICATION
    # =====================================================

    n = {
        "id": hashlib.md5(
            f"{actif}-{score}-{signal}-{datetime.now().strftime('%Y%m%d%H%M%S')}".encode()
        ).hexdigest(),

        "actif": actif,
        "score": score,
        "signal": signal,
        "confiance": confiance,

        "technique": technique,
        "qualite": qualite,

        "approche": approche,
        "levier": levier,

        "raison": raison,
        "niveau": niveau,

        "etat": etat,
        "variation": variation if 'variation' in locals() else 0,

        "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

        "lu": False
    }

    notifications.append(n)

    # Notification sur le téléphone pour les alertes urgentes et importantes
    if niveau in ("🔴 URGENTE", "🟠 IMPORTANTE"):
        envoyer_push(
            st.session_state.get("user_email", ""),
            f"{niveau} · {actif}",
            f"{signal} · PrediScore {score}/100 · Confiance {confiance}",
        )

    # Maximum 50 notifications
    if len(notifications) > 50:
        st.session_state.notifications = notifications[-50:]

    return n

def scanner_notifications_complet():
    initialiser_notifications()
    pref = st.session_state.notification_preferences

    if not pref.get("enabled", True):
        return []

    al = []
    alertes_existantes = st.session_state.get("notifications", [])

    def trouver_alerte_existante(actif):
        for alerte in alertes_existantes:
            if alerte.get("actif") == actif:
                return alerte
        return None

    ordre_confiance = [
        "Faible",
        "Moyenne",
        "Élevée",
        "Très élevée"
    ]

    confiance_min = pref.get("min_confidence", "Moyenne")
    qualite_min = pref.get("min_quality", 60)
    seuil_score = pref.get("threshold", 75)

    for nom in pref.get("assets", []):

        ancienne_alerte = trouver_alerte_existante(nom)

        cat = None
        sym = None

        for c, a in ASSETS.items():
            if nom in a:
                cat = c
                sym = a[nom]
                break

        if not sym:
            continue

        try:
            df = charger_donnees(sym, cat)

            if df.empty:
                continue

            ind = indicateurs(df)
            score, signal, conf = prediscore(ind)

            # ==========================================
            # FILTRE CONFIANCE
            # ==========================================

            if conf in ordre_confiance:
                if ordre_confiance.index(conf) < ordre_confiance.index(confiance_min):
                    continue

            # ==========================================
            # FILTRE PREDISCORE
            # ==========================================

            if score < seuil_score:
                continue

            # ==========================================
            # TECHNIQUE
            # ==========================================

            strategie = selectionner_technique(
                ind,
                score,
                signal
            )

            qualite = strategie.get("qualite", 0)

            # ==========================================
            # FILTRE QUALITÉ
            # ==========================================

            if qualite < qualite_min:
                continue

            # ==========================================
            # ÉVOLUTION DE L'ALERTE
            # ==========================================

            variation_score = 0

            if ancienne_alerte:
                variation_score = score - ancienne_alerte.get(
                    "score",
                    score
                )

            etat_alerte = "🆕 NOUVELLE"

            if ancienne_alerte:

                if variation_score >= 5:
                    etat_alerte = "📈 RENFORCÉE"

                elif variation_score <= -5:
                    etat_alerte = "📉 AFFAIBLIE"

                else:
                    etat_alerte = "🔁 STABLE"

            # ==========================================
            # PLAN DE TRADE
            # ==========================================

            plan = generer_plan_trade(
                ind,
                strategie
            )

            if plan.get("statut") != "TRADE":
                continue

            if "ATTENDRE" in signal:
                continue

            # ==========================================
            # APPROCHE
            # ==========================================

            approche = selectionner_approche(
                ind,
                score,
                strategie,
                plan
            )
            niveau_urgence = niveau_urgence_alerte(
            score,
            conf,
            qualite
            )

            # ==========================================
            # AUTORISATION DE L'ALERTE
            # ==========================================

            aut = False

            if (
                "ACHAT FORT" in signal
                and pref.get("buy_strong", True)
            ):
                aut = True

            elif (
                signal == "🟢 ACHAT"
                and pref.get("buy", True)
            ):
                aut = True

            elif (
                "VENTE" in signal
                and pref.get("sell", False)
            ):
                aut = True

            if not aut:
                continue

            # ==========================================
            # CRÉATION DE LA NOTIFICATION
            # ==========================================

            notification = ajouter_notification(
                nom,
                score,
                signal,
                conf,
                strategie.get("nom", "Pas de trade"),
                qualite,
                approche.get("approche", "ATTENDRE"),
                approche.get("levier", "0x"),
                approche.get("raison", ""),
                niveau_urgence
            )

            if notification:

                al.append({
                    "Actif": nom,
                    "Score": score,
                    "État": etat_alerte,
                    "Variation": variation_score,
                    "Signal": signal,
                    "Confiance": conf,
                    "Technique": strategie.get(
                        "nom",
                        "Pas de trade"
                    ),
                    "Qualité": qualite,
                    "Approche": approche.get(
                        "approche",
                        "ATTENDRE"
                    ),
                    "Levier": approche.get(
                        "levier",
                        "0x"
                    ),
                    "Raison": approche.get(
                        "raison",
                        ""
                    ),
                    "Niveau": niveau_urgence
                })

        except Exception:
            continue

    return al

def niveau_urgence_alerte(score, confiance, qualite):
    if score >= 90 and confiance == "Très élevée" and qualite >= 85:
        return "🔴 URGENTE"

    if score >= 80 and confiance in ("Élevée", "Très élevée") and qualite >= 75:
        return "🟠 IMPORTANTE"

    return "🟢 SURVEILLANCE"
