# Procédure Apps Dock — Solarium Pro

## Légende des apps

| Pastille | Nom complet | Description |
|----------|-------------|-------------|
| SP | Solarium Production | Générateur de documents PDF — `localhost:5757` |
| SD | Solarium Dashboard | Tableau de bord leads |
| SU | Suivi Usine Kevin | Vue Kevin — Railway `/keven` |
| SV | Suivi Client | Suivi production Benoît/Cathy/Cédric — Railway principal |


## 1. Apps dans le Dock

| Pastille | Nom | URL | Chemin local |
|----------|-----|-----|--------------|
| SP | Suivi Production | `http://localhost:5757` | `~/Desktop/Solarium Pro /application SP/Suivi Production.app` |
| SD | SolariumDashboard | Leads dashboard | `~/Desktop/Solarium Pro /application SP/SolariumDashboard.app` |
| SU | SuiviUsineKevin | `https://energetic-elegance-production-2aa7.up.railway.app/keven` | `~/Desktop/SuiviUsineKevin.app` |
| SV | Suivi Client 2 | `https://energetic-elegance-production-2aa7.up.railway.app` | `~/Desktop/Suivi Client 2.app` |


## 2. Créer une nouvelle app Dock

```bash
# 1. Créer l'app — TOUJOURS sur ~/Desktop, pas dans ~/Applications (osacompile échoue là)
osacompile -o ~/Desktop/"NomApp.app" -e 'do shell script "open -a Safari \"URL\""'

# 2. Appliquer l'icône depuis ~/Documents/Pastilles/
mkdir -p /tmp/logo_XX.iconset
for size in 16 32 128 256 512; do
  sips -z $size $size ~/Documents/Pastilles/logo_XX.png --out /tmp/logo_XX.iconset/icon_${size}x${size}.png
  double=$((size*2))
  sips -z $double $double ~/Documents/Pastilles/logo_XX.png --out /tmp/logo_XX.iconset/icon_${size}x${size}@2x.png
done
iconutil -c icns /tmp/logo_XX.iconset -o /tmp/logo_XX.icns

swift - <<'EOF'
import AppKit
let icon = NSImage(contentsOfFile: "/tmp/logo_XX.icns")!
let ok   = NSWorkspace.shared.setIcon(icon, forFile: "/Users/benoitdupuis/Desktop/NomApp.app", options: [])
print(ok ? "OK" : "Échec")
EOF

# 3. Redémarrer le Dock si nécessaire
killall Dock
```


## 3. Modifier statuts/options dans Suivi Production

```bash
# 1. Modifier la config localement
nano ~/Documents/Suivi-Production/data/config.json

# 2. Tester en local
open http://localhost:5858

# 3. Déployer le code sur Railway
cd ~/Documents/Suivi-Production && railway up

# 4. Mettre à jour la config sur Railway (clé du workflow)
curl -s -X POST https://energetic-elegance-production-2aa7.up.railway.app/api/config \
  -H "Content-Type: application/json" \
  -d @~/Documents/Suivi-Production/data/config.json
```


## 4. Changer l'environnement de SV (local ↔ Railway)

L'URL affichée par `Suivi Client 2.app` est contrôlée par :

```
~/Documents/Suivi-Production/url_courante.txt
```

Pour basculer l'environnement, modifier ce fichier :

```bash
# Railway (production)
echo "https://energetic-elegance-production-2aa7.up.railway.app" > ~/Documents/Suivi-Production/url_courante.txt

# Local
echo "http://localhost:5858" > ~/Documents/Suivi-Production/url_courante.txt
```

> Ce mécanisme est duplicable pour tout client Prospect 2.0 — un seul fichier texte contrôle l'environnement sans toucher à l'app.


## 5. IMPORTANT — Règles de création d'apps Dock

- Les apps doivent être créées avec `osacompile` sur le bureau (`~/Desktop/`) — `osacompile` échoue dans `~/Applications/`
- Pour épingler dans le Dock : ouvrir l'app, puis clic droit sur l'icône dans le Dock pendant qu'elle tourne → **Options → Garder dans le Dock**
- iCloud Drive bloque `fileicon` — utiliser la méthode AppKit via Swift/Claude Code pour appliquer les icônes
- Ne jamais utiliser d'IP locale dans les scripts — toujours Railway URL ou `localhost` avec port fixe


## 6. SD — SolariumDashboard (détail)

- **Chemin** : `~/Desktop/Solarium Pro /application SP/SolariumDashboard.app`
- **Lancement** : ouvre `dashboard_leads.html` dans Chrome (le dashboard lui-même, `~/Library/SolariumDashboard/dashboard_server.py`, tourne en continu via launchd `com.benoitdupuis.dashboardserver`, port 7373)
- **Dashboard HTML** : `~/Desktop/dashboard_leads.html`

### Import des leads (migré sur Railway le 18 septembre 2026)
- **Avant** : `~/Library/SolariumDashboard/import_leads_v4.py` tournait en local via launchd (`com.benoitdupuis.importleadsv4.plist`, toutes les 15 min) — cassait quand le Mac dormait/était éteint.
- **Maintenant** :
  - **Ingestion IMAP** (Facebook + site web) tourne sur **Railway**, projet `import-leads-v4` (repo GitHub `88c47pwp5k-hub/import-leads-v4`), service `import-leads-v4`, indépendant de l'état du Mac.
  - Le Mac **synchronise** les nouveaux leads toutes les 15 min via `~/Library/SolariumDashboard/sync_leads_railway.py`, lancé par launchd (`com.benoitdupuis.leadsyncrailway.plist`) — pull HTTP authentifié (`SYNC_TOKEN`) depuis Railway, fusionne en respectant `leads_supprimes.json` (un lead supprimé localement ne revient jamais).
  - **Ancien job désactivé** : `com.benoitdupuis.importleadsv4.plist` déplacé dans `~/Library/LaunchAgents/_desactives/` (pas supprimé, juste hors du dossier surveillé par launchd — ne revient pas au redémarrage).
- **Commandes utiles** :
  ```bash
  # Vérifier que le service Railway répond
  curl https://import-leads-v4-production.up.railway.app/health

  # Forcer une sync manuelle (au lieu d'attendre les 15 min)
  /usr/bin/python3 ~/Library/SolariumDashboard/sync_leads_railway.py

  # Voir les logs de sync
  tail -f ~/Library/SolariumDashboard/sync_leads_railway.log
  ```


## 7. Modifier l'interface Suivi Production

- Les entêtes et colonnes sont dans le HTML, **pas dans config.json**
- Fichier à modifier : `~/Documents/Suivi-Production/templates/index.html`

```bash
# 1. Backup obligatoire avant toute modification
cp ~/Documents/Suivi-Production/templates/index.html \
   ~/Documents/Suivi-Production/templates/index.html.bak

# 2. Modifier le fichier
nano ~/Documents/Suivi-Production/templates/index.html

# 3. Déployer
cd ~/Documents/Suivi-Production && railway up
```


## 8. Backup automatique

- Tout fichier modifié doit être copié dans `~/Documents/backup-production/`
- Apps importantes aussi dans :
  - `~/Documents/Suivi-Production/`
  - `~/Documents/Prospect 2.0/CLIENTS ACTIFS/_TEMPLATE.../BASE/Suivi-Production/`


## 8. Logos master

Dossier : `~/Documents/Pastilles/`

| Fichier | App |
|---------|-----|
| `logo_SP.png` | Solarium Production |
| `logo_SD.png` | Solarium Dashboard |
| `logo_SU.png` | Suivi Usine Kevin |
| `logo_SV.png` | Suivi Client |


## 9. Sécurité et backups automatiques

### SP — Solarium Production
- Backup automatique à chaque `save_soumissions()` dans `solarium_production.py`
- Destination : `~/Documents/backup-production/soumissions_SP_YYYY-MM-DD_HHhMM.json`

### SD — SolariumDashboard
- Backup horaire automatique via **launchd**
- Script : `~/Documents/backup-production/backup_soumissions.sh`
- Plist : `~/Library/LaunchAgents/com.solariumpro.backup-soumissions.plist`
- Destination : `~/Documents/backup-production/soumissions_dashboard_YYYY-MM-DD_HH.json`
- Commandes utiles :
  ```bash
  # Recharger après modification du plist
  launchctl unload ~/Library/LaunchAgents/com.solariumpro.backup-soumissions.plist
  launchctl load   ~/Library/LaunchAgents/com.solariumpro.backup-soumissions.plist
  ```

### SV — Suivi Client (Railway)
- Backup automatique avant chaque écriture (POST/PUT/PATCH/DELETE/reset)
- Destination : `/app/data/backups/dossiers_YYYY-MM-DD_HHhMM.json` (48 max, les plus vieux supprimés)
- `GET /api/backups` — liste les backups disponibles
- `POST /api/restore/<filename>` — restaure un backup (fait un backup avant restauration)
  ```bash
  # Lister les backups
  curl -s https://energetic-elegance-production-2aa7.up.railway.app/api/backups

  # Restaurer un backup
  curl -s -X POST https://energetic-elegance-production-2aa7.up.railway.app/api/restore/dossiers_2026-07-01_20h38.json
  ```

### Backup manuel — toutes les apps
- Dossier : `~/Documents/backup-production/`
- Contient toutes les apps et scripts datés (`_YYYY-MM-DD`)
- À faire en fin de session si fichiers modifiés


## 10. Module Solarium SM (soumissions)

**URL production :** `https://solarium-pro-sm-production.up.railway.app`
**Repo :** `~/solarium-sm` → GitHub `88c47pwp5k-hub/solarium-sm` → Railway auto-deploy sur `main`

### ⚠️ Toujours tester en local avant de pousser en prod
**Ne JAMAIS pousser directement en prod sans avoir testé le changement en local d'abord.**

```bash
cd ~/solarium-sm
./start_local_test.sh          # démarre sur http://127.0.0.1:5099
pkill -f "solarium-sm/app.py"  # arrêter
```
- Port fixe **5099** — différent de SP (5757), SC (5858), Prospect 2.0 (5959/7374). Ne jamais changer ce port, déjà référencé par `tests/*.py` et `.env.test`.
- Données : `~/solarium-sm/data_test/` — 3 dossiers fictifs, **jamais** le volume Railway ni les vraies données clients. Aucun courriel réel envoyé (MAIL_* non configuré), aucun accès R2 de production.
- Comptes : `benoit`/`cathy`/`cedric` (mêmes mots de passe qu'en prod) ou `test_qa`.
- Détail complet : `~/solarium-sm/README.md`, section "Environnement de test local".

### Déployer les changements SM (une fois validé en local)
```bash
cd ~/solarium-sm
git add <fichiers>
git commit -m "message"
git push origin main   # Railway redéploie automatiquement (~2 min)
```

### Scanner IMAP (`scanner_soumissions.py`)
- **Automatique :** launchd chaque jour à 7h05 via `~/Library/LaunchAgents/com.benoitdupuis.scansoumissions.plist`
- **Manuel (test) :**
  ```bash
  python ~/Library/SolariumDashboard/scanner_soumissions.py
  ```
- Scanne INBOX pour sujets contenant `alerte nouveau dossier`
- Résultat dans `~/Library/SolariumDashboard/soumissions.json`
- Log : `~/Library/SolariumDashboard/scan_soumissions.log`
- **Credentials IMAP** : fichier `~/Library/SolariumDashboard/.env` (propre à ce script depuis le 18 septembre 2026 — avant, il lisait `~/Documents/resume-matin/.env`, ce qui a cassé silencieusement après la restructuration du repo resume-matin le 16 sept., bloqué par une protection macOS "Fichiers et dossiers" sur `~/Documents` appliquée aux process lancés par launchd). Ne plus faire dépendre ce script d'un `.env` d'un autre projet.

### Comportements conditionnels (depuis 18 juillet 2026)
- **Clause délai** : `_build_termes(dossier)` dans `app.py` → si installation par tiers (`installateur_accredit` / `client`), clause délai ne mentionne pas Solarium Pro pour l'installation
- **QTÉ** : colonne non visible côté client dans le PDF soumission
- **Bloc coordonnées** : séparateur vertical uniquement si adresse des travaux ≠ adresse client

### Guide interne
- **URL :** `https://solarium-pro-sm-production.up.railway.app/guide`
- Accessible à Benoit, Cathy, Cédric, Kevin (login requis)
- Couvre : créer soumission, envoi client, signature, contrat, facture, photos, sondage, distributeurs, questionnaire interne


## 11. Prospect 2.0 — Scripts de diagnostic (2026-07-22)

**Mode d'emploi complet (7 étapes) :** `~/Documents/prospect2/MODE_EMPLOI_DIAGNOSTIC.md`

### Envoyer Invitation — EN LIGNE depuis le 11 décembre 2026
- App Dock : `~/Desktop/Dossiers/Prospect 2,0/Prospect 2,0 Apps/Envoyer Invitation.app` (verrou uchg) — ouvre Safari sur https://prospect-suite-production.up.railway.app/envoyer-invitation
- Quatre modèles (A, B, C, D), test à benoitsolarium@gmail.com seulement, historique dans Prospect Suite
- L'ancienne app locale `send_invitation_app.py` (Flask, port 5959) est RETIRÉE ; copies dans `Dossiers/Prospect 2,0/Archives — apps locales retirées/`
- Logue chaque envoi dans `prospects.csv`

### generer_rapport_auto.py — Rapport automatique
- Lit les réponses du Google Forms ID `1vHAjeq5a5igtV4SwSIO-eZr8dJF3LAo64w0eYGLXsCs` (FORM_ID de generer_rapport_auto.py, vérifié le 11 déc. 2026)
- Calcule 6 scores /20 (Organisation, Outils, Ventes, Finances, Équipe, Vision)
- Règle de score : échelle → `(val−low)/(high−low)×20` ; choix multiple → première option = 20/20
- Appelle `rapport_diagnostic_2026-07-01.py` pour générer le PDF final
- Credentials : `~/Documents/prospect2/credentials/token_forms.pickle`
- Usage : `python3 ~/Documents/prospect2/generer_rapport_auto.py`

### test_simulation.py — Simulation sans répondant réel
- Simule Marc Bergeron / Toitures Bergeron & Fils (profil moyen-faible 57/100)
- Valide le pipeline complet sans toucher au vrai formulaire
- Usage : `python3 ~/Documents/prospect2/test_simulation.py`

### Section "Outils & Automatisation" ajoutée au Forms (2026-07-22)
- Insérée entre "Organisation & Processus" (index 8) et "Ventes & Soumissions" (index 22)
- 5 questions : texte libre, 3 choix multiples, 1 échelle 1–5


## 12. Protection des apps Dock (chflags uchg)

Les apps importantes sont protégées contre suppression accidentelle via `chflags uchg`.

### Dashboard Prospect 2.0
- **Chemin** : `~/Desktop/Prospect 2,0/Prospect 2,0 Apps/Dashboard Prospect 2.0.app`
- **Serveur Flask** : port `7374` — script `~/Documents/prospect2/dashboard/prospect2_server.py`
- **Lancement** : le launcher vérifie si le port 7374 est occupé avant de démarrer le serveur (nohup), puis ouvre `http://localhost:7374`
- **Log serveur** : `/tmp/prospect2_server.log`
- **Commande de protection** :
  ```bash
  sudo chflags uchg "~/Desktop/Prospect 2,0/Prospect 2,0 Apps/Dashboard Prospect 2.0.app"
  ```
- **Pour retirer la protection** (si modification nécessaire) :
  ```bash
  sudo chflags nouchg "~/Desktop/Prospect 2,0/Prospect 2,0 Apps/Dashboard Prospect 2.0.app"
  ```
- **Icône** : fond bleu marine `#1B3A5C` (27,58,92) + pieuvre prospect 2.0, marge 8%, générée par `generateur_app_maitre.py`

### Routes disponibles (2 août 2026)

| Route | Méthode | Description |
|-------|---------|-------------|
| `/api/clients` | GET | Liste tous les clients (suivi_global.csv) |
| `/api/update-statut` | POST | Modifier étape/sous-étape/raison |
| `/api/export/csv` | GET | Export CSV filtré (params : etape, sous_etape, recherche) |
| `/api/export/pdf` | GET | Export PDF WeasyPrint filtré (mêmes params) |
| `/api/client/<nom>` | DELETE | Retire la ligne CSV — dossier RAPPORTS_CLIENTS/ préservé |
| `/api/fiche/<nom>` | GET/POST | Lire/écrire fiche_outils.json du client |
| `/rapport/<nom>` | GET | Télécharger le PDF rapport du client |

### Autres apps Prospect 2,0 protégées
```bash
# Appliquer la protection sur toutes les apps Prospect 2,0
for app in "Documentation.app" "Envoyer Invitation.app" "Générer Rapport Diagnostic.app" \
           "Pipeline Prospects.app" "Tournee_Prospect2.app" "Dashboard Prospect 2.0.app"; do
  sudo chflags uchg "~/Desktop/Prospect 2,0/Prospect 2,0 Apps/$app"
done
```

> Note : `sudo chflags uchg` requiert le mot de passe administrateur. `touch app.app` après chflags force le Finder à rafraîchir l'icône.


### RÈGLE — Ne jamais faire `touch` sur une app protégée sous iCloud Drive

Un `touch` sur un bundle `.app` situé dans un dossier synchronisé iCloud déclenche une
resynchronisation qui efface temporairement le flag `chflags uchg` et restaure le `FinderInfo`.
Si un rafraîchissement est nécessaire, appliquer `chflags uchg` directement **sans passer par `touch`**.

```bash
# ✓ Correct — pas de touch
chflags uchg "/Users/benoitdupuis/Desktop/.../MonApp.app"

# ✗ À éviter sous iCloud Drive — déclenche une resync qui efface uchg
touch "/Users/benoitdupuis/Desktop/.../MonApp.app"
chflags uchg "/Users/benoitdupuis/Desktop/.../MonApp.app"
```

Symptôme : après `touch`, le flag repasse de `uchg` à `-` dans `ls -dlO` quelques secondes plus
tard, et `com.apple.FinderInfo` est restauré par le daemon iCloud.


### RÈGLE — Rafraîchir un dossier éventail (stack) complet, pas ses items un par un

Le cache d'icônes du Dock pour un dossier éventail (ex : `Solarium Pro Apps`,
`Prospect 2,0 Apps`) peut rester périmé même après `chflags` / `killall Dock` / `killall Finder`
— surtout si seulement certains items du dossier ont été modifiés récemment.

Les items individuels dans un éventail **ne sont PAS des entrées séparées** dans
`persistent-apps` (confirmé via `defaults read com.apple.dock persistent-others`) — donc
"Retirer du Dock" ne fonctionne pas sur un item individuel.

**Solution qui fonctionne** : retirer et remettre le **dossier complet** via script Python
(ou glisser-déposer manuel du dossier, pas des items dedans) :

```python
# Retirer puis réinsérer l'entrée dans persistent-others via plistlib
import subprocess, plistlib, copy

result = subprocess.run(["defaults", "export", "com.apple.dock", "-"], capture_output=True)
dock = plistlib.loads(result.stdout)
others = dock.get("persistent-others", [])

# Trouver, retirer, réinsérer à la même position
for i, item in enumerate(others):
    if "Solarium Pro Apps" in item.get("tile-data", {}).get("file-label", ""):
        entry = copy.deepcopy(item)
        others.pop(i)
        others.insert(i, entry)
        break

dock["persistent-others"] = others
subprocess.run(["defaults", "import", "com.apple.dock", "-"],
               input=plistlib.dumps(dock), capture_output=True)
subprocess.run(["killall", "Dock"])
```


## 14. Stockage des clés et secrets — standard établi le 3 août 2026

### Règle unique
Toutes les clés API, mots de passe et tokens sont stockés dans **l'app Mots de passe (Trousseau macOS)** ou dans les fichiers **`.env` exclus de git**. Jamais en clair dans le code source.

### Emplacements autorisés
| Type | Emplacement |
|------|------------|
| Mots de passe comptes (IMAP, Gmail, etc.) | App **Mots de passe** macOS |
| Clés API locales (Anthropic, etc.) | `~/Documents/resume-matin/.env` (gitignore) |
| Tokens Railway (SM, Suivi-Production) | Variables d'environnement Railway (dashboard web) |
| Credentials Google OAuth | `~/Documents/prospect2/credentials/` (gitignore, chmod 600) |

### Référence complète
→ `~/Documents/Solarium-Pro-PDFs/REFERENCE_ACCES_CLES.md`

### Rotation suggérée
Prochaine rotation annuelle : **août 2027** (IMAP, Anthropic, token API SM, clé RSA Google)

### Module partagé `secrets_mac.py` — emplacement (migré le 28 octobre 2026)
Le module `secrets_mac.py` (fonction `get_secret`, lecture du Trousseau macOS) vit dans
`~/Library/SolariumDashboard/secrets_mac.py` — **jamais dans `~/Documents`**. Un LaunchAgent
lancé directement par launchd (hors Terminal) n'a pas l'autorisation TCC pour lire dans
`~/Documents` (dossier protégé) : y placer un module partagé provoque un `ModuleNotFoundError`
en boucle de crash au démarrage (constaté sur `sync_leads_railway` et `keychain_secret.py`).
Même règle pour tout futur module partagé lu par un LaunchAgent.

---

## 13. Checklist fin de session

- [ ] README.html mis à jour avec tous les changements
- [ ] Git push : `cd ~/prospect2-master && git push`
- [ ] Backup : `cp fichiers modifiés ~/Documents/backup-production/`
- [ ] Config Railway synchronisée si changements Suivi Production :
      ```bash
      curl -s -X POST https://energetic-elegance-production-2aa7.up.railway.app/api/config \
        -H "Content-Type: application/json" \
        -d @~/Documents/Suivi-Production/data/config.json
      ```
- [ ] PROCEDURE_APPS_DOCK.md à jour si nouveaux apps ou procédures
