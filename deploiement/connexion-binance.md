# Connexion Binance (lecture seule)

Chaque utilisateur peut relier son compte Binance depuis la page **Plateformes** pour voir son
solde réel (compte Spot et Simple Earn) dans PrediTrade et sur le tableau de bord en mode **Réel**.

## Sécurité

- L'utilisateur crée lui-même une **clé API Binance en lecture seule**.
- PrediTrade vérifie la clé auprès de Binance avant de l'enregistrer et **la refuse** si elle
  autorise les retraits, les transferts ou le trading.
- La clé et le secret sont **chiffrés** (Fernet / AES) dans la table `platform_connections`.
  Ils ne sont jamais écrits en clair, ni dans la base ni dans le dépôt.
- « Déconnecter Binance » efface la clé de la base.

## Installation sur le serveur (une seule fois)

1. Installer la nouvelle dépendance :

   ```bash
   cd /opt/preditrade
   .venv/bin/pip install -r requirements.txt
   ```

2. Générer la clé de chiffrement :

   ```bash
   .venv/bin/python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

3. L'ajouter dans `/opt/preditrade/.streamlit/secrets.toml` :

   ```toml
   BINANCE_CLE_CHIFFREMENT = "la-clé-générée"
   ```

   **Garde une copie de cette clé en lieu sûr.** Si elle est perdue ou changée, les clés déjà
   enregistrées ne peuvent plus être lues : chaque utilisateur devra reconnecter Binance.

4. Redémarrer : `sudo systemctl restart preditrade`

5. Noter l'adresse IP publique du serveur (à donner aux utilisateurs pour la restriction IP
   de leur clé Binance) :

   ```bash
   curl -s https://api.ipify.org
   ```

Le serveur doit pouvoir joindre `https://api.binance.com` en direct (les requêtes signées ne
passent pas par le proxy Cloudflare).

## Créer une clé de test sur Binance

Profil → Gestion des API → Créer une API → Générée par le système → laisser **uniquement
« Activer la lecture »** → restreindre à l'IP du serveur → copier la clé API et la clé secrète
dans PrediTrade (page Plateformes).
