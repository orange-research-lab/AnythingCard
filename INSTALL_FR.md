# AnythingCard — Guide d'installation

_Traduction de la version anglaise — la version anglaise fait foi
([INSTALL.md](INSTALL.md))._

Ce guide couvre l'installation et la configuration d'AnythingCard (dac-core) :
l'API REST auto-hébergeable et son SPA navigateur. La voie recommandée est Docker ;
une installation manuelle pour le développement est décrite dans la
[Section 6](#6-installation-manuelle-pour-le-développement).

---

## 1. Prérequis

- **Docker** 20.10+ et **Docker Compose** v2.24+
- ~1 Go d'espace disque libre (image + données PostgreSQL + médias téléversés)
- Une machine capable d'exécuter PostgreSQL 16 dans un conteneur (Linux, macOS
  ou Windows avec Docker Desktop / WSL2)

Pour l'installation manuelle (sans Docker), il vous faudra en plus :

- Python 3.11+
- Node.js 20+ et npm
- PostgreSQL 16 (installé localement ou dans Docker)

---

## 2. Installation avec Docker (recommandée)

### Installer la version publiée

Installez l’image Docker publiée avec Docker Compose 2.24 ou plus récent. Aucun code source, compte GitHub ni Python sur l’hôte n’est nécessaire.

Téléchargez [`compose.ghcr.yml`](https://github.com/orange-research-lab/AnythingCard/releases/latest/download/compose.ghcr.yml) depuis les fichiers de la version dans un dossier d’installation vide, puis lancez :

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
docker compose -f compose.ghcr.yml exec app python -m dac_core.setup
```

### 2.1 Compiler depuis les sources

Les étapes suivantes nécessitent une copie du dépôt contenant le code source. Ignorez-les si vous avez installé l’image publiée.

```bash
git clone <your-repository-url> dac-core
cd dac-core
```

Définissez `POSTGRES_USER`, `POSTGRES_PASSWORD` et `POSTGRES_DB` dans `.env` avant de créer la base. Les volumes existants gardent leurs identifiants. Compose ignore `DATABASE_URL`. L’application et la base redémarrent sauf en cas d’arrêt manuel. PostgreSQL reste sur le réseau interne Compose. Pour un accès local, ajoutez le fichier facultatif `deploy/db-port.yml`.

Laissez `POSTGRES_PASSWORD` vide pour générer un mot de passe pour une nouvelle base. Conservez `db-secret` avec `db-data`. Les bases existantes conservent leur mot de passe.

```bash
docker compose -f docker-compose.yml -f deploy/db-port.yml up -d
```

### Première installation dans Docker

Avec Docker Compose 2.24 ou plus récent, lancez ces commandes sans créer de fichier `.env`. Python sur l’hôte est facultatif.

```bash
docker compose up -d --build
docker compose exec app python -m dac_core.setup web-code
```

Ouvrez [l’assistant web](http://localhost:8000/setup) et saisissez le code à usage unique affiché dans la console. Il est valable 30 minutes. Pour un serveur distant, utilisez HTTPS ou un tunnel SSH. Après la création du propriétaire, le serveur ajoute les cartes de démonstration et démarre automatiquement. SMTP se configure après la connexion. Avec une image publiée qui inclut l’assistant, ajoutez `-f compose.ghcr.yml` aux commandes Compose et omettez `--build`.

Pour configurer AnythingCard en console ou restaurer une sauvegarde, lancez `docker compose exec app python -m dac_core.setup --lang fr`. Choisissez 1 pour créer le propriétaire et les exemples, ou 2 pour restaurer une sauvegarde dans une base vide. Copiez le ZIP avec `docker compose cp backup.zip app:/tmp/backup.zip` et indiquez `/tmp/backup.zip`. Conservez le volume `config-data` contenant la clé générée et les paramètres. Les variables d’environnement sont prioritaires.

### 2.2 Configurer l'environnement

Copiez le modèle et renseignez les valeurs requises :

```bash
cp .env.example .env
```

Générez une **`SECRET_KEY` robuste** — l'application refuse de démarrer avec une
valeur faible ou factice :

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Ouvrez `.env` et collez le résultat comme valeur de `SECRET_KEY`. Passez en revue
les autres variables (`DATABASE_URL`, `UPLOAD_DIR`, `CORS_ORIGINS`, …) ; les
valeurs par défaut conviennent pour une première installation.

> **Sécurité :** avant le premier seed, choisissez les identifiants de votre
> compte initial et définissez-les maintenant (voir
> [Section 3](#3-créer-le-premier-utilisateur-seed-de-la-base)). Il est bien
> plus sûr de faire le seed avec vos propres identifiants qu'avec les valeurs
> par défaut.

### 2.3 Construire et démarrer la pile

```bash
docker compose up --build -d
```

Cela démarre trois services :

- `db` — PostgreSQL 16 (avec volume persistant)
- `migrate` — exécute les migrations Alembic, puis se termine
- `app` — le backend FastAPI + le SPA compilé (attend la fin de `migrate`)

### 2.4 Utiliser une image préconstruite (facultatif)

Téléchargez `compose.ghcr.yml` depuis les fichiers de la [version v1.0.7](https://github.com/orange-research-lab/AnythingCard/releases/tag/v1.0.7) dans le répertoire d’installation. Le tag inclut les images `linux/amd64` et `linux/arm64`. Docker sélectionne automatiquement la variante adaptée. L’image publique est accessible sans connexion.

Le fichier Compose public utilise cette version par défaut. Vous pouvez aussi fixer la version dans le fichier `.env` placé à côté du fichier Compose.

```dotenv
DAC_IMAGE_TAG=v1.0.7
```

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
docker compose -f compose.ghcr.yml exec app python -m dac_core.setup --lang fr
```

### 2.5 Vérifier l'installation

Exécutez `sh deploy/status.sh` pour connaître l’état de l’installation. Si `settings.json` est corrompu, restaurez le volume de configuration depuis une copie de confiance.

Ouvrez dans un navigateur :

- Interface web : <http://localhost:8000>
- Documentation de l'API (Swagger) : <http://localhost:8000/api/v1/docs>

Vérifiez l'état des services :

```bash
docker compose ps
docker compose logs app
```

Pour un dépôt GitHub privé, fournissez au serveur un fichier de jeton avec un accès en lecture à Contents. Utilisez une version qui prend en charge `GITHUB_RELEASE_TOKEN_FILE`. [Configuration de la recherche de mises à jour](INSTALL.md#checking-updates-for-a-private-repository)

---

## 3. Créer le premier utilisateur (seed de la base)

> **Mono-utilisateur par conception.** Les installations auto-hébergées
> détiennent exactement un compte — le propriétaire. L'inscription et les codes
> d'invitation sont indisponibles (`SELF_HOSTED=true`, par défaut). Les
> déploiements hébergés qui souhaitent l'inscription définissent
> `SELF_HOSTED=false` (voir README → *Modes d'inscription*).

Le script de seed crée un seul compte utilisateur. Il **n'est pas** exécuté
automatiquement.

```bash
docker compose run --rm app python -m dac_core.db.seed
```

### Identifiants par défaut

Si vous ne les avez pas redéfinis, le seed crée le compte suivant :

| Champ            | Valeur             |
| ---------------- | ------------------ |
| Nom d'utilisateur| `user@example.com` |
| Mot de passe     | `password123`      |

> ## AVERTISSEMENT
>
> Le mot de passe par défaut `password123` est connu de tous et trivialement
> devinable. **Vous DEVEZ le changer immédiatement après la première connexion**
> (voir [Section 4](#4-changer-le-mot-de-passe-par-défaut-obligatoire)). Le
> laisser en place permet à n'importe qui de prendre le contrôle de votre
> instance.

### Remplacer les identifiants au moment du seed

Passez-les avec les options en ligne de commande :

```bash
docker compose run --rm app python -m dac_core.db.seed \
  --email admin@example.com \
  --password 'ChangeMe-8chars-min'
```

Ou définissez-les dans `.env` (lus automatiquement par le seed) :

```dotenv
DAC_SEED_EMAIL=admin@example.com
DAC_SEED_PASSWORD=ChangeMe-8chars-min
```

Le seed affiche un avertissement chaque fois qu'il est invoqué avec le mot de
passe par défaut.

L’installation crée cinq fiches publiques et deux brouillons dans la langue choisie. Musique et vidéo partagent une fiche. La réinstallation et la restauration n’ajoutent aucun exemple à un compte existant. L’indexation du compte est active par défaut. Chaque fiche peut hériter du réglage, autoriser ou refuser l’indexation. L’interdiction globale reste prioritaire. Les fiches exclues restent publiques par lien et QR, portent noindex et disparaissent de /sitemap.xml.

Dans **Paramètres → Sauvegardes automatiques**, choisissez un [profil Compose](deploy/BACKUP.md), lancez une copie et vérifiez le résultat. Par défaut, les copies se font toutes les 24 heures et restent 30 jours en local. Zéro heure active le mode manuel. La suppression distante exige une autorisation du profil, un nombre positif de copies à garder et la confirmation du propriétaire. Seuls les envois vérifiés et enregistrés sous cette règle sont concernés.

```sh
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
docker compose up -d app backup
```

Terminez l’installation avant d’activer le service. Utilisez docker-compose.yml pour une compilation locale. Conservez les clés dans backup-keys et la clé privée age hors ligne. Pour une sauvegarde à froid, suspendez le trafic et les écritures externes, arrêtez les deux services en laissant PostgreSQL actif. Conservez les deux fichiers chiffré et de contrôle hors site. Sur un hôte vierge, utilisez un projet distinct et l’image d’origine. Montez la clé uniquement pour déchiffrer. Vérifiez la disponibilité, la connexion et les médias avant de basculer le trafic. Gardez l’ancien projet pour revenir en arrière.

```sh
docker compose stop backup app
sh deploy/backup.sh --cold
docker compose start app
docker compose start backup
```

```sh
export COMPOSE_PROJECT_NAME=dac_recovery
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
file=anythingcard-YYYYMMDDTHHMMSSZ-xxxxxxxxxxxx.tar.age
docker compose run --rm --no-deps -T -v /offline/identity:/identity:ro backup unseal "$file"
export COMPOSE_FILE=compose.ghcr.yml
snapshot="backups/recovered-${file%.tar.age}"
sh deploy/restore.sh --check "$snapshot"
sh deploy/restore.sh "$snapshot"
```

---

## 4. Changer le mot de passe par défaut (obligatoire)

Après la première connexion avec les identifiants par défaut, changez le mot de
passe par l'une des méthodes suivantes.

### Option A — Interface web (la plus simple)

1. Connectez-vous sur <http://localhost:8000/login> avec `user@example.com` /
   `password123`.
2. Ouvrez **Paramètres** depuis le tableau de bord.
3. Dans **Changer le mot de passe**, saisissez le mot de passe actuel, le
   nouveau mot de passe (au moins 8 caractères) et la confirmation.
4. Déconnectez-vous puis reconnectez-vous avec le nouveau mot de passe.

### Option B — API

```bash
# 1. Log in to obtain a token
TOKEN=$(curl -s http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"password123"}' \
  | python -c "import sys,json; print(json.load(sys.stdin)['data']['token'])")

# 2. Change the password
curl -s -X PATCH http://localhost:8000/api/v1/users/me/password \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"current_password":"password123","new_password":"ChangeMe-8chars-min"}'
```

Ensuite, connectez-vous avec `user@example.com` / `ChangeMe-8chars-min`.

### Option C — Recréer à partir de zéro (option nucléaire)

Si vous préférez un compte propre (ou avez perdu le mot de passe), supprimez
l'utilisateur et relancez le seed :

```bash
docker compose exec db psql -U dac_user -d dac_db \
  -c "DELETE FROM \"user\" WHERE email = 'user@example.com';"

docker compose run --rm app python -m dac_core.db.seed \
  --email admin@example.com --password 'ChangeMe-8chars-min'
```

> Les identifiants par défaut sont partagés par tous les lecteurs de ce guide ;
> ne déployez donc jamais avec les valeurs de seed par défaut sur une adresse
> exposée sur Internet.

---

## 5. Exposer les cartes sur Internet (domaine public)

Les cartes publiées résident à `/card/{public_identifier}`. Pour les rendre
accessibles depuis Internet sous votre propre domaine :

### 5.1 Définir le domaine public

Ajoutez le domaine dans `.env` pour que le backend construise des liens
partageables absolus (URL des cartes et des médias téléversés) :

```dotenv
PUBLIC_BASE_URL=https://cards.example.com
```

Redémarrez la pile :

```bash
docker compose up -d
```

> Lorsque `PUBLIC_BASE_URL` est vide, les liens sont relatifs (convenable pour
> localhost / accès par IP). Une fois défini, les liens de cartes copiés et les
> URL de médias pointent vers votre domaine.

### 5.2 Pointer le DNS vers votre hôte

Créez un enregistrement `A` (ou `AAAA`) pour `cards.example.com` pointant vers
l'IP publique de la machine exécutant Docker.

### 5.3 Mettre un proxy inverse TLS devant l'application

L'application sert du HTTP simple sur le port 8000. Pour une utilisation en
production, il faut un proxy inverse qui termine HTTPS. Une configuration Caddy
prête à l'emploi est fournie :



### HTTPS · [Caddy](deploy/Caddyfile) / [Nginx](deploy/nginx.conf)

Sur un nouveau VPS Linux, pointez le DNS vers le serveur, ouvrez TCP 80/443 et démarrez Caddy pour le HTTPS automatique. Autre option, installez Nginx avec certificats et renouvellement existants. Copiez nginx.conf dans /etc/nginx/conf.d/anythingcard.conf, adaptez domaine et certificats, lancez nginx -t puis rechargez la configuration. Utilisez un seul proxy. Indiquez l’adresse HTTPS pendant l’installation. Ajustez la limite de 1 Gio pour les grandes archives.

`DAC_HTTP_PORT=127.0.0.1:8000` · [INSTALL](INSTALL_FR.md)

```bash
cat deploy/Caddyfile        # replace cards.example.com with your domain
docker run -d --name caddy \
  -v $PWD/deploy/Caddyfile:/etc/caddy/Caddyfile \
  -v caddy_data:/data \
  -v caddy_config:/config \
  --network host \
  caddy:2
```

Caddy obtient et renouvelle automatiquement les certificats Let's Encrypt. Un
proxy inverse nginx/apache avec TLS convient tout aussi bien — transmettez
simplement le trafic vers `http://127.0.0.1:8000`.

### 5.4 Vérification

Ouvrez <https://cards.example.com> et
<https://cards.example.com/card/{your-public-identifier}> depuis un appareil
hors de votre réseau.

---

## 6. Installation manuelle (pour le développement)

### 6.1 Backend

En partant de la racine du dépôt :

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# set a strong SECRET_KEY (see section 2.2)

# create a fresh database
cat <<'SQL' | psql -U dac_user -h localhost
CREATE DATABASE dac_db;
SQL

alembic upgrade head
uvicorn main:app --reload        # http://localhost:8000
```

### 6.2 Frontend

```bash
cd web
npm ci
npm run dev                      # Vite dev server on http://localhost:3000
```

Le serveur Vite proxifie les requêtes `/api` vers le backend sur le port 8000.
Pour un SPA type production dans le processus Python, compilez-le et laissez le
backend servir `web/dist` :

```bash
cd web && npm run build
```

### 6.3 Seed (manuel)

```bash
python -m dac_core.db.seed --email user@example.com --password 'ChangeMe-8chars-min'
```

---

## 7. Mise à jour

Avant la mise à jour, notez la révision ou l’image, gardez le fichier Compose et utilisez le script de sauvegarde ci-dessous. Protégez config.tar.gz qui contient les secrets. Conservez .env séparément. Évitez les modifications pendant la mise à jour.

```bash
git pull
docker compose up --build -d
```

Pour mettre à niveau une installation depuis GHCR, téléchargez le fichier Compose de la version cible et renseignez son tag dans `DAC_IMAGE_TAG` dans le fichier `.env` existant. Conservez le nom du projet Compose et ses volumes, puis tirez l’image et démarrez les services.

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
```

Les migrations s'exécutent automatiquement dans le service `migrate` avant le
démarrage de l'application. Sauvegardez d'abord vos volumes si les données
Sauvegardez PostgreSQL et les médias ensemble depuis le répertoire du projet Compose. Le script arrête brièvement l’application en cours d’exécution puis la redémarre.

Pour utiliser une archive ZIP depuis les paramètres ou restaurer une nouvelle installation, consultez la [procédure de sauvegarde en anglais](INSTALL.md#back-up-and-restore-from-settings).

```bash
sh deploy/backup.sh /path/to/backups
```

Restaurez dans de nouveaux volumes Compose, avec PostgreSQL démarré et l’application arrêtée. Utilisez la même version et conservez séparément la configuration, dont `.env`, dans un emplacement protégé. Vérifiez le démarrage avant la mise à jour.

Utilisez une copie de confiance et compilez les images de la même version. Le script vérifie les trois fichiers, exige des volumes vides et demande de saisir RESTORE. En cas d’échec après confirmation, recommencez avec des volumes neufs. Protégez config.tar.gz et sauvegardez .env séparément.

```bash
backup=/path/to/backups/anythingcard-YYYYMMDDTHHMMSSZ-XXXXXX
sh deploy/restore.sh "$backup"
```

L’option **Vérifier l’archive** contrôle le ZIP sans restauration. Les sauvegardes Compose incluent `versions.txt` et `SHA256SUMS`. Exécutez `sh deploy/restore.sh --check "$backup"` pour vérifier une copie. Utilisez `--legacy` pour restaurer une ancienne copie de confiance sans somme de contrôle.

#### Planifier des sauvegardes vérifiées

Pour une installation depuis GHCR, placez les fichiers `backup.sh`, `restore.sh` et `scheduled_backup.py` de la même version dans le sous-répertoire `deploy/` à côté de `compose.ghcr.yml`. Si ces fichiers ne sont pas joints à la version publiée, copiez le répertoire `deploy/` depuis l’archive du code source de cette version. Pour une sauvegarde ou restauration manuelle avec GHCR, préfixez la commande `sh` par `COMPOSE_FILE=compose.ghcr.yml`.

Utilisez Python 3.11 ou une version ultérieure sur l’hôte Docker et un répertoire privé par projet Compose. Le script vérifie les sommes de contrôle, le dump PostgreSQL et les archives avant de publier la sauvegarde. Après une exécution réussie, il supprime uniquement ses sauvegardes planifiées vérifiées dont la durée de conservation est dépassée. La durée par défaut est de 30 jours. En cas d’échec, les copies précédentes sont conservées. L’application s’arrête brièvement pendant la sauvegarde.

Cet exemple de `crontab` crée une sauvegarde chaque jour à 02 h 15. Adaptez les chemins et testez d’abord la commande avec le compte qui exécute Compose.

```cron
PATH=/usr/local/bin:/usr/bin:/bin
15 2 * * * /usr/bin/python3 /opt/anythingcard/deploy/scheduled_backup.py /srv/anythingcard-backups --project-dir /opt/anythingcard --compose-file compose.ghcr.yml --retain-days 30
```

Pour une installation depuis les sources, omettez `--compose-file` afin d’utiliser le fichier par défaut. Si vous utilisez `COMPOSE_PROJECT_NAME` ou plusieurs fichiers Compose, conservez le nom du projet et répétez `--compose-file` dans le même ordre. Conservez une copie de `.env` séparément.

---

### Vérification et retour en arrière

Vérifiez Docker, connectez-vous et contrôlez une carte publique et ses médias. Terminez d’abord l’assistant pour une nouvelle installation.

```bash
docker compose ps
curl --fail http://127.0.0.1:8000/healthz
```

En cas d’échec, arrêtez l’application, reprenez la version et le fichier Compose précédents avec un nouveau nom de projet et des ports libres. Construisez ou téléchargez les images. Restaurez la sauvegarde dans de nouveaux volumes comme indiqué plus haut. Conservez les volumes mis à jour. Vérifiez le résultat avant de rediriger le trafic. Les changements postérieurs à la copie ne sont pas restaurés.

Paramètres système permet de vérifier les composants et de modifier les préférences avec votre mot de passe. Limite de 0 à 100 Mio. Zéro désactive les transferts. Le test SMTP est indépendant. Utilisez --lang fr pour l’assistant.

## 8. Dépannage

| Symptôme                                  | Cause / correction                          |
| ----------------------------------------- | ------------------------------------------- |
| L'application échoue au démarrage avec une erreur `SECRET_KEY` | Mettez une clé robuste (≥32 caractères, pas une valeur factice) dans `.env` |
| `app` ne devient jamais healthy           | `migrate` a peut-être échoué ; vérifiez `docker compose logs migrate` |
| Le port 5432 est déjà utilisé             | Choisissez un port libre avec DAC_DB_PORT dans .env |
| La carte publique renvoie 404             | La carte doit être **publiée** et utiliser un `public_identifier` unique |
| Mot de passe oublié                       | Voir [Option C](#option-c--recréer-à-partir-de-zéro-option-nucléaire) |

---

Si quelque chose n'est pas clair, consultez le [README_FR.md](README_FR.md)
pour une vue d'ensemble, la structure du projet et la documentation de l'API à
<http://localhost:8000/api/v1/docs>.
