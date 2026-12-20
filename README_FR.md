# AnythingCard (dac-core)

*Les choses simples doivent rester simples.*

_Traduction de la version anglaise — la version anglaise fait foi
([README.md](README.md)). Voir également [INSTALL_FR.md](INSTALL_FR.md)._

Cartes numériques universelles, respectueuses de la vie privée. Un cœur
auto-hébergeable qui associe une API REST à une application monopage (SPA),
toutes deux servies depuis un seul conteneur. Les installations auto-hébergées
sont **mono-utilisateur par conception** : un seul compte propriétaire gère
toutes les cartes (`SELF_HOSTED=true`, par défaut) ; une inscription
multi-comptes facultative avec codes d'invitation est disponible sur les
déploiements hébergés (`SELF_HOSTED=false`).

Chaque carte peut contenir du contenu arbitraire (texte, images, audio, vidéo,
liens) et des boutons d'action (appeler, envoyer un e-mail, un message WhatsApp
ou Telegram, des profils de réseaux sociaux comme Facebook/Instagram/GitHub/X/
LinkedIn/Threads, Viber, ouvrir un lien), l'ensemble étant organisé en une liste
ordonnée unique de blocs entrelaçables. Les cartes peuvent être publiées sur une
URL publique : `/card/{public_identifier}`.

## Captures d’écran

![Tableau de bord avec cartes de démonstration](docs/screenshots/dashboard.png)

![Carte publique de démonstration AnythingCard](docs/screenshots/card.png)

## Fonctionnalités

- API REST sous `/api/v1` avec documentation OpenAPI/Swagger automatique
- SPA navigateur (React + TypeScript, Vite) pour créer et modifier des cartes
- Pages de cartes publiques à `/card/{public_identifier}`
- Ordonnancement unifié des blocs : le contenu et les boutons d'action partagent
  une seule liste et peuvent être réordonnés ensemble (entrelacés dans l'éditeur
  et sur la page publique)
- Boutons d'action avec icône + libellé + valeur cible pour appeler, envoyer un
  e-mail, WhatsApp, Telegram, les profils de réseaux sociaux (Facebook, Instagram,
  GitHub, X, LinkedIn, Threads), Viber et un lien. Les valeurs sont validées selon
  le type : les profils de réseaux sociaux acceptent des noms d'utilisateur
  (lettres, chiffres, `.`, `_`, `-`) — pour GitHub, les doubles traits d'union
  (`--`) sont en outre interdits
- Authentification JWT avec hachage des mots de passe Argon2
- Réinitialisation du mot de passe (MVP auto-hébergé, voir ci-dessous)
- Téléversement de médias avec validation MIME et backend de stockage enfichable
- Trois thèmes de couleurs (clair/sombre/orange, suivant la préférence du
  système d'exploitation par défaut) et une interface localisée en anglais,
  espagnol, français et russe
- Bloc de partage sur les pages publiques de cartes : feuille de partage
  native (Web Share API), copier le lien, e-mail, Telegram, WhatsApp, Viber,
  Facebook, X, LinkedIn, Pinterest et Reddit
- Compteurs de vues des cartes publiques, visibles pour le propriétaire dans
  le tableau de bord et l'éditeur (jamais exposés sur la page publique)
- Contrôle de l'indexation (`robots.txt` + `PUBLIC_NO_INDEX`) et avis de
  confidentialité de l'opérateur sur les pages publiques de cartes
- Déploiement Docker avec PostgreSQL, les migrations et l’application dans une
  pile Compose. GitHub Actions teste le backend, les migrations, l’API HTTP et
  Chromium, Firefox, WebKit sur les pull requests vers `master`, les pushes vers `master`, les
  tags de version et les lancements manuels. Un push vers `master` publie les
  images AMD64 avec les tags `edge` et `sha-<hash>`. Un tag comme
  `v1.2.3` publie la version et `latest` et crée une GitHub Release.

## Pile technique

| Couche            | Technologie                                        |
| ----------------- | -------------------------------------------------- |
| Backend           | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic v2   |
| Base de données   | PostgreSQL 16 (migrations Alembic)                 |
| Auth              | PyJWT (HS256) + hachage des mots de passe argon2-cffi |
| Frontend          | React 18, TypeScript, Vite, react-router-dom       |
| Déploiement       | Docker / Docker Compose                            |

## Démarrage rapide (production)

Avec Docker Compose 2.24 ou plus récent, lancez ces commandes sans créer de fichier `.env`. Python sur l’hôte est facultatif.

```bash
docker compose up -d --build
docker compose exec app python -m dac_core.setup
```

[Première installation dans Docker](INSTALL_FR.md)

### Alternative avec fichier d’environnement

```bash
cp .env.example .env

# Generate a strong SECRET_KEY (required — the app refuses weak/placeholder keys):
python -c "import secrets; print(secrets.token_urlsafe(48))"
#   → paste the output into .env as SECRET_KEY

docker compose up --build
```

Après le démarrage :

- API + Swagger : <http://localhost:8000/api/v1/docs>
- Interface navigateur : <http://localhost:8000>
- Carte publique : <http://localhost:8000/card/{public_identifier}>

Le service `app` ne démarre qu'une fois que le service `migrate` a terminé
l'exécution des migrations Alembic.

## Configuration

Les paramètres sont lus depuis le fichier `.env` (voir `.env.example`) :

| Variable             | Par défaut                                  | Description                                   |
| -------------------- | ------------------------------------------- | --------------------------------------------- |
| `DATABASE_URL`       | `postgresql://dac_user:dac_password@localhost:5432/dac_db` | Chaîne de connexion PostgreSQL |
| `SECRET_KEY`         | — (obligatoire)                             | Clé secrète de signature JWT ; doit être robuste (≥32 caractères) |
| `DEBUG`              | `false`                                     | Mode débogage                                 |
| `UPLOAD_DIR`         | `media`                                     | Répertoire des fichiers téléversés            |
| `MAX_UPLOAD_SIZE_MB` | `100`                                       | Limite de taille par fichier                  |
| `JWT_EXPIRATION_HOURS` | `24`                                      | Durée de vie du jeton d'accès                 |
| `API_VERSION`        | `v1`                                        | Version du préfixe API (`/api/{version}`)     |
| `CORS_ORIGINS`       | `["http://localhost:3000"]`                 | Tableau JSON des origines autorisées          |
| `PUBLIC_BASE_URL`    | *(vide)*                                    | Domaine public pour les liens partageables de cartes/médias (p. ex. `https://cards.example.com`) ; voir `INSTALL_FR.md` → *Exposer les cartes sur Internet* |
| `REGISTRATION_MODE`  | `closed`                                    | Politique de création de comptes : `closed`, `invite` (code d'invitation requis), `open`. Ne s'applique qu'avec `SELF_HOSTED=false` |
| `SELF_HOSTED`        | `true`                                     | Les installations auto-hébergées sont **mono-utilisateur par conception** : l'inscription est verrouillée à `closed` et les codes d'invitation sont indisponibles. Mettez `false` pour activer l'inscription invite/open sur un déploiement hébergé |
| `PUBLIC_NO_INDEX`    | `false`                                    | Demander aux moteurs de recherche de ne pas indexer les pages publiques de cartes (sert via `/robots.txt` et `<meta name="robots">` sur la page publique). Utile lorsque les cartes publiées contiennent des données personnelles de tiers |
| `PRIVACY_NOTICE`     | *(vide)*                                 | Avis de confidentialité en texte brut fourni par l'opérateur, affiché en bas de chaque page publique de carte (transparence RGPD pour les visiteurs). Vide masque l'avis |
| `COOKIE_NAME`        | `dac_session`                             | Nom du cookie de session utilisé pour l'authentification (à ne changer que s'il entre en conflit avec un autre cookie sur le même domaine) |
| `COOKIE_SECURE`      | `false`                                    | Marquer le cookie de session comme `Secure`. Mettez `true` lorsque l'application est accessible via HTTPS (p. ex. derrière le Caddy fourni) ; laissez `false` pour le développement local en http |
| `STATIC_DIR`         | `web/dist`                                  | Répertoire SPA compilée (servi automatiquement) |

## Développement

### Backend

Suppose une instance PostgreSQL en cours d'exécution :

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
export TEST_DATABASE_URL=postgresql://dac_user:dac_password@localhost:5432/dac_test   # Windows: set TEST_DATABASE_URL=...
alembic upgrade head
uvicorn main:app --reload
```

### Frontend

Serveur de développement Vite sur le port 3000, transmettant `/api` au backend
sur le port 8000 :

```bash
cd web
npm ci
npm run dev
```

Servir le SPA compilé nécessite `web/dist` (produit par `npm run build`) ;
l'application FastAPI le monte automatiquement lorsqu'il est présent
(`STATIC_DIR`, par défaut `web/dist`).

## Tests

Prérequis : une base PostgreSQL (par défaut, la valeur de `TEST_DATABASE_URL`
ci-dessus ; la suite crée la base si elle n'existe pas).

```bash
pytest                              # unit/integration suite
```

Suite « live » optionnelle contre un serveur en cours d'exécution sur
`127.0.0.1:8000` :

```bash
.\.venv\Scripts\python.exe -m pytest tests/test_live_api.py -v
```

## Modes d'inscription

`REGISTRATION_MODE` contrôle la création de nouveaux comptes. Il ne s'applique
qu'aux **déploiements hébergés** (`SELF_HOSTED=false`) :

- **`closed`** — la création de compte est désactivée. Créez le
  premier compte avec le script de seed :
  ```bash
  docker compose run --rm app python -m dac_core.db.seed \
    --email you@example.com --password 'ChangeMe-8chars-min'
  ```
- **`invite`** — l'inscription exige un code d'invitation à usage unique.
  Générez les codes depuis le shell de l'opérateur :
  ```bash
  docker compose run --rm app python -m dac_core.db.invites generate \
    --count 3 --expires-days 30
  ```
  Gérez les codes avec `python -m dac_core.db.invites list | revoke <id>` ou les
  endpoints authentifiés `/api/v1/invites`.
- **`open`** — tout le monde peut s'inscrire. Cela rouvre l'énumération des
  comptes via la réponse `409 EMAIL_ALREADY_REGISTERED`, à éviter sur les
  instances exposées à Internet.

**Les installations auto-hébergées sont mono-utilisateur par conception.** Avec
la valeur par défaut `SELF_HOSTED=true`, l'application détient exactement un
compte — le propriétaire — créé via `dac_core.db.seed`. L'inscription et la
génération de codes d'invitation sont refusées, et `REGISTRATION_MODE` est
verrouillé à `closed` au démarrage. L'inscription multi-comptes (invite/open)
n'a de sens que sur des instances hébergées et gérées, où les visiteurs
s'inscrivent eux-mêmes ; optez-y avec `SELF_HOSTED=false`.

## Récupération du compte

SMTP est facultatif. Dans **Paramètres → Serveur de messagerie**, configurez le serveur et confirmez avec le mot de passe actuel. Enregistrez puis envoyez un test au propriétaire. Les réglages web et console dans `config-data/smtp.json` priment sur l’environnement et prennent effet immédiatement. Alternative en console

```bash
docker compose exec app python -m dac_core.setup smtp
```

La sauvegarde vérifie la connexion, le certificat TLS et les identifiants configurés sans envoyer de message. En cas d’échec, les réglages précédents restent actifs. Désactiver SMTP rétablit immédiatement les codes dans les journaux.

Avec .env, renseignez ces paramètres et exécutez `docker compose up -d --force-recreate app`. Pour TLS implicite, utilisez ssl et le port 465.

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_FROM=cards@example.com
SMTP_USERNAME=cards@example.com
SMTP_PASSWORD=replace-with-app-password
```

Sur /forgot, demandez un code à usage unique valable 30 minutes. Avec PUBLIC_BASE_URL en HTTPS, le message contient un lien. Sans SMTP, le propriétaire peut obtenir un code pour /reset dans la console.

Sans SMTP, demandez un code sur `/forgot` et consultez les journaux du conteneur. Limitez leur accès. La dernière commande crée un nouveau code dans la console.

```bash
docker compose logs --tail=100 app
# docker compose exec app python -m dac_core.setup recovery
```

## Limitation du débit d'authentification

Les points de terminaison d'authentification sensibles sont limités en débit par
IP à l'aide d'une fenêtre glissante en mémoire (sans dépendances externes) :

- `/auth/register`, `/auth/login` — 10 requêtes/minute
- `/auth/password-reset/*` — 5 requêtes/minute

Dépasser la limite renvoie `429 RATE_LIMITED`.

## Confidentialité, indexation et journaux

AnythingCard est auto-hébergé et mono-utilisateur par conception. L'opérateur est
à la fois le responsable du traitement et l'unique titulaire du compte ; les
données du compte (email, contenu, médias) appartiennent donc à l'opérateur, qui
a un accès direct à tout (PostgreSQL, volume de téléversements, conteneur). Le
RGPD s'applique aux données de **tiers** que l'opérateur publie ou collecte :

- **Les cartes publiées sont lisibles par tout le monde.** Archivez une carte pour la masquer. La corbeille conserve les cartes et leurs fichiers jusqu’à la suppression définitive. Les fichiers partagés restent disponibles tant qu’une carte ou un modèle les utilise.
- **Contrôle de l'indexation.** Les pages publiques sont indexables par défaut.
  Définissez `PUBLIC_NO_INDEX=true` pour servir `Disallow: /` via `/robots.txt` et
  `<meta name="robots" content="noindex, nofollow">` sur les pages publiques.
- **Avis pour les visiteurs.** Définissez `PRIVACY_NOTICE` pour afficher votre
  propre déclaration de confidentialité (contact, base légale de publication, voie
  pour les demandes d'effacement) en bas de chaque page publique de carte.
- **Cookie de session.** La SPA s'authentifie via un cookie strictement
  nécessaire `httpOnly`, `SameSite=Strict` (pas de suivi ni de bannière de
  consentement ; en HTTPS, activez `COOKIE_SECURE=true`). Il contient le même
  JWT de courte durée que l'application émettait déjà et est invalidé lors d'un
  changement ou d'une réinitialisation du mot de passe.
- **Les journaux d'accès sont désactivés par défaut.** L'image Docker démarre avec
  `--no-access-log`, donc les IP et chemins des visiteurs ne sont pas collectés.
  Activez-les (p. ex. pour le débogage) via `UVICORN_ACCESS_LOG=1` dans `.env` ;
  désactivez-les ensuite — ces journaux conservent des données personnelles (IP de
  visiteurs) sans politique de conservation.
- **L'opérateur reste responsable** des demandes des tiers dont les données
  apparaissent sur les cartes publiées (accès, rectification, effacement). Aucune
  suppression de compte en libre-service n'est intégrée ; pour tout effacer,
  réinitialisez les volumes `db-data`/`media-data` et reseedez.

## Notes de sécurité

- L'application refuse de démarrer avec une `SECRET_KEY` faible ou factice.
- Les types MIME des médias téléversés sont restreints à `image/*`, `audio/*`,
  `video/*`.
- Les installations auto-hébergées sont mono-utilisateur par conception
  (`SELF_HOSTED=true`) : l'inscription est désactivée et les codes d'invitation
  sont indisponibles ; le compte propriétaire unique est créé via
  `dac_core.db.seed`. L'inscription multi-comptes (invite/open) n'est disponible
  que sur les déploiements hébergés (`SELF_HOSTED=false`).
- Les traversées de chemin sont bloquées tant dans le fallback du SPA que dans le
  backend de stockage local.
- L'authentification de session repose sur un **cookie `httpOnly`,
  `SameSite=Strict`** (cookie strictement nécessaire — pas de bannière de
  consentement). L'attribut `Secure` est imposé par `COOKIE_SECURE=true`
  (requis derrière HTTPS, voir `.env.example`). L'en-tête hérité
  `Authorization: Bearer` reste accepté pour les scripts et les clients d'API.
  Les jetons sont **invalidés à chaque changement ou réinitialisation de mot de
  passe** via un `token_version` par utilisateur (claim `ver` du JWT).
- Un en-tête **Content-Security-Policy** est défini sur chaque réponse
  (`default-src 'self'`, styles en ligne autorisés pour le SPA ;
  `frame-ancestors 'none'` interdise l'intégration).
- Limites actuelles du MVP :
  - Les réponses de fichiers médias incluent `X-Content-Type-Options:
    nosniff`.
- Les journaux d'accès d'uvicorn (IP des visiteurs + chemins) sont **désactivés
  par défaut** dans Docker (`--no-access-log`) ; activez-les temporairement avec
  `UVICORN_ACCESS_LOG=1`.
- L'exemple `deploy/Caddyfile` définit HSTS et des en-têtes de sécurité
  (`X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`).
- PostgreSQL reste sur le réseau interne Compose. Pour un accès local, ajoutez le fichier facultatif `deploy/db-port.yml`.

## Structure du projet

```
.github/workflows/       # CI: backend tests, GHCR image, GitHub Release
main.py                  # Entry point (uvicorn main:app)
dac_core/                # Backend package
  api/                   # FastAPI routers (auth, users, cards, content, actions, blocks, media, publish, public, config)
  auth/                  # JWT + password utilities
  db/                    # Session management, seed, Alembic migrations
  errors/                # Domain exceptions and error handlers
  models/                # SQLAlchemy models (User, Card, ContentItem, Action, Media)
  schemas/               # Pydantic request/response schemas
  services/              # Business logic (blocks, cards, content, actions, media, lifecycle, serializers)
  storage/               # Pluggable file storage (local filesystem implementation)
web/                     # Frontend SPA (React + TypeScript + Vite)
tests/                   # Pytest suite
```

## Licence

Le code source d’AnythingCard est distribué sous la licence publique générale GNU Affero, version 3 uniquement ([AGPL-3.0-only](LICENSE)).

La police Manrope est distribuée sous sa propre [SIL Open Font License](web/public/fonts/manrope/LICENSE).
