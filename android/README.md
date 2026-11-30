# Application Android PrediTrade AI

Petite application Android qui affiche PrediTrade AI et reçoit les notifications push (Firebase Cloud Messaging) pour les alertes 🔴 urgentes et 🟠 importantes.

Fonctionnement : au démarrage, l'application obtient un jeton Firebase et ouvre le site avec `?fcm_token=...`. Une fois l'utilisateur connecté, le site associe ce jeton à son compte (table `push_tokens`). À la déconnexion, le jeton est supprimé.

## 1. Créer le projet Firebase (une seule fois)

1. Va sur https://console.firebase.google.com et crée un projet « PrediTrade AI » (Google Analytics facultatif).
2. Clique sur l'icône Android pour ajouter une application :
   - Nom du package : `com.preditrade.ai`
   - Surnom : PrediTrade AI
3. Télécharge le fichier **google-services.json** et place-le dans `android/app/` (à côté de `build.gradle.kts`). Ignore les étapes « Ajouter le SDK », c'est déjà fait.

## 2. Donner au serveur le droit d'envoyer des notifications

1. Dans la console Firebase : ⚙️ Paramètres du projet > **Comptes de service** > « Générer une nouvelle clé privée ». Un fichier JSON est téléchargé.
2. Ajoute son contenu à la fin de `.streamlit/secrets.toml` (sur ton PC et sur le serveur 192.168.1.21), sous cette forme :

```toml
[firebase_service_account]
type = "service_account"
project_id = "preditrade-ai-xxxxx"
private_key_id = "..."
private_key = "-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----\n"
client_email = "firebase-adminsdk-xxxxx@preditrade-ai-xxxxx.iam.gserviceaccount.com"
client_id = "..."
token_uri = "https://oauth2.googleapis.com/token"
```

Recopie chaque valeur du fichier JSON. Garde la `private_key` sur une seule ligne avec les `\n` tels quels. Ne pousse jamais ce fichier ni le JSON sur GitHub.

3. Redémarre l'application (`sudo systemctl restart preditrade` sur le serveur).

## 3. Construire l'application

1. Installe **Android Studio** (https://developer.android.com/studio).
2. Ouvre le dossier `android/` (Fichier > Ouvrir). Android Studio télécharge Gradle et le SDK au premier lancement, cela prend quelques minutes.
3. Adresse du site : elle se règle dans `android/gradle.properties` (`preditradeUrl`). Par défaut `http://192.168.1.21:8501`, le serveur de dev. Le téléphone doit être sur le même Wi-Fi.
4. Branche ton téléphone en USB (mode développeur et débogage USB activés), puis clique sur ▶ Run.
   Pour obtenir un fichier APK à partager : Build > Build App Bundle(s) / APK(s) > Build APK(s).

## 4. Tester

1. Ouvre l'application sur le téléphone, accepte les notifications et connecte-toi.
2. Sur le PC, connecte-toi avec un compte administrateur > 🛠️ Administration > Utilisateurs > choisis ton compte > **📲 Envoyer une notification de test**.
3. La notification doit apparaître sur le téléphone, même application fermée.

## Production

- Le site doit être servi en **https://** (Android refuse le HTTP non chiffré, sauf pour 192.168.1.21 autorisé dans `res/xml/network_security_config.xml`).
- Change `preditradeUrl` dans `gradle.properties`, augmente `versionCode` dans `app/build.gradle.kts`, puis signe l'application (Build > Generate Signed App Bundle) pour le Play Store.
- Remplace l'icône provisoire par le logo officiel : clic droit sur `res` > New > Image Asset.

## Limite actuelle

Les alertes sont générées quand un utilisateur utilise l'application (analyse, scanner). Pour recevoir des alertes alors que personne n'a l'application ouverte, il faudra une tâche planifiée sur le serveur qui surveille les marchés (prévu en phase 2).
