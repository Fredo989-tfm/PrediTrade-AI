# Alertes automatiques (surveillance toutes les 15 minutes)

`surveillance_alertes.py` analyse les actifs suivis de chaque utilisateur qui a installé l'application Android, avec ses propres préférences d'alerte (page 🔔 Notifications). Les nouvelles alertes sont ajoutées à son compte, et les 🔴 urgentes et 🟠 importantes partent sur son téléphone, même si personne n'a ouvert PrediTrade.

Deux réglages dans 🛠️ Administration > Réglages :
- « Surveiller les marchés automatiquement » : coupe tout sans toucher au serveur.
- « Alertes automatiques aussi pour les comptes gratuits » : sinon, Premium et essai uniquement.

L'heure du dernier passage s'affiche sous ces réglages.

## Installation sur le serveur 192.168.1.21

Après `git pull` dans `/opt/preditrade` :

**1. Essai à la main** (n'envoie rien et n'enregistre rien) :

```bash
cd /opt/preditrade
.venv/bin/python surveillance_alertes.py --test
```

La dernière ligne doit ressembler à `01/12/2026 08:00 — 1 utilisateur(s) surveillé(s), 0 nouvelle(s) alerte(s)`. « 0 utilisateur » veut dire qu'aucun téléphone n'est encore enregistré : ouvre l'application Android et connecte-toi d'abord.

**2. Le service et son minuteur :**

```bash
sudo tee /etc/systemd/system/preditrade-surveillance.service > /dev/null <<EOF2
[Unit]
Description=PrediTrade AI - surveillance des alertes
After=network-online.target postgresql.service

[Service]
Type=oneshot
User=$USER
WorkingDirectory=/opt/preditrade
ExecStart=/opt/preditrade/.venv/bin/python surveillance_alertes.py
TimeoutStartSec=600
EOF2

sudo tee /etc/systemd/system/preditrade-surveillance.timer > /dev/null <<EOF2
[Unit]
Description=PrediTrade AI - surveillance toutes les 15 minutes

[Timer]
OnBootSec=2min
OnUnitActiveSec=15min
Persistent=true

[Install]
WantedBy=timers.target
EOF2

sudo systemctl daemon-reload
sudo systemctl enable --now preditrade-surveillance.timer
```

**3. Vérifier :**

| Action | Commande |
|---|---|
| Prochain passage prévu | `systemctl list-timers preditrade-surveillance.timer` |
| Lancer un passage tout de suite | `sudo systemctl start preditrade-surveillance.service` |
| Voir les derniers passages | `sudo journalctl -u preditrade-surveillance -n 30 --no-pager` |
| Arrêter la surveillance | `sudo systemctl disable --now preditrade-surveillance.timer` |

## Bon à savoir

- Le script utilise le même `.streamlit/secrets.toml` que l'application (base de données et clé Firebase).
- Les alertes suivent exactement les règles du bouton « Vérifier les marchés maintenant » : seuil PrediScore, confiance et qualité minimales, types de signaux choisis. Une alerte n'est renvoyée que si le signal change ou si le score bouge d'au moins 5 points.
- Seuls les utilisateurs qui ont un téléphone enregistré sont surveillés.
