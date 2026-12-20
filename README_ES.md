# AnythingCard (dac-core)

*Las cosas simples deberían ser simples.*

_Traducción de la versión inglesa; la versión inglesa es la fuente de verdad
([README.md](README.md)). Consulte también [INSTALL_ES.md](INSTALL_ES.md)._

Tarjetas digitales universales y respetuosas con la privacidad. Un núcleo
autoalojado que combina una API REST con una aplicación de una sola página (SPA),
ambas servidas desde un único contenedor. Las instalaciones auto-alojadas son
**de un solo usuario por diseño**: una única cuenta de propietario gestiona
todas las tarjetas (`SELF_HOSTED=true`, por defecto); el registro
multiusuario opcional con códigos de invitación está disponible en los
despliegues alojados (`SELF_HOSTED=false`).

Cada tarjeta puede contener contenido arbitrario (texto, imágenes, audio, vídeo,
enlaces) y botones de acción (llamar, enviar un correo, un mensaje de WhatsApp o
Telegram, perfiles de redes sociales como Facebook/Instagram/GitHub/X/LinkedIn/
Threads, Viber, abrir un enlace), todo organizado en una única lista ordenada de
bloques intercalables. Las tarjetas pueden publicarse en una URL pública:
`/card/{public_identifier}`.

## Capturas de pantalla

![Panel con tarjetas de ejemplo](docs/screenshots/dashboard.png)

![Tarjeta pública de ejemplo AnythingCard](docs/screenshots/card.png)

## Funciones

- API REST bajo `/api/v1` con documentación OpenAPI/Swagger automática
- SPA de navegador (React + TypeScript, Vite) para crear y editar tarjetas
- Páginas de tarjetas públicas en `/card/{public_identifier}`
- Ordenación unificada de bloques: el contenido y los botones de acción comparten
  una sola lista y pueden reordenarse juntos (intercalados en el editor y en la
  página pública)
- Botones de acción con icono + etiqueta + valor de destino para llamar, enviar
  un correo, WhatsApp, Telegram, perfiles de redes sociales (Facebook, Instagram,
  GitHub, X, LinkedIn, Threads), Viber y enlaces. Los valores se validan según el
  tipo: los perfiles de redes sociales aceptan nombres de usuario (letras, dígitos,
  `.`, `_`, `-`) — para GitHub además se prohíben los guiones dobles (`--`)
- Autenticación JWT con hash de contraseñas Argon2
- Restablecimiento de contraseña (MVP autohospedado, ver más abajo)
- Carga de medios con validación MIME y backend de almacenamiento conectable
- Tres temas de color (claro/oscuro/naranja, que siguen la preferencia del
  sistema operativo por defecto) e interfaz localizada a inglés, español,
  francés y ruso
- Bloque de compartir en las páginas públicas de tarjetas: hoja de share
  nativa (Web Share API), copiar enlace, correo, Telegram, WhatsApp, Viber,
  Facebook, X, LinkedIn, Pinterest y Reddit
- Contadores de vistas de tarjetas públicas, visibles para el propietario en
  el panel de control y en el editor (nunca expuestos en la página pública)
- Control de indexación (`robots.txt` + `PUBLIC_NO_INDEX`) y aviso de privacidad
  del operador en las páginas públicas de tarjetas
- Despliegue con Docker y PostgreSQL, migraciones y aplicación en una sola
  pila Compose. GitHub Actions comprueba el backend, las migraciones, la API HTTP
  y Chromium, Firefox, WebKit en pull requests a `master`, pushes a `master`, etiquetas de
  versión y ejecuciones manuales. Un push a `master` publica imágenes AMD64
  con las etiquetas `edge` y `sha-<hash>`. Una etiqueta como `v1.2.3`
  publica la versión y `latest` y crea un GitHub Release.

## Pila tecnológica

| Capa            | Tecnología                                        |
| --------------- | ------------------------------------------------- |
| Backend         | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic v2  |
| Base de datos   | PostgreSQL 16 (migraciones Alembic)               |
| Auth            | PyJWT (HS256) + hash de contraseñas argon2-cffi   |
| Frontend        | React 18, TypeScript, Vite, react-router-dom      |
| Despliegue      | Docker / Docker Compose                           |

## Inicio rápido (producción)

Con Docker Compose 2.24 o posterior, ejecuta estos comandos sin crear `.env`. No se necesita Python en el host.

```bash
docker compose up -d --build
docker compose exec app python -m dac_core.setup
```

[Primera instalación en Docker](INSTALL_ES.md)

### Alternativa con archivo de entorno

```bash
cp .env.example .env

# Generate a strong SECRET_KEY (required — the app refuses weak/placeholder keys):
python -c "import secrets; print(secrets.token_urlsafe(48))"
#   → paste the output into .env as SECRET_KEY

docker compose up --build
```

Tras el arranque:

- API + Swagger: <http://localhost:8000/api/v1/docs>
- Interfaz del navegador: <http://localhost:8000>
- Tarjeta pública: <http://localhost:8000/card/{public_identifier}>

El servicio `app` solo arranca después de que el servicio `migrate` haya
terminado de ejecutar las migraciones de Alembic.

## Configuración

Los ajustes se leen del archivo `.env` (ver `.env.example`):

| Variable             | Por defecto                                  | Descripción                                    |
| -------------------- | -------------------------------------------- | ---------------------------------------------- |
| `DATABASE_URL`       | `postgresql://dac_user:dac_password@localhost:5432/dac_db` | Cadena de conexión a PostgreSQL |
| `SECRET_KEY`         | — (obligatoria)                              | Clave secreta de firma JWT; debe ser fuerte (≥32 caracteres) |
| `DEBUG`              | `false`                                      | Modo de depuración                             |
| `UPLOAD_DIR`         | `media`                                      | Directorio de archivos subidos                 |
| `MAX_UPLOAD_SIZE_MB` | `100`                                        | Límite de tamaño por archivo                   |
| `JWT_EXPIRATION_HOURS` | `24`                                       | Duración del token de acceso                   |
| `API_VERSION`        | `v1`                                         | Versión del prefijo de la API (`/api/{version}`) |
| `CORS_ORIGINS`       | `["http://localhost:3000"]`                  | Matriz JSON de orígenes permitidos             |
| `PUBLIC_BASE_URL`    | *(vacío)*                                    | Dominio público para enlaces compartibles de tarjetas/medios (p. ej. `https://cards.example.com`); consulte `INSTALL_ES.md` → *Exponga las tarjetas en Internet* |
| `REGISTRATION_MODE`  | `closed`                                    | Política de creación de cuentas: `closed`, `invite` (se requiere código de invitación), `open`. Solo se aplica con `SELF_HOSTED=false` |
| `SELF_HOSTED`        | `true`                                     | Las instalaciones auto-alojadas son **de un solo usuario por diseño**: el registro queda fijado a `closed` y los códigos de invitación no están disponibles. Ponga `false` para habilitar el registro invite/open en un despliegue alojado |
| `PUBLIC_NO_INDEX`    | `false`                                    | Indicar a los buscadores que no indexen las páginas públicas de tarjetas (se sirve vía `/robots.txt` y `<meta name="robots">` en la página pública). Útil cuando las tarjetas publicadas contienen datos personales de terceros |
| `PRIVACY_NOTICE`     | *(vacío)*                                 | Aviso de privacidad en texto plano proporcionado por el operador, mostrado al pie de cada página pública de tarjeta (transparencia GDPR para visitantes). Vacío oculta el aviso |
| `COOKIE_NAME`        | `dac_session`                             | Nombre de la cookie de sesión utilizada para la autenticación (solo debe cambiarse si choca con otra cookie en el mismo dominio) |
| `COOKIE_SECURE`      | `false`                                    | Marcar la cookie de sesión como `Secure`. Póngalo a `true` cuando la aplicación sea accesible por HTTPS (p. ej. detrás del Caddy provisto); déjelo en `false` para el desarrollo local en http |
| `STATIC_DIR`         | `web/dist`                                   | Directorio del SPA compilado (servido automáticamente) |

## Desarrollo

### Backend

Asume una instancia de PostgreSQL en ejecución:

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

Servidor de desarrollo de Vite en el puerto 3000, que hace de proxy de `/api`
hacia el backend en el puerto 8000:

```bash
cd web
npm ci
npm run dev
```

Servir la SPA compilada requiere `web/dist` (producida por `npm run build`);
la aplicación FastAPI la monta automáticamente cuando existe (`STATIC_DIR`, por
defecto `web/dist`).

## Pruebas

Requisito: una base de datos PostgreSQL (por defecto, el valor de
`TEST_DATABASE_URL` anterior; la suite crea la base si no existe).

```bash
pytest                              # unit/integration suite
```

Suite «live» opcional contra un servidor en ejecución en `127.0.0.1:8000`:

```bash
.\.venv\Scripts\python.exe -m pytest tests/test_live_api.py -v
```

## Modos de registro

`REGISTRATION_MODE` controla cómo se crean las cuentas nuevas. Solo se aplica a
los **despliegues alojados** (`SELF_HOSTED=false`):

- **`closed`** — el registro abierto está deshabilitado. Cree la
  primera cuenta con el script de seed:
  ```bash
  docker compose run --rm app python -m dac_core.db.seed \
    --email you@example.com --password 'ChangeMe-8chars-min'
  ```
- **`invite`** — el registro requiere un código de invitación de un solo uso.
  Genere códigos desde la consola del operador:
  ```bash
  docker compose run --rm app python -m dac_core.db.invites generate \
    --count 3 --expires-days 30
  ```
  Gestione los códigos con `python -m dac_core.db.invites list | revoke <id>` o
  los endpoints autenticados de `/api/v1/invites`.
- **`open`** — cualquiera puede registrarse. Esto reabre la enumeración de
  cuentas vía la respuesta `409 EMAIL_ALREADY_REGISTERED`, por lo que se
  desaconseja en instancias expuestas a Internet.

**Las instalaciones auto-alojadas son de un solo usuario por diseño.** Con el
valor predeterminado `SELF_HOSTED=true`, la aplicación tiene exactamente una
cuenta — la del propietario — creada mediante `dac_core.db.seed`. El registro y
la generación de códigos de invitación se rechazan, y `REGISTRATION_MODE` queda
fijado a `closed` al arrancar. El registro multiusuario (invite/open) solo tiene
sentido en instancias alojadas y gestionadas, donde los visitantes crean sus
propias cuentas; actívelo con `SELF_HOSTED=false`.

## Recuperación de cuenta

SMTP es opcional. En **Ajustes → Servidor de correo** configura el servidor y confirma con la contraseña actual. Guarda y envía una prueba al propietario. La configuración web y de consola en `config-data/smtp.json` tiene prioridad sobre el entorno y se aplica al instante. Alternativa en consola

```bash
docker compose exec app python -m dac_core.setup smtp
```

Al guardar se verifican la conexión, el certificado TLS y las credenciales configuradas sin enviar correo. Si falla la prueba, se conservan los ajustes anteriores. Al desactivar SMTP se vuelve de inmediato a los registros.

Si usas .env, configura estas opciones y ejecuta `docker compose up -d --force-recreate app`. Para TLS implícito usa ssl y el puerto 465.

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_FROM=cards@example.com
SMTP_USERNAME=cards@example.com
SMTP_PASSWORD=replace-with-app-password
```

En /forgot se solicita un código de un solo uso válido durante 30 minutos. Con PUBLIC_BASE_URL en HTTPS se incluye un enlace. Sin SMTP, el propietario puede obtener el código para /reset en la consola.

Sin SMTP, solicita el código en `/forgot` y consulta los registros del contenedor. Restringe el acceso. La última orden genera otro código en la consola.

```bash
docker compose logs --tail=100 app
# docker compose exec app python -m dac_core.setup recovery
```

## Limitación de velocidad de autenticación

Los puntos finales de autenticación sensibles están limitados por IP mediante
una ventana deslizante en memoria (sin dependencias externas):

- `/auth/register`, `/auth/login` — 10 peticiones/minuto
- `/auth/password-reset/*` — 5 peticiones/minuto

Superar el límite devuelve `429 RATE_LIMITED`.

## Privacidad, indexación y registros

AnythingCard es auto-alojado y de un solo usuario por diseño. El operador es a la
vez el controlador de datos y el único titular de la cuenta, por lo que los datos
de la cuenta (email, contenido, medios) pertenecen al propio operador, que tiene
acceso directo a todo (PostgreSQL, volumen de subidas, contenedor). El GDPR
se aplica a los datos de **terceros** que el operador publica o recopila:

- **Las tarjetas publicadas son visibles para todo el mundo.** Archiva una tarjeta para ocultarla. La papelera conserva las tarjetas y sus archivos hasta la eliminación definitiva. Los archivos compartidos se conservan mientras alguna tarjeta o plantilla los utilice.
- **Control de indexación.** Las páginas públicas son indexables por defecto.
  Ajuste `PUBLIC_NO_INDEX=true` para servir `Disallow: /` vía `/robots.txt` y
  `<meta name="robots" content="noindex, nofollow">` en las páginas públicas.
- **Aviso para visitantes.** Ajuste `PRIVACY_NOTICE` para mostrar su propio aviso
  de privacidad (contacto, base legal de publicación, vía para solicitudes de
  borrado) al pie de cada página pública de tarjeta.
- **Cookie de sesión.** La SPA se autentica con una cookie estrictamente
  necesaria `httpOnly`, `SameSite=Strict` (sin rastreo ni banner de
  consentimiento; vía HTTPS active `COOKIE_SECURE=true`). Contiene el mismo JWT
  de corta duración que la app ya emitía y se invalida al cambiar o restablecer
  la contraseña.
- **Los registros de acceso están desactivados por defecto.** La imagen Docker
  arranca con `--no-access-log`, por lo que no se recopilan las IP ni las rutas de
  los visitantes. Para activarlos (p. ej. en depuración), ponga `UVICORN_ACCESS_LOG=1`
  en `.env`; desactívelos de nuevo para el funcionamiento habitual — estos
  registros retienen datos personales (IP de visitantes) sin política de retención.
- **El operador sigue siendo el responsable** de las solicitudes de terceros cuyo
  datos aparecen en tarjetas publicadas (acceso, rectificación, borrado). No hay
  borrado de cuenta autoservicio integrado; para borrarlo todo, restablezca los
  volúmenes `db-data`/`media-data` y vuelva a sembrar.

## Notas de seguridad

- La aplicación se niega a arrancar con una `SECRET_KEY` débil o de marcador de
  posición.
- Los tipos MIME de los medios subidos se restringen a `image/*`, `audio/*`,
  `video/*`.
- Las instalaciones auto-alojadas son de un solo usuario por diseño
  (`SELF_HOSTED=true`): el registro está deshabilitado y los códigos de
  invitación no están disponibles; la única cuenta de propietario se crea con
  `dac_core.db.seed`. El registro multiusuario (invite/open) solo está
  disponible en despliegues alojados (`SELF_HOSTED=false`).
- La travesía de rutas está bloqueada tanto en el fallback de la SPA como en el
  backend de almacenamiento local.
- La autenticación de sesión usa una **cookie `httpOnly`, `SameSite=Strict`**
  (cookie estrictamente necesaria — no requiere banner de consentimiento). El
  atributo `Secure` se fuerza con `COOKIE_SECURE=true` (necesario tras HTTPS,
  ver `.env.example`). La cabecera heredada `Authorization: Bearer` sigue
  aceptándose para scripts y clientes de API. Los tokens se **invalidan al
  cambiar o restablecer la contraseña** mediante un `token_version` por usuario
  (claim `ver` del JWT).
- Se envía una cabecera **Content-Security-Policy** en cada respuesta
  (`default-src 'self'`, estilos en línea permitidos para la SPA;
  `frame-ancestors 'none'` deshabilita el embebido).
- Limitaciones actuales del MVP:
  - Las respuestas de archivos de medios incluyen `X-Content-Type-Options:
    nosniff`.
- Los registros de acceso de uvicorn (IP de visitantes + rutas) están
  **desactivados por defecto** en Docker (`--no-access-log`); actívelos
  temporalmente con `UVICORN_ACCESS_LOG=1`.
- El `deploy/Caddyfile` de ejemplo define HSTS y cabeceras de seguridad
  (`X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`).
- PostgreSQL solo está disponible en la red de Compose. Para acceder desde el equipo local añade el archivo opcional `deploy/db-port.yml`.

## Estructura del proyecto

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

## Licencia

El código fuente de AnythingCard se distribuye bajo la GNU Affero General Public License, solo versión 3 ([AGPL-3.0-only](LICENSE)).

La fuente Manrope se distribuye bajo su propia [SIL Open Font License](web/public/fonts/manrope/LICENSE).
