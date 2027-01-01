# AnythingCard — Guía de instalación

_Traducción de la versión inglesa; la versión inglesa es la fuente de verdad
([INSTALL.md](INSTALL.md))._

Esta guía cubre la instalación y configuración de AnythingCard (dac-core): la
API REST auto-alojada y la SPA de navegador. La vía recomendada es Docker; la
instalación manual para desarrollo se describe en la
[Sección 6](#6-instalación-manual-para-desarrollo).

---

## 1. Requisitos previos

- **Docker** 20.10+ y **Docker Compose** v2.24+
- ~1 GB de espacio libre en disco (imagen + datos de PostgreSQL + medios subidos)
- Una máquina capaz de ejecutar PostgreSQL 16 dentro de un contenedor (Linux,
  macOS o Windows con Docker Desktop / WSL2)

Para la instalación manual (sin Docker), también necesitará:

- Python 3.11+
- Node.js 20+ y npm
- PostgreSQL 16 (instalado localmente o en Docker)

---

## 2. Instalación con Docker (recomendada)

### Instalar la versión publicada

Instala la imagen Docker publicada con Docker Compose 2.24 o posterior. No necesitas el código fuente, una cuenta de GitHub ni Python en el equipo anfitrión.

Descarga [`compose.ghcr.yml`](https://github.com/orange-research-lab/AnythingCard/releases/latest/download/compose.ghcr.yml) desde los archivos de la versión en un directorio de instalación vacío y ejecuta:

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
docker compose -f compose.ghcr.yml exec app python -m dac_core.setup
```

### 2.1 Compilar desde el código fuente

Los siguientes pasos requieren una copia del repositorio con el código fuente. Omítelos si instalaste la imagen publicada.

```bash
git clone <your-repository-url> dac-core
cd dac-core
```

Configura `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB` en `.env` antes de crear la base. Los volúmenes existentes conservan las credenciales originales. Compose ignora `DATABASE_URL`. La aplicación y la base vuelven a iniciarse salvo parada manual. PostgreSQL solo está disponible en la red de Compose. Para acceder desde el equipo local añade el archivo opcional `deploy/db-port.yml`.

Deja `POSTGRES_PASSWORD` vacío para generar una contraseña para una base nueva. Conserva el volumen `db-secret` junto a `db-data`. Las bases existentes conservan su contraseña.

```bash
docker compose -f docker-compose.yml -f deploy/db-port.yml up -d
```

### Primera instalación en Docker

Con Docker Compose 2.24 o posterior, ejecuta estos comandos sin crear `.env`. No se necesita Python en el host.

```bash
docker compose up -d --build
docker compose exec app python -m dac_core.setup web-code
```

Abre [el asistente web](http://localhost:8000/setup) e introduce el código de un solo uso que aparece en la consola. Es válido durante 30 minutos. Para un servidor remoto, usa HTTPS o un túnel SSH. Al crear el propietario, el servidor añade las tarjetas de ejemplo y se inicia automáticamente. SMTP se puede configurar después de iniciar sesión. Con una imagen publicada que incluya el asistente, añade `-f compose.ghcr.yml` a los comandos de Compose y omite `--build`.

Para configurar desde la consola o restaurar una copia, ejecuta `docker compose exec app python -m dac_core.setup --lang es`. Elige 1 para crear el propietario y las tarjetas de ejemplo o 2 para restaurar una copia en una base vacía. Copia el ZIP con `docker compose cp backup.zip app:/tmp/backup.zip` e indica `/tmp/backup.zip`. Conserva el volumen `config-data` con la clave generada y los ajustes. Las variables de entorno tienen prioridad.

### 2.2 Configurar el entorno

Copie la plantilla y complete los valores requeridos:

```bash
cp .env.example .env
```

Genere una **`SECRET_KEY` fuerte** — la aplicación se niega a arrancar con un
valor débil o de marcador de posición:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Abra `.env` y pegue la salida como valor de `SECRET_KEY`. Revise las demás
variables (`DATABASE_URL`, `UPLOAD_DIR`, `CORS_ORIGINS`, …); los valores por
defecto son adecuados para una primera instalación.

> **Seguridad:** antes del primer seed, decida las credenciales de su cuenta
> inicial y defínalas ahora (ver
> [Sección 3](#3-crear-el-primer-usuario-seed-de-la-base-de-datos)). Es mucho
> más seguro hacer el seed con sus propias credenciales que usar los valores por
> defecto.

### 2.3 Compilar e iniciar la pila

```bash
docker compose up --build -d
```

Esto inicia tres servicios:

- `db` — PostgreSQL 16 (con volumen persistente)
- `migrate` — ejecuta las migraciones de Alembic y termina
- `app` — el backend FastAPI + la SPA compilada (espera a `migrate`)

### 2.4 Usar una imagen precompilada (opcional)

Descarga `compose.ghcr.yml` de los archivos de la [versión v1.0.7](https://github.com/orange-research-lab/AnythingCard/releases/tag/v1.0.7) en el directorio de instalación. La etiqueta incluye imágenes para `linux/amd64` y `linux/arm64`. Docker selecciona automáticamente la variante adecuada. Puedes descargar la imagen pública sin iniciar sesión.

El archivo Compose público usa esta versión de forma predeterminada. También puedes fijarla en `.env` junto al archivo Compose.

```dotenv
DAC_IMAGE_TAG=v1.0.7
```

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
docker compose -f compose.ghcr.yml exec app python -m dac_core.setup --lang es
```

### 2.5 Verificar la instalación

Ejecuta `sh deploy/status.sh` para ver el estado de la instalación. Si `settings.json` está dañado, restaura el volumen de configuración desde una copia de confianza.

Abra en un navegador:

- Interfaz web: <http://localhost:8000>
- Documentación de la API (Swagger): <http://localhost:8000/api/v1/docs>

Compruebe el estado de los servicios:

```bash
docker compose ps
docker compose logs app
```

Para un repositorio privado de GitHub, conecta al servidor un archivo de token con permiso de lectura de Contents. Usa una compilación compatible con `GITHUB_RELEASE_TOKEN_FILE`. [Configuración de la búsqueda de actualizaciones](INSTALL.md#checking-updates-for-a-private-repository)

---

## 3. Crear el primer usuario (seed de la base de datos)

> **De un solo usuario por diseño.** Las instalaciones auto-alojadas contienen
> exactamente una cuenta: la del propietario. El registro y los códigos de
> invitación no están disponibles (`SELF_HOSTED=true`, por defecto). Los
> despliegues alojados que deseen registro establecen `SELF_HOSTED=false`
> (consulte README → *Modos de registro*).

El script de seed crea una cuenta de usuario. **No** se ejecuta automáticamente.

```bash
docker compose run --rm app python -m dac_core.db.seed
```

### Credenciales por defecto

Si no las ha sustituido, el seed crea la siguiente cuenta:

| Campo    | Valor              |
| -------- | ------------------ |
| Usuario  | `user@example.com` |
| Contraseña | `password123`    |

> ## ADVERTENCIA
>
> La contraseña por defecto `password123` es conocida públicamente y
> trivialmente adivinable. **DEBE cambiarla inmediatamente después del primer
> inicio de sesión** (ver
> [Sección 4](#4-cambiar-la-contraseña-por-defecto-obligatorio)). Dejarla en su
> lugar permite que cualquiera tome el control de su instancia.

### Sustituir las credenciales en el seed

Pásselas con las opciones de línea de comandos:

```bash
docker compose run --rm app python -m dac_core.db.seed \
  --email admin@example.com \
  --password 'ChangeMe-8chars-min'
```

O defínalas en `.env` (leídas automáticamente por el seed):

```dotenv
DAC_SEED_EMAIL=admin@example.com
DAC_SEED_PASSWORD=ChangeMe-8chars-min
```

El seed muestra una advertencia cada vez que se invoca con la contraseña por
defecto.

La instalación crea cinco ejemplos públicos y dos borradores en el idioma elegido. La música y el vídeo comparten tarjeta. La reinstalación y la restauración no añaden ejemplos a cuentas existentes. La indexación de la cuenta está activa por defecto. Cada tarjeta puede heredar, permitir o impedir la indexación. La prohibición global tiene prioridad. Las tarjetas excluidas siguen disponibles por enlace y QR, llevan noindex y desaparecen de /sitemap.xml.

En **Ajustes → Copias automáticas**, elija un [perfil de Compose](deploy/BACKUP.md), inicie una copia y compruebe el resultado. El intervalo inicial es de 24 horas y la conservación local de 30 días. Cero horas activa el modo manual. La eliminación remota requiere permiso en el perfil, una cantidad positiva de copias y confirmación del propietario. Solo se eliminan las cargas verificadas registradas con esa política activa.

```sh
export COMPOSE_FILE=compose.ghcr.yml:deploy/backup-worker.yml
docker compose build backup
docker compose up -d app backup
```

Termine la instalación antes de activar el servicio. Use docker-compose.yml para una compilación local. Guarde las claves en backup-keys y la identidad age sin conexión. Para una copia en frío, suspenda el tráfico y las escrituras externas, detenga los dos servicios y mantenga PostgreSQL activo. Guarde el archivo cifrado y su suma fuera del servidor. En un servidor limpio use otro proyecto y la imagen original. Monte la clave solo para descifrar. Compruebe el estado, el acceso y los archivos multimedia antes de redirigir el tráfico. Conserve el proyecto anterior para revertir el cambio.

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

## 4. Cambiar la contraseña por defecto (obligatorio)

Después del primer inicio de sesión con las credenciales por defecto, cambie la
contraseña con cualquiera de los siguientes métodos.

### Opción A — Interfaz web (la más sencilla)

1. Inicie sesión en <http://localhost:8000/login> con `user@example.com` /
   `password123`.
2. Abra **Configuración** desde el panel de control.
3. En **Cambiar contraseña**, introduzca la contraseña actual, la nueva
   contraseña (al menos 8 caracteres) y la confirmación.
4. Cierre sesión y vuelva a iniciarla con la nueva contraseña.

### Opción B — API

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

Después, inicie sesión con `user@example.com` / `ChangeMe-8chars-min`.

### Opción C — Volver a sembrar desde cero (opción nuclear)

Si prefiere una cuenta limpia (o ha perdido la contraseña por completo), elimine
el usuario y vuelva a ejecutar el seed:

```bash
docker compose exec db psql -U dac_user -d dac_db \
  -c "DELETE FROM \"user\" WHERE email = 'user@example.com';"

docker compose run --rm app python -m dac_core.db.seed \
  --email admin@example.com --password 'ChangeMe-8chars-min'
```

> Las credenciales por defecto son conocidas por todos los que leen esta guía;
> nunca implemente con los valores de seed por defecto en una dirección
> accesible desde Internet.

---

## 5. Exponer las tarjetas en Internet (dominio público)

Las tarjetas publicadas viven en `/card/{public_identifier}`. Para hacerlas
accesibles desde Internet bajo su propio dominio:

### 5.1 Definir el dominio público

Añada el dominio a `.env` para que el backend construya enlaces compartibles
absolutos (URL de tarjetas y de medios subidos):

```dotenv
PUBLIC_BASE_URL=https://cards.example.com
```

Reinicie la pila:

```bash
docker compose up -d
```

> Cuando `PUBLIC_BASE_URL` está vacío, los enlaces son relativos (apropiado para
> localhost / acceso por IP). Una vez definido, los enlaces de tarjetas copiados
> y las URL de medios apuntan a su dominio.

### 5.2 Apuntar el DNS a su host

Cree un registro `A` (o `AAAA`) para `cards.example.com` que apunte a la IP
pública de la máquina que ejecuta Docker.

### 5.3 Poner un proxy inverso TLS delante

La aplicación sirve HTTP simple en el puerto 8000. Para uso en producción
necesita un proxy inverso que termine HTTPS. Se proporciona una configuración de
Caddy lista para usar:



### HTTPS · [Caddy](deploy/Caddyfile) / [Nginx](deploy/nginx.conf)

En un VPS Linux nuevo, apunte el DNS al servidor, abra TCP 80/443 e inicie Caddy para HTTPS automático. Como alternativa, instale Nginx con certificados y renovación existentes. Copie nginx.conf a /etc/nginx/conf.d/anythingcard.conf, ajuste dominio y certificados, ejecute nginx -t y recargue la configuración. Use un solo proxy. Indique la URL HTTPS al instalar. Ajuste el límite de 1 GiB para archivos grandes.

`DAC_HTTP_PORT=127.0.0.1:8000` · [INSTALL](INSTALL_ES.md)

```bash
cat deploy/Caddyfile        # replace cards.example.com with your domain
docker run -d --name caddy \
  -v $PWD/deploy/Caddyfile:/etc/caddy/Caddyfile \
  -v caddy_data:/data \
  -v caddy_config:/config \
  --network host \
  caddy:2
```

Caddy obtiene y renueva automáticamente los certificados de Let's Encrypt. Un
proxy inverso nginx/apache con TLS funciona igual de bien — solo reenvíe el
tráfico a `http://127.0.0.1:8000`.

### 5.4 Verificación

Abra <https://cards.example.com> y
<https://cards.example.com/card/{your-public-identifier}> desde un dispositivo
fuera de su red.

---

## 6. Instalación manual (para desarrollo)

### 6.1 Backend

Comenzando desde la raíz del repositorio:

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

El servidor Vite hace de proxy de las peticiones `/api` hacia el backend en el
puerto 8000. Para una SPA tipo producción dentro del proceso de Python,
compílela y deje que el backend sirva `web/dist`:

```bash
cd web && npm run build
```

### 6.3 Seed (manual)

```bash
python -m dac_core.db.seed --email user@example.com --password 'ChangeMe-8chars-min'
```

---

## 7. Actualización

Antes de actualizar, guarda la revisión o el identificador de imagen, el archivo Compose y una copia con el script de abajo. Protege config.tar.gz porque contiene secretos. Conserva .env por separado. Evita cambios durante la actualización.

```bash
git pull
docker compose up --build -d
```

Para actualizar una instalación desde GHCR, descarga el archivo de Compose de la versión elegida y pon su etiqueta en `DAC_IMAGE_TAG` en el `.env` existente. Conserva el nombre del proyecto Compose y sus volúmenes, descarga la imagen e inicia los servicios.

```bash
docker compose -f compose.ghcr.yml pull
docker compose -f compose.ghcr.yml up -d
```

Las migraciones se ejecutan automáticamente en el servicio `migrate` antes de
que arranque la aplicación. Haga copia de seguridad de sus volúmenes primero si
Copia PostgreSQL y los archivos multimedia juntos desde el directorio del proyecto Compose. El script detiene brevemente la aplicación en ejecución y la vuelve a iniciar.

Para usar una copia ZIP desde Ajustes o restaurarla durante una instalación nueva, consulta la [guía de copias en inglés](INSTALL.md#back-up-and-restore-from-settings).

```bash
sh deploy/backup.sh /path/to/backups
```

Restaura en volúmenes nuevos de Compose, con PostgreSQL en ejecución y la aplicación detenida. Usa la misma versión y conserva la configuración, incluido `.env`, por separado en un lugar protegido. Comprueba el arranque antes de actualizar.

Usa una copia de confianza y compila primero las imágenes de la misma versión. El script comprueba los tres archivos y exige volúmenes vacíos y la confirmación RESTORE. Si falla después, repite con volúmenes nuevos. Protege config.tar.gz y guarda .env por separado.

```bash
backup=/path/to/backups/anythingcard-YYYYMMDDTHHMMSSZ-XXXXXX
sh deploy/restore.sh "$backup"
```

La opción **Verificar archivo** comprueba el ZIP sin restaurarlo. Las copias de Compose incluyen `versions.txt` y `SHA256SUMS`. Usa `sh deploy/restore.sh --check "$backup"` para comprobar una copia. Usa `--legacy` para restaurar una copia antigua de confianza sin sumas de verificación.

#### Programar copias verificadas

En una instalación desde GHCR, guarda `backup.sh`, `restore.sh` y `scheduled_backup.py` de la misma versión en el subdirectorio `deploy/` junto a `compose.ghcr.yml`. Si la versión no incluye los scripts como archivos de descarga, copia el directorio `deploy/` desde el archivo de código fuente de esa etiqueta. Para ejecutar la copia o la restauración manual de GHCR, antepón `COMPOSE_FILE=compose.ghcr.yml` al comando `sh`.

Usa Python 3.11 o posterior en el host Docker y un directorio de copias privado por proyecto Compose. El script verifica las sumas de comprobación, el volcado de PostgreSQL y los archivos antes de publicar la copia. Tras una ejecución satisfactoria, elimina solo las copias programadas verificadas que han superado el plazo de conservación, de 30 días por defecto. Si falla, conserva las copias anteriores. La aplicación se detiene brevemente al crear la copia.

Ejemplo para el `crontab` del usuario que ejecuta Compose. Crea una copia cada día a las 02:15. Ajusta las rutas y prueba primero el comando con ese mismo usuario.

```cron
PATH=/usr/local/bin:/usr/bin:/bin
15 2 * * * /usr/bin/python3 /opt/anythingcard/deploy/scheduled_backup.py /srv/anythingcard-backups --project-dir /opt/anythingcard --compose-file compose.ghcr.yml --retain-days 30
```

En una instalación desde el código fuente, omite `--compose-file` para usar el archivo predeterminado. Si usas `COMPOSE_PROJECT_NAME` o archivos Compose adicionales, conserva el nombre del proyecto y repite `--compose-file` en el mismo orden. Guarda una copia de `.env` por separado.

---

### Verificación y reversión

Comprueba el estado de Docker, inicia sesión y verifica una tarjeta pública y sus archivos. Termina primero el asistente en instalaciones nuevas.

```bash
docker compose ps
curl --fail http://127.0.0.1:8000/healthz
```

Si falla, detén la aplicación, recupera la versión y el archivo Compose anteriores y usa un nombre de proyecto nuevo con puertos libres. Reconstruye o descarga las imágenes. Restaura la copia previa en volúmenes nuevos como se indica arriba. Conserva los volúmenes actualizados. Verifica antes de cambiar el tráfico. Los cambios posteriores a la copia no se restauran.

En Ajustes del sistema puedes verificar los componentes y cambiar las preferencias con tu contraseña. El límite es 0–100 MiB. Cero desactiva las cargas. La prueba SMTP es independiente. Usa --lang es para el asistente.

## 8. Solución de problemas

| Síntoma                                  | Causa / solución                            |
| ---------------------------------------- | ------------------------------------------- |
| La aplicación no arranca con error de `SECRET_KEY` | Ponga una clave fuerte (≥32 caracteres, no un marcador de posición) en `.env` |
| `app` nunca queda healthy                | `migrate` puede haber fallado; compruebe `docker compose logs migrate` |
| El puerto 5432 ya está en uso            | Elige un puerto libre con DAC_DB_PORT en .env |
| La tarjeta pública devuelve 404          | La tarjeta debe estar **publicada** y usar un `public_identifier` único |
| Contraseña olvidada                      | Ver [Opción C](#opción-c--volver-a-sembrar-desde-cero-opción-nuclear) |

---

Si algo no está claro, consulte el [README_ES.md](README_ES.md) para un resumen
general, la estructura del proyecto y la documentación de la API en
<http://localhost:8000/api/v1/docs>.
