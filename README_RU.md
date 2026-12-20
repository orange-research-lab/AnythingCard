# AnythingCard (dac-core)

*Простое должно быть простым.*

_Перевод английской версии; английская версия — источник истины
([README.md](README.md)). Также см. [INSTALL_RU.md](INSTALL_RU.md)._

Универсальные цифровые карточки с заботой о конфиденциальности. Самостоятельно
размещаемое ядро, объединяющее REST API и одностраничное приложение (SPA),
которые обслуживаются из одного контейнера. Self-hosted-установки
**однопользовательские по замыслу**: один аккаунт владельца управляет всеми
карточками (`SELF_HOSTED=true`, по умолчанию); опциональная регистрация
нескольких аккаунтов с инвайт-кодами доступна на hosted-развёртываниях
(`SELF_HOSTED=false`).

Каждая карточка может содержать произвольный контент (текст, изображения, аудио,
видео, ссылки) и кнопки действий (позвонить, отправить письмо, сообщение в
WhatsApp или Telegram, профили соцсетей — Facebook/Instagram/GitHub/X/LinkedIn/
Threads, Viber, открыть ссылку) — всё организовано в единый
упорядоченный список перемежаемых блоков. Карточки можно публиковать по
публичному URL: `/card/{public_identifier}`.

## Скриншоты

![Панель с демо-карточками](docs/screenshots/dashboard.png)

![Опубликованная демо-карточка AnythingCard](docs/screenshots/card.png)

## Возможности

- REST API в `/api/v1` с автоматической документацией OpenAPI/Swagger
- Браузерное SPA (React + TypeScript, Vite) для создания и редактирования карточек
- Публичные страницы карточек по адресу `/card/{public_identifier}`
- Единая сортировка блоков: контент и кнопки действий находятся в одном списке
  и переупорядочиваются вместе (перемежаются в редакторе и на публичной странице)
- Кнопки действий с иконкой, подписью и значением для звонка, эл. письма,
  WhatsApp, Telegram, профилей соцсетей (Facebook, Instagram, GitHub, X,
  LinkedIn, Threads), Viber и ссылки. Значения проверяются по типу: профили
  соцсетей принимают имена пользователей (латиница, цифры, `.`, `_`, `-`) —
  для GitHub дополнительно запрещены двойные дефисы (`--`)
- JWT-аутентификация с хешированием паролей Argon2
- Сброс пароля (самостоятельный MVP, см. ниже)
- Загрузка медиа с проверкой MIME и подключаемым модулем хранения
- Три цветовые темы (light/dark/orange; по умолчанию следуют настройке ОС);
  интерфейс переведён на английский, испанский, французский и русский
- Блок «Поделиться» на публичных страницах карточек: системный лист шеринга
  (Web Share API), копирование ссылки, email, Telegram, WhatsApp, Viber,
  Facebook, X, LinkedIn, Pinterest и Reddit
- Счётчики просмотров карточек, видимые владельцу на панели управления и в
  редакторе (на публичной странице не показываются)
- Управление индексацией (`robots.txt` + `PUBLIC_NO_INDEX`) и уведомление о
  конфиденциальности от оператора на публичных страницах карточек
- Развёртывание в Docker с PostgreSQL, миграциями и приложением в одном стеке Compose.
  GitHub Actions проверяет backend, миграции, HTTP API и Chromium, Firefox, WebKit при pull request в
  `master`, push в `master` или появлении тега версии, а также при ручном запуске.
  Push в `master` публикует образы AMD64 с тегами `edge` и `sha-<hash>`.
  Тег вида `v1.2.3` публикует версию и `latest` и создаёт GitHub Release.

Файлы остаются в медиатеке до явного удаления. По умолчанию уборка удаляет только временные загрузки (`retained=false`) без ссылок из карточек старше одного часа. Параметр `UNATTACHED_MEDIA_TTL_HOURS` в `.env` меняет срок хранения, а значение `0` отключает автоматическую уборку.

## Технологический стек

| Слой          | Технология                                          |
| ------------- | --------------------------------------------------- |
| Бэкенд        | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic v2    |
| База данных   | PostgreSQL 16 (миграции Alembic)                    |
| Аутентификация| PyJWT (HS256) + хеширование паролей argon2-cffi     |
| Фронтенд      | React 18, TypeScript, Vite, react-router-dom        |
| Развёртывание | Docker / Docker Compose                             |

## Быстрый старт (production)

Для новой установки с Docker Compose 2.24 или новее выполните две команды без создания `.env`. Устанавливать Python на хосте не нужно.

```bash
docker compose up -d --build
docker compose exec app python -m dac_core.setup
```

[Первый запуск внутри Docker](INSTALL_RU.md)

### Альтернатива с файлом окружения

```bash
cp .env.example .env

# Generate a strong SECRET_KEY (required — the app refuses weak/placeholder keys):
python -c "import secrets; print(secrets.token_urlsafe(48))"
#   → paste the output into .env as SECRET_KEY

docker compose up --build
```

После запуска:

- API + Swagger: <http://localhost:8000/api/v1/docs>
- Веб-интерфейс: <http://localhost:8000>
- Публичная карточка: <http://localhost:8000/card/{public_identifier}>

Сервис `app` запускается только после того, как сервис `migrate` завершит
миграции Alembic.

## Конфигурация

Настройки читаются из файла `.env` (см. `.env.example`):

| Переменная            | По умолчанию                                 | Описание                                       |
| --------------------- | -------------------------------------------- | ---------------------------------------------- |
| `DATABASE_URL`        | `postgresql://dac_user:dac_password@localhost:5432/dac_db` | Строка подключения к PostgreSQL |
| `SECRET_KEY`          | — (обязательно)                              | Секрет подписи JWT; должен быть надёжным (≥32 символов) |
| `DEBUG`               | `false`                                      | Режим отладки                                  |
| `UPLOAD_DIR`          | `media`                                      | Каталог для загруженных файлов                 |
| `MAX_UPLOAD_SIZE_MB`  | `100`                                        | Лимит размера одного файла                     |
| `JWT_EXPIRATION_HOURS`| `24`                                         | Время жизни токена доступа                     |
| `API_VERSION`         | `v1`                                         | Версия префикса API (`/api/{version}`)         |
| `CORS_ORIGINS`        | `["http://localhost:3000"]`                  | JSON-массив разрешённых источников             |
| `PUBLIC_BASE_URL`     | *(пусто)*                                    | Публичный домен для ссылок на карточки и медиа (напр. `https://cards.example.com`); см. `INSTALL_RU.md` → *Откройте доступ к карточкам в интернете* |
| `REGISTRATION_MODE`   | `closed`                                     | Политика создания аккаунтов: `closed`, `invite` (нужен инвайт-код), `open`. Применяется только при `SELF_HOSTED=false` |
| `SELF_HOSTED`         | `true`                                      | Self-hosted-установки **однопользовательские по замыслу**: регистрация заблокирована на `closed`, инвайт-коды недоступны. Установите `false` для invite/open-регистрации на hosted-развёртывании |
| `PUBLIC_NO_INDEX`     | `false`                                    | Приказать поисковикам не индексировать публичные страницы карточек (отдаётся через `/robots.txt` и `<meta name="robots">` на публичной странице). Полезно, если на карточках есть персональные данные третьих лиц |
| `PRIVACY_NOTICE`      | *(пусто)*                                 | Текст уведомления о конфиденциальности (простой текст), показываемый внизу каждой публичной карточки (прозрачность GDPR для посетителей). Пусто — уведомление скрыто |
| `COOKIE_NAME`         | `dac_session`                             | Имя сессионной куки для аутентификации (меняется, только если конфликтует с другой кукой на том же домене) |
| `COOKIE_SECURE`       | `false`                                    | Помечать сессионную куку атрибутом `Secure`. Включите `true`, когда приложение доступно по HTTPS (например, за предоставленным Caddy); оставьте `false` для локальной разработки по http |
| `STATIC_DIR`          | `web/dist`                                   | Каталог собранного SPA (обслуживается автоматически) |

## Разработка

### Бэкенд

Предполагается работающий экземпляр PostgreSQL:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .\.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
export TEST_DATABASE_URL=postgresql://dac_user:dac_password@localhost:5432/dac_test   # Windows: set TEST_DATABASE_URL=...
alembic upgrade head
uvicorn main:app --reload
```

### Фронтенд

Dev-сервер Vite на порту 3000, проксирующий `/api` на бэкенд на порту 8000:

```bash
cd web
npm ci
npm run dev
```

Обслуживание собранного SPA требует `web/dist` (создаётся командой
`npm run build`); приложение FastAPI автоматически подключает его при наличии
(`STATIC_DIR`, по умолчанию `web/dist`).

## Тесты

Предварительное условие: база данных PostgreSQL (по умолчанию берётся значение
`TEST_DATABASE_URL`, указанное выше; набор тестов создаёт базу, если она
не существует).

```bash
pytest                              # unit/integration suite
```

Необязательный «живой» набор тестов против запущенного сервера на
`127.0.0.1:8000`:

```bash
.\.venv\Scripts\python.exe -m pytest tests/test_live_api.py -v
```

Для регрессионного теста в Chromium, Firefox, WebKit соберите фронтенд и запустите `npm run test:e2e` в `web/`. Браузер устанавливается командой `npx playwright install chromium firefox webkit`. Для одного браузера можно указать `PLAYWRIGHT_BASE_URL` и добавить `-- --project=chromium`. Для всех браузеров задайте `DATABASE_URL` тестовой базы с миграциями, `SECRET_KEY`, `REGISTRATION_MODE=open` и `SELF_HOSTED=false`.

## Восстановление доступа

SMTP необязателен. В self-hosted откройте **Настройки → Почтовый сервер**, включите отправку, заполните параметры и подтвердите сохранение текущим паролем аккаунта. Затем можно отправить тестовое письмо владельцу. Настройки из веб-интерфейса и консоли действуют сразу и имеют приоритет над SMTP-параметрами окружения. Файл `smtp.json` в томе `config-data` содержит пароль. Альтернативный способ настройки через консоль приведён ниже.

```bash
docker compose exec app python -m dac_core.setup smtp
```

При сохранении через интерфейс или консоль проверяются соединение, сертификат TLS и указанные учётные данные. Письмо при этом не отправляется. При ошибке продолжают действовать прежние настройки. Отключение SMTP сразу возвращает восстановление через логи без проверки соединения.

Для установки через .env задайте параметры ниже и выполните `docker compose up -d --force-recreate app`. Для прямого TLS укажите `ssl` и порт 465. Если сервер не требует авторизации, пропустите логин и пароль.

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_SECURITY=starttls
SMTP_FROM=cards@example.com
SMTP_USERNAME=cards@example.com
SMTP_PASSWORD=replace-with-app-password
```

На /forgot можно запросить одноразовый код на 30 минут. При PUBLIC_BASE_URL с HTTPS письмо содержит также ссылку. Без SMTP владелец self-hosted может получить код для /reset в интерактивной консоли.

Без SMTP запросите код на `/forgot` и посмотрите логи приложения. Ограничьте доступ к логам. При ошибке настроенного SMTP код в логи не попадает. Последняя команда отдельно создаёт новый код в консоли владельца.

```bash
docker compose logs --tail=100 app
# docker compose exec app python -m dac_core.setup recovery
```

## Режимы регистрации

`REGISTRATION_MODE` управляет тем, как создаются новые аккаунты. Он
применяется только к **hosted-развёртываниям** (`SELF_HOSTED=false`):

- **`closed`** — самостоятельная регистрация отключена.
  Создайте первый аккаунт через seed-скрипт:
  ```bash
  docker compose run --rm app python -m dac_core.db.seed \
    --email you@example.com --password 'ChangeMe-8chars-min'
  ```
- **`invite`** — регистрация требует одноразовый инвайт-код. Коды создаются
  оператором:
  ```bash
  docker compose run --rm app python -m dac_core.db.invites generate \
    --count 3 --expires-days 30
  ```
  Управляйте кодами через `python -m dac_core.db.invites list | revoke <id>`
  или через аутентифицированные эндпоинты `/api/v1/invites`.
- **`open`** — зарегистрироваться может любой желающий. Это снова открывает
  перечисление аккаунтов через ответ `409 EMAIL_ALREADY_REGISTERED`, поэтому
  для публичных в интернете инстансов режим не рекомендуется.

**Self-hosted-установки однопользовательские по замыслу.** При установленном
по умолчанию `SELF_HOSTED=true` приложение содержит ровно один аккаунт —
владельца — создаваемый через `dac_core.db.seed`. Регистрация и создание
инвайт-кодов запрещены, а `REGISTRATION_MODE` на старте принудительно
зафиксирован в `closed`. Регистрация нескольких аккаунтов (invite/open)
имеет смысл только на хостируемых управляемых инстансах, где посетители
создают аккаунты сами; для этого установите `SELF_HOSTED=false`.

## Ограничение частоты запросов (rate limiting) в аутентификации

Чувствительные к безопасности эндпоинты аутентификации ограничены по частоте
на IP с помощью скользящего окна в памяти (без внешних зависимостей):

- `/auth/register`, `/auth/login` — 10 запросов в минуту
- `/auth/password-reset/*` — 5 запросов в минуту

Превышение лимита возвращает `429 RATE_LIMITED`.

## Конфиденциальность, индексация и логи

AnythingCard самохостед и однопользовательский по замыслу. Оператор является и
контролёром данных, и единственным владельцем аккаунта, поэтому данные аккаунта
(email, контент, медиа) принадлежат оператору, у которого есть прямой доступ ко
всему (PostgreSQL, том с файлами, контейнер). GDPR применим к данным **третьих
лиц**, которые оператор публикует или собирает:

- **Опубликованные карточки видит весь мир.** Чтобы скрыть карточку, перенесите её в архив. В корзине карточка и файлы хранятся до окончательного удаления. Общие файлы сохраняются, пока их использует хотя бы одна карточка или шаблон.
- **Управление индексацией.** Публичные страницы по умолчанию индексируемы.
  Установите `PUBLIC_NO_INDEX=true`, чтобы отдавать `Disallow: /` через
  `/robots.txt` и `<meta name="robots" content="noindex, nofollow">` на
  публичных страницах.
- **Уведомление для посетителей.** Установите `PRIVACY_NOTICE`, чтобы показать
  собственное заявление о конфиденциальности (контакт, правовое основание для
  публикации, порядок запросов на удаление) внизу каждой публичной карточки.
- **Сессионная кука.** SPA аутентифицируется строго необходимой httpOnly-кукой
  `SameSite=Strict` (без отслеживания и без согласия; за HTTPS поставьте
  `COOKIE_SECURE=true`). Она содержит тот же короткоживущий JWT, что приложение
  выпускало и раньше, и инвалидируется при смене или сбросе пароля.
- **Логи доступа отключены по умолчанию.** Docker-образ запускается с
  `--no-access-log`, поэтому IP-адреса и пути посетителей не собираются. Чтобы
  включить (например, для отладки), задайте `UVICORN_ACCESS_LOG=1` в `.env`;
  в обычной эксплуатации выключайте — в этих логах хранятся персональные данные
  (IP посетителей) без политики хранения.
- **Ответственность по запросам третьих лиц** (доступ, исправление, удаление) на
  данные, опубликованные на карточках, остаётся на операторе. Встроенного
  самообслуживаемого удаления аккаунта нет: для полного сброса пересоздайте тома
  `db-data`/`media-data` и выполните seed заново.

## Заметки по безопасности

- Приложение отказывается запускаться со слабым или «заглушечным» `SECRET_KEY`.
- MIME-типы загружаемых медиа ограничены `image/*`, `audio/*`, `video/*`.
- Self-hosted-установки однопользовательские по замыслу
  (`SELF_HOSTED=true`): регистрация отключена, инвайт-коды недоступны;
  единственный аккаунт владельца создаётся через `dac_core.db.seed`.
  Регистрация нескольких аккаунтов (invite/open) доступна только на
  hosted-развёртываниях (`SELF_HOSTED=false`).
- Переходы по пути (path traversal) заблокированы и в SPA-fallback, и в
  локальном модуле хранения.
- Сессионная аутентификация использует **httpOnly, `SameSite=Strict` куку**
  (строго необходимая кука — баннер согласия не требуется). Атрибут `Secure`
  включается флагом `COOKIE_SECURE=true` (нужен за HTTPS, см. `.env.example`).
  Легаси-заголовок `Authorization: Bearer` по-прежнему принимается для
  скриптов и API-клиентов. Токены **инвалидируются при смене и сбросе пароля**
  через per-user `token_version` (claim `ver` в JWT).
- Заголовок **Content-Security-Policy** ставится в каждый ответ
  (`default-src 'self'`, инлайн-стили разрешены для SPA; `frame-ancestors
  'none'` запрещает встраивание).
- Ограничения текущего MVP:
  - В ответах файлами медиа заголовок `X-Content-Type-Options: nosniff`
    присутствует.
- Логи доступа uvicorn (IP посетителей + пути) **по умолчанию выключены** в
  Docker (`--no-access-log`); временно включить — `UVICORN_ACCESS_LOG=1`.
- Пример `deploy/Caddyfile` задаёт HSTS и защитные заголовки
  (`X-Content-Type-Options`, `Referrer-Policy`, `X-Frame-Options`).
- По умолчанию PostgreSQL доступен только внутри Compose. Для доступа с этого компьютера подключите дополнительный файл `deploy/db-port.yml`.

## Структура проекта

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

## Лицензия

Исходный код AnythingCard распространяется по GNU Affero General Public License исключительно версии 3 ([AGPL-3.0-only](LICENSE)).

На шрифт Manrope распространяется отдельная [SIL Open Font License](web/public/fonts/manrope/LICENSE).
