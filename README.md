# PrediTrade AI

PrediTrade AI est un assistant d'analyse des marchés financiers conçu pour les débutants.

## Mission

Aider les utilisateurs à comprendre les marchés avant d'investir.

## Fonctionnalités Alpha 1.0

- Création de compte
- Connexion
- Dashboard
- PrediScore™
- Assistant IA
- Historique des analyses

## Vision

Comprendre avant d'investir.

## Statut

Projet en développement.

## Structure du code

```
app.py                  point d'entrée (streamlit run app.py) : session, menu, en-tête, choix de la page
preditrade/             fonctions de l'application, un module par domaine
  config.py             constantes (version, actifs suivis, avertissement légal)
  style.py              feuille de style du thème
  interface.py          montants, logo, navigation, carte verdict
  base_de_donnees.py    connexion PostgreSQL et création des tables
  reglages.py           réglages de l'Administration, Premium, quotas
  comptes.py            comptes, mots de passe, codes e-mail, sessions, essai
  donnees_utilisateur.py compte démo, historique, état persistant
  marche.py             données de marché (proxy)
  analyse.py            indicateurs, PrediScore, techniques, plans de trade
  backtest.py           backtest des stratégies
  notifications.py      alertes, notifications, push Firebase
  assistant.py          assistant IA (Gemini)
  paiements.py          paiements CamPay
  plateformes.py        connexion Binance (lecture seule)
  vues/                 une page par fichier, chacune expose afficher()
surveillance_alertes.py surveillance automatique (minuteur systemd)
```

## Tests

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

Les tests de calcul et de comptes tournent sans base de données. Le test de démarrage de l'application a besoin d'une base PostgreSQL **de test** (jamais celle de production) :

```bash
TEST_DATABASE_URL=postgresql://... python -m pytest
```
