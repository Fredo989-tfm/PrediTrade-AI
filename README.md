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

## Tests

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest
```

Les tests de calcul et de comptes tournent sans base de données. Le test de démarrage de l'application a besoin d'une base PostgreSQL **de test** (jamais celle de production) :

```bash
TEST_DATABASE_URL=postgresql://... python -m pytest
```
