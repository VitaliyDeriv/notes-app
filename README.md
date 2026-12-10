# Notes App — проєкт для лабораторних робіт з «Технологій DevOps»

Невеликий мікросервісний вебзастосунок для нотаток:

| Компонент   | Стек                     | Порт | Призначення                                    |
|-------------|--------------------------|------|------------------------------------------------|
| `gateway`   | Node.js 22, Express      | 3000 | Веб-UI + проксі `/api/*` до notes-api          |
| `notes-api` | Python 3.13, FastAPI     | 8000 | REST API нотаток (CRUD)                         |
| `db`        | PostgreSQL 16            | 5432 | Зберігання нотаток                              |

```
браузер ──► gateway ──► notes-api ──► PostgreSQL
```

Обидва сервіси мають `/health` (liveness) та `/ready` (readiness), а також `/info`,
що повертає версію та **ім'я хоста (пода)**. Це знадобиться, щоб показати розподіл
трафіку між репліками. Внизу веб-сторінки видно, який под gateway і який под
notes-api обслужили запит.

## Структура репозиторію

```
.
├── services/
│   ├── notes-api/          # FastAPI: app/, tests/, Dockerfile, pyproject.toml (ruff, pytest)
│   └── gateway/            # Express: src/, public/, test/, Dockerfile, eslint.config.js
├── docker-compose.yml      # ЛР1: весь стек однією командою
├── .github/workflows/ci.yml# ЛР2: CI (lint → build → test → image → scan → push)
├── k8s/                    # ЛР3: маніфести Kubernetes, по одному на об'єкт
├── chart/notes-app/        # ЛР4: Helm-чарт
├── scripts/build-images.sh # збірка версій 1.0.0 та 1.1.0 і завантаження в minikube
└── docs/DEMO.md            # покрокові команди для звітів ЛР2–ЛР4
```

---

## ЛР1. Docker і Docker Compose

```bash
cp .env.example .env          # за потреби змініть пароль
docker compose up -d --build
docker compose ps
# відкрити http://localhost:8080
docker compose down           # (-v, щоб видалити і том з даними БД)
```

Особливості Dockerfile:
- multi-stage збірка (залежності окремо від runtime);
- запуск від непривілейованого користувача;
- `HEALTHCHECK` і версія, вшита через `--build-arg APP_VERSION`.

Compose піднімає БД з healthcheck, а сервіси стартують лише після того, як залежність
стане `healthy`. Мережі розділені: gateway не має прямого доступу до БД.

Локальний запуск тестів:

```bash
cd services/notes-api && pip install -r requirements-dev.txt && ruff check . && pytest
cd services/gateway   && npm ci && npm run lint && npm run build && npm test
```

---

## ЛР2. Continuous Integration (GitHub Actions)

Файл: `.github/workflows/ci.yml`. Запускається на `pull_request` і `push` у `main`/`develop`,
а також на теги `v*.*.*`.

| Job                  | Кроки                                                                          |
|----------------------|--------------------------------------------------------------------------------|
| `notes-api`          | ruff (lint, блокуючий) → build (compileall + wheel) → pytest                   |
| `gateway`            | eslint `--max-warnings=0` → build (`npm run build`) → `node --test`            |
| `image (notes-api)`  | `needs` обидва job-и → docker build (load) → Trivy (HIGH/CRITICAL = fail) → push |
| `image (gateway)`    | те саме (matrix, `fail-fast: false`)                                           |

- Job-и сервісів незалежні й виконуються паралельно: падіння одного не скасовує інший.
- Кешування: `setup-python` (pip), `setup-node` (npm), шари Docker у GitHub Actions cache (`type=gha`).
- Ruff виводить помилки у форматі `github`, тому вони з'являються як анотації прямо в PR.
- Публікація в **GHCR** відбувається лише для `push` (не для PR). Вхід через `GITHUB_TOKEN`, облікових даних у репозиторії немає.
- Теги образу: `sha-<short>`, `build-<run_number>`, `latest` (тільки для основної гілки), `X.Y.Z` (для git-тегу `vX.Y.Z`).

Перевірка опублікованого образу:

```bash
docker pull ghcr.io/<owner>/gateway:latest
docker run --rm -p 3000:3000 ghcr.io/<owner>/gateway:latest   # http://localhost:3000/health
```

> GHCR-пакети за замовчуванням приватні. Щоб робити `docker pull` без логіну, у налаштуваннях
> пакета змініть Visibility на Public або виконайте `docker login ghcr.io` з PAT (`read:packages`).

### Захист основної гілки
*Settings → Branches → Add branch ruleset* (або *Branch protection rule*) для `main`:
1. ✅ Require a pull request before merging.
2. ✅ Require status checks to pass, де обов'язкові перевірки такі:
   `notes-api (lint, build, test)`, `gateway (lint, build, test)`,
   `image (notes-api)`, `image (gateway)`.
3. ✅ Do not allow bypassing the above settings (щоб і адміністратор не міг зробити push напряму).

Сценарій демонстрації заблокованого PR описано в `docs/DEMO.md`.

---

## ЛР3. Kubernetes (minikube)

```bash
minikube start --driver=docker
minikube addons enable metrics-server
minikube addons enable ingress

./scripts/build-images.sh            # notes-api:1.0.0/1.1.0, gateway:1.0.0/1.1.0 → minikube
kubectl apply -f k8s/                # усе однією командою
kubectl -n notes-app get pods,deploy,rs,svc,ingress,pvc
minikube service gateway -n notes-app
```

> Використовуються локальні образи (`imagePullPolicy: IfNotPresent`). Щоб брати їх із GHCR,
> замініть `image:` на `ghcr.io/<owner>/notes-api:1.0.0` тощо (після публікації git-тегів
> `v1.0.0` і `v1.1.0`) і, якщо пакет приватний, додайте `imagePullSecrets`.

Об'єкти в каталозі `k8s/`:

| Файл                         | Об'єкт                                                                          |
|------------------------------|---------------------------------------------------------------------------------|
| `00-namespace.yaml`          | Namespace `notes-app` (префікс `00-`, щоб застосовувався першим)                |
| `configmap.yaml`             | ConfigMap `notes-app-config`                                                    |
| `secret.yaml`                | Secret `notes-app-secret`                                                       |
| `notes-api-deployment.yaml`  | 2 репліки, requests/limits, liveness `/health`, readiness `/ready`, RollingUpdate `maxUnavailable: 0` |
| `notes-api-service.yaml`     | ClusterIP :8000                                                                 |
| `gateway-deployment.yaml`    | 2 репліки, ті самі налаштування                                                 |
| `gateway-service.yaml`       | NodePort :30080 → доступ із хоста                                               |
| `ingress.yaml`               | Ingress `notes.local` → gateway                                                 |
| `postgres-pvc.yaml`          | PVC 1Gi для даних БД                                                            |
| `postgres-deployment.yaml`   | PostgreSQL 16 (`Recreate`, том із PVC)                                          |
| `postgres-service.yaml`      | ClusterIP :5432                                                                 |

### Параметри ConfigMap (`notes-app-config`)

| Ключ            | Значення                | Хто використовує            |
|-----------------|-------------------------|-----------------------------|
| `APP_ENV`       | `k8s-dev`               | notes-api, gateway          |
| `LOG_LEVEL`     | `info`                  | notes-api                   |
| `GREETING`      | `Привіт з Kubernetes!`  | gateway (заголовок сторінки) |
| `DB_HOST`       | `postgres`              | notes-api                   |
| `DB_PORT`       | `5432`                  | notes-api                   |
| `DB_NAME`       | `notes`                 | notes-api, postgres         |
| `NOTES_API_URL` | `http://notes-api:8000` | gateway                     |

### Параметри Secret (`notes-app-secret`)

| Ключ          | Опис                                                       |
|---------------|------------------------------------------------------------|
| `DB_USER`     | користувач PostgreSQL                                      |
| `DB_PASSWORD` | пароль PostgreSQL (навчальний, не від реальної системи)    |

---

## ЛР4. Helm-чарт

### `version` чи `appVersion`
- **`version: 0.1.0`** — версія *самого чарта* (шаблонів, values, структури). Її підвищують,
  коли змінюється чарт: додано хук, новий параметр, змінено шаблон.
- **`appVersion: "1.0.0"`** — версія *застосунку*, який розгортає чарт. У цьому проєкті
  вона ж є тегом образів за замовчуванням (`image.tag: ""` → `.Chart.AppVersion`).
  Чарт `0.1.0` може розгортати і `1.0.0`, і `1.1.0` застосунку.

### Встановлення

```bash
kubectl delete -f k8s/        # прибрати реліз ЛР3

helm lint chart/notes-app
helm lint chart/notes-app -f chart/notes-app/values-prod.yaml --set secret.dbPassword=x

# dev
helm install notes chart/notes-app -n notes-app --create-namespace \
  -f chart/notes-app/values-dev.yaml

# prod (пароль передається лише з командного рядка)
helm install notes chart/notes-app -n notes-app --create-namespace \
  -f chart/notes-app/values-prod.yaml --set secret.dbPassword='<пароль>'
```

Імена об'єктів будуються з імені релізу (`<release>-notes-app-api`, `…-gateway`, `…-postgres`…),
тому чарт можна встановити двічі в один кластер (наприклад, релізи `notes` і `notes2`).

### Параметри `values.yaml`

| Параметр                               | За замовчуванням (dev)       | values-prod.yaml        | Опис                                   |
|----------------------------------------|------------------------------|-------------------------|----------------------------------------|
| `config.appEnv`                        | `dev`                        | `prod`                  | → ConfigMap `APP_ENV`                  |
| `config.logLevel`                      | `debug`                      | `warning`               | → `LOG_LEVEL`                          |
| `config.greeting`                      | `Привіт з Helm (dev)!`       | `Notes App`             | → `GREETING`                           |
| `config.dbName`                        | `notes`                      |                         | → `DB_NAME`                            |
| `secret.dbUser`                        | `notes`                      |                         | → Secret `DB_USER`                     |
| `secret.dbPassword`                    | `dev-only-password`          | `""` (обов'язково `--set`) | → Secret `DB_PASSWORD`              |
| `notesApi.replicaCount`                | `1`                          | `3`                     | репліки notes-api                      |
| `notesApi.image.repository`            | `notes-api`                  |                         | репозиторій образу                     |
| `notesApi.image.tag`                   | `""` → `appVersion`          | `1.1.0`                 | тег образу                             |
| `notesApi.image.pullPolicy`            | `IfNotPresent`               |                         |                                        |
| `notesApi.service.type` / `.port`      | `ClusterIP` / `8000`         |                         | сервіс notes-api                       |
| `notesApi.resources`                   | 50m/64Mi → 250m/256Mi        | 100m/128Mi → 500m/512Mi | requests → limits                      |
| `gateway.replicaCount`                 | `1`                          | `3`                     | репліки gateway                        |
| `gateway.image.repository` / `.tag`    | `gateway` / `""`             | `1.1.0`                 |                                        |
| `gateway.service.type`                 | `NodePort`                   |                         |                                        |
| `gateway.service.port` / `.nodePort`   | `80` / `null` (авто)         |                         |                                        |
| `gateway.resources`                    | 50m/64Mi → 250m/128Mi        | 100m/128Mi → 500m/256Mi |                                        |
| `postgres.image.repository` / `.tag`   | `postgres` / `16-alpine`     |                         |                                        |
| `postgres.resources`                   | 100m/128Mi → 500m/512Mi      | 250m/256Mi → 1/1Gi      |                                        |
| `postgres.persistence.enabled`         | `true`                       |                         | створювати PVC (інакше `emptyDir`)     |
| `postgres.persistence.size`            | `1Gi`                        |                         |                                        |
| `postgres.persistence.storageClass`    | `""`                         |                         | `""` → клас за замовчуванням           |
| `ingress.enabled`                      | `false`                      | `true`                  | створювати Ingress                     |
| `ingress.className` / `.host`          | `nginx` / `notes-dev.local`  | `notes.local`           |                                        |
| `hooks.preUpgradeCheck.enabled`        | `true`                       |                         | Job-хук `pre-upgrade` (перевірка БД)   |

### Пріоритет значень (від найнижчого до найвищого)
1. `values.yaml` чарта;
2. файли `-f/--values` у порядку переліку (кожен наступний перекриває попередній);
3. `--set`, `--set-string`, `--set-file` (перекривають усе вище; якщо прапорців кілька, перемагає останній).

Тобто `-f values-prod.yaml --set notesApi.replicaCount=5` дасть 5 реплік, а не 3.

### Завдання на вибір: варіант b (хук і тест)
- `templates/hook-pre-upgrade.yaml` містить Job із `helm.sh/hook: pre-upgrade`. Перед кожним `helm upgrade`
  він перевіряє `pg_isready` до БД. Якщо перевірка не пройде, оновлення перерветься.
- `templates/tests/test-connection.yaml` містить под із `helm.sh/hook: test`, що проходить увесь ланцюжок
  gateway → notes-api → PostgreSQL. Запуск: `helm test notes -n notes-app`.

Повний сценарій демонстрацій (оновлення, історія, відкат, видалення) описано в `docs/DEMO.md`.
