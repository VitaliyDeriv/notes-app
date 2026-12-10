# Notes App — як запускати і що показувати на здачі ЛР1–ЛР4

## Перед початком

За 10 хвилин до здачі запустіть Docker Desktop і minikube: кластер стартує 1–2 хвилини, і викладач не чекатиме. Усі команди виконуються в терміналі PyCharm (Git Bash), у корені проєкту `notes-app`.

1. Запустіть **Docker Desktop** і дочекайтесь статусу *Engine running*.
2. Відкрийте проєкт у **PyCharm**, унизу відкрийте вкладку **Terminal**.
3. Перевірте, що ви в корені проєкту:

```bash
pwd
ls
```

4. Відкрийте у браузері три вкладки: ваш репозиторій на GitHub, вкладку **Actions** і вкладку **Packages** у профілі.
5. Якщо здаєте ЛР3 чи ЛР4, одразу запустіть кластер:

```bash
minikube start --driver=docker
```

Під кожним кроком нижче є рядок **Показати** — саме це викладач має побачити на екрані або на скриншоті у звіті.

## Файли проєкту і для чого кожен

Застосунок має три частини: браузер → **gateway** (Node.js) → **notes-api** (Python) → **PostgreSQL**. Gateway віддає вебсторінку і пересилає запити `/api/...` до notes-api, notes-api зберігає нотатки в базі.

| Файл | Лаба | Що робить |
| --- | --- | --- |
| `services/notes-api/app/main.py` | 1 | REST API: `/notes` (список, створення, видалення), `/health`, `/ready`, `/info` |
| `services/notes-api/app/repository.py` | 1 | Робота з PostgreSQL; для тестів — сховище в пам'яті |
| `services/notes-api/app/config.py` | 1 | Читає налаштування зі змінних оточення (`DB_HOST`, `DB_PASSWORD`…) |
| `services/notes-api/tests/test_api.py` | 1, 2 | 8 юніт-тестів API |
| `services/notes-api/pyproject.toml` | 2 | Налаштування лінтера ruff і pytest |
| `services/gateway/src/app.js` | 1 | Express: сторінка, проксі `/api/*`, `/health`, `/ready`, `/info` |
| `services/gateway/src/server.js` | 1 | Запуск сервера, коректне завершення при SIGTERM (для rolling update) |
| `services/gateway/public/index.html` | 1 | Вебсторінка; внизу видно версію та ім'я пода |
| `services/gateway/test/app.test.js` | 1, 2 | 8 юніт-тестів gateway |
| `services/gateway/eslint.config.js` | 2 | Правила лінтера ESLint |
| `services/*/Dockerfile` | 1 | Збірка образу: дві стадії, не-root користувач, HEALTHCHECK |
| `docker-compose.yml` + `.env.example` | 1 | Весь стек однією командою |
| `.github/workflows/ci.yml` | 2 | Пайплайн: lint → build → test → образ → Trivy → публікація в GHCR |
| `scripts/build-images.sh` | 3 | Збирає версії 1.0.0 і 1.1.0 і завантажує їх у minikube |
| `k8s/*.yaml` | 3 | 11 маніфестів: Namespace, ConfigMap, Secret, 3 Deployment, 3 Service, Ingress, PVC |
| `chart/notes-app/Chart.yaml` | 4 | Назва, `version` (чарта) і `appVersion` (застосунку) |
| `chart/notes-app/values*.yaml` | 4 | Параметри: базові (dev), `values-dev.yaml`, `values-prod.yaml` |
| `chart/notes-app/templates/*` | 4 | Ті самі маніфести, але з `{{ .Values... }}` замість жорстких значень |
| `templates/_helpers.tpl` | 4 | Спільні шаблони імен і міток |
| `templates/hook-pre-upgrade.yaml` | 4 | Хук: перевіряє БД перед `helm upgrade` |
| `templates/tests/test-connection.yaml` | 4 | Тест для `helm test` |
| `templates/NOTES.txt` | 4 | Підказка після встановлення |
| `README.md`, `docs/DEMO.md` | усі | Опис проєкту, таблиці параметрів, усі команди |

## ЛР1. Docker і Docker Compose

Мета показу: проєкт із трьох частин (gateway, notes-api, PostgreSQL) збирається з Dockerfile і повністю піднімається однією командою.

**Крок 1. Структура проєкту.** Розгорніть дерево зліва в PyCharm: `services/notes-api`, `services/gateway`, `docker-compose.yml`. Показати: що проєкт складається з двох сервісів і бази даних, а тести лежать у `services/notes-api/tests` і `services/gateway/test`.

**Крок 2. Dockerfile.** Відкрийте `services/notes-api/Dockerfile` і `services/gateway/Dockerfile`. Показати і пояснити: дві стадії (залежності окремо, runtime окремо), запуск не від root (`USER`), `HEALTHCHECK`, версія через `ARG APP_VERSION`.

**Крок 3. docker-compose.yml.** Відкрийте файл. Показати: три сервіси, том `db-data` для бази, `depends_on` з `condition: service_healthy`, дві мережі (gateway не бачить базу напряму), пароль береться з `.env`.

**Крок 4. Запуск.**

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
```

Показати: три контейнери зі статусом `running (healthy)`.

**Крок 5. Застосунок працює.** Відкрийте http://localhost:8080, додайте 2–3 нотатки, видаліть одну. Показати: нотатки зберігаються в БД — після `docker compose restart notes-api` і оновлення сторінки вони на місці.

**Крок 6. Тести.** Відкрийте `services/notes-api/tests/test_api.py` і `services/gateway/test/app.test.js`. Показати: по 8 тестів на сервіс (здоров'я, створення, видалення, валідація, недоступна БД). Вони запускаються автоматично в CI — результат показуєте в ЛР2.

**Крок 7. GitHub.** Покажіть репозиторій у браузері з усіма файлами.

**Після показу:**

```bash
docker compose down
```

## ЛР2. Continuous Integration

Мета показу: кожен PR і push автоматично проходить лінт, збірку і тести обох сервісів; образи збираються, скануються і публікуються в GHCR; у main не можна злити зламаний код.

### Одноразове налаштування (зробити до здачі)

1. GitHub → репозиторій → **Settings → Actions → General → Workflow permissions** → **Read and write permissions** → Save.
2. Зробіть push у main і дочекайтесь першого зеленого запуску у вкладці **Actions**.
3. **Settings → Branches → Add branch protection rule**: шаблон `main`, увімкнути *Require a pull request before merging*, *Require status checks to pass* (додати 4 перевірки: `notes-api (lint, build, test)`, `gateway (lint, build, test)`, `image (notes-api)`, `image (gateway)`), *Do not allow bypassing the above settings* → Save.
4. Створіть тег версії: у PyCharm **Git → New Tag** → `v1.0.0`, потім **Git → Push** з галочкою *Push Tags*.
5. Профіль → **Packages** → `notes-api` → *Package settings* → *Change visibility* → **Public**. Те саме для `gateway`.

### На здачі

**Крок 1. Файл пайплайну.** Відкрийте `.github/workflows/ci.yml`. Показати і пояснити:

- `on:` — запуск на `pull_request` і `push` у `main`/`develop`, а також на теги `v*`;
- job `notes-api`: кроки *Lint (ruff)* → *Build* → *Test*;
- job `gateway`: *Lint (eslint)* → *Build* → *Test*;
- `cache: pip` і `cache: npm` — кешування залежностей;
- job `image`: `needs: [notes-api, gateway]` — стартує лише після успіху обох; `matrix` по двох сервісах, `fail-fast: false`;
- крок *Scan image (Trivy)* з `exit-code: 1` — блокує при HIGH/CRITICAL вразливостях;
- кроки логіну й push мають `if: github.event_name == 'push'` — для PR образ лише збирається;
- теги: `sha-…`, `build-N`, `latest` (тільки main), `1.0.0` (з git-тегу);
- пароль до реєстру — `secrets.GITHUB_TOKEN`, у репозиторії облікових даних немає.

**Крок 2. Успішний запуск.** Вкладка **Actions** → останній запуск. Показати: схему, де `notes-api` і `gateway` йдуть паралельно, а дві `image` — після них; всі зелені. Відкрийте job `notes-api` і розгорніть кроки Lint/Build/Test. У кроці *setup-python* знайдіть рядок про відновлення кешу (*Cache restored*).

**Крок 3. Статус у PR.** У PyCharm створіть гілку `feature/demo` (праворуч унизу назва гілки → **New Branch**), змініть рядок у `README.md`, **Git → Commit** → **Commit and Push**. На GitHub → **Compare & pull request** → Create. Показати: блок перевірок у PR, усі 4 зелені, кнопка Merge активна. Злийте PR.

**Крок 4. Заблокований PR.** Створіть гілку `demo/broken`. У `services/notes-api/app/main.py` замініть `"status": "ok"` на `"status": "broken"` (ламає тест) **або** додайте в кінець `services/gateway/src/app.js` рядок `var unused = 1;` (ламає лінт). Commit and Push → створіть PR. Показати: червона перевірка, у логах — який тест/правило впало, кнопка Merge заблокована з написом *Required statuses must pass*. Закрийте PR без злиття.

**Крок 5. Захист гілки.** **Settings → Branches** → правило для `main`. Показати: увімкнені пункти і список обов'язкових перевірок.

**Крок 6. Образи в реєстрі.** Профіль → **Packages** → `notes-api`. Показати: теги `latest`, `sha-…`, `build-…`, `1.0.0`.

**Крок 7. Образ працює.** У терміналі PyCharm (замініть `<логін>` на свій, малими літерами):

```bash
docker pull ghcr.io/<логін>/notes-api:latest
docker run --rm -e STORAGE=memory -p 8000:8000 ghcr.io/<логін>/notes-api:latest
```

Відкрийте http://localhost:8000/info і http://localhost:8000/docs. Показати: JSON з версією і сторінку Swagger. Зупинка — `Ctrl+C`.

## ЛР3. Kubernetes (minikube)

Мета показу: застосунок описано маніфестами в `k8s/`, він розгортається однією командою, самовідновлюється, масштабується, оновлюється без простою і відкочується.

У Git Bash на Windows команда `grep` працює, а `watch` — ні; замість `-w` можна просто повторювати команду.

### Кластер (пункт 2)

**Крок 1. Запуск і перевірка.**

```bash
minikube start --driver=docker
kubectl get nodes -o wide
kubectl get pods -n kube-system
```

Показати: вузол `minikube` у стані `Ready`, системні поди `Running`.

**Крок 2. Доповнення.**

```bash
minikube addons enable metrics-server
minikube addons enable ingress
minikube addons list | grep -E "metrics-server|ingress"
```

Показати: обидва `enabled`.

### Образи (пункт 1)

**Крок 3. Збірка версій 1.0.0 і 1.1.0.**

```bash
./scripts/build-images.sh
minikube image ls | grep -E "notes-api|gateway"
```

Показати: 4 образи — `notes-api:1.0.0`, `notes-api:1.1.0`, `gateway:1.0.0`, `gateway:1.1.0`. Тег `latest` не використовується.

### Маніфести (пункти 3–4)

**Крок 4.** Відкрийте в PyCharm папку `k8s/` і пройдіться по файлах:

- `00-namespace.yaml` — окремий namespace `notes-app` (цифри в назві, щоб він створювався першим);
- `notes-api-deployment.yaml` — `replicas: 2`, однакові `labels` і `selector`, `resources` (requests/limits), `livenessProbe` на `/health`, `readinessProbe` на `/ready`, `maxUnavailable: 0`;
- `configmap.yaml` — 7 параметрів (APP_ENV, LOG_LEVEL, GREETING, DB_HOST, DB_PORT, DB_NAME, NOTES_API_URL), підключені як змінні оточення (`envFrom`);
- `secret.yaml` — DB_USER і DB_PASSWORD (навчальний пароль);
- `gateway-service.yaml` — NodePort 30080 для доступу з хоста; `notes-api-service.yaml` і `postgres-service.yaml` — ClusterIP всередині кластера;
- `ingress.yaml` — домен `notes.local`;
- `postgres-pvc.yaml` — том на 1Gi для бази.

### Розгортання (пункт 5)

**Крок 5. Одна команда.**

```bash
kubectl apply -f k8s/
kubectl -n notes-app get pods -w
```

Дочекайтесь, поки всі 5 подів стануть `1/1 Running`, потім `Ctrl+C`.

**Крок 6. Перелік об'єктів.**

```bash
kubectl -n notes-app get pods,deployments,replicasets,services,ingress,pvc
```

Показати: 5 подів, 3 Deployment, 3 ReplicaSet, 3 Service, Ingress, PVC зі статусом `Bound`.

**Крок 7. Застосунок у браузері.**

```bash
minikube service gateway -n notes-app
```

Відкриється браузер (термінал не закривати). Показати: сторінку з текстом «Привіт з Kubernetes!» — він узятий із ConfigMap; додайте нотатку.

**Крок 8. ConfigMap і Secret у контейнері.**

```bash
kubectl -n notes-app exec deploy/notes-api -- env | grep -E "APP_ENV|LOG_LEVEL|DB_"
kubectl -n notes-app exec deploy/gateway -- printenv GREETING NOTES_API_URL
```

Показати: значення з ConfigMap і пароль із Secret усередині контейнера.

### Життєвий цикл (пункт 6)

**Крок 9. Самовідновлення.**

```bash
kubectl -n notes-app get pods -l app.kubernetes.io/name=gateway
kubectl -n notes-app delete pod <ім'я одного з подів>
kubectl -n notes-app get pods -l app.kubernetes.io/name=gateway
```

Показати: видалений под зник, а замість нього з'явився новий з іншим ім'ям і малим AGE.

**Крок 10. Масштабування і розподіл трафіку.** Відкрийте другий термінал (кнопка «+» у вкладці Terminal) і запустіть там `minikube service gateway -n notes-app --url` — він виведе адресу на кшталт `http://127.0.0.1:54321`. У першому терміналі:

```bash
kubectl -n notes-app scale deployment gateway --replicas=4
kubectl -n notes-app get pods -o wide
URL=http://127.0.0.1:54321     # ваша адреса з другого терміналу
for i in 1 2 3 4 5 6 7 8 9 10; do curl -s $URL/info; echo; done
kubectl top pods -n notes-app
```

Показати: 4 поди gateway; у відповідях `hostname` змінюється — запити йдуть на різні поди. На сторінці внизу теж видно ім'я пода, яке змінюється після оновлення сторінки.

**Крок 11. Rolling update без простою.** У другому терміналі (зупиніть попереднє `Ctrl+C`, адресу залиште) запустіть безперервну перевірку:

```bash
while true; do curl -s -o /dev/null -w "%{http_code} " http://127.0.0.1:54321/health; sleep 0.3; done
```

У першому:

```bash
kubectl -n notes-app set image deployment/gateway gateway=gateway:1.1.0
kubectl -n notes-app annotate deployment/gateway kubernetes.io/change-cause="gateway 1.1.0" --overwrite
kubectl -n notes-app rollout status deployment/gateway
```

Показати: поди замінюються по одному; у другому терміналі лише `200` — застосунок увесь час доступний. На сторінці версія gateway стала `1.1.0`.

> Якщо `minikube service --url` закрили, тунель зник. Тоді спочатку знову запустіть його, а цикл — у третьому терміналі.

**Крок 12. Історія і відкат.**

```bash
kubectl -n notes-app rollout history deployment/gateway
kubectl -n notes-app rollout undo deployment/gateway
kubectl -n notes-app rollout status deployment/gateway
kubectl -n notes-app rollout history deployment/gateway
kubectl -n notes-app get deployment gateway -o jsonpath="{.spec.template.spec.containers[0].image}"; echo
```

Показати: дві ревізії з підписами «gateway 1.0.0» і «gateway 1.1.0»; після відкату образ знову `gateway:1.0.0`.

### Діагностика (пункт 7)

**Крок 13. Неіснуючий тег.**

```bash
kubectl -n notes-app set image deployment/notes-api notes-api=notes-api:9.9.9
kubectl -n notes-app get pods -l app.kubernetes.io/name=notes-api
```

Показати: новий под у стані `ErrImagePull` / `ImagePullBackOff`, а два старі далі `Running` — застосунок працює (це заслуга `maxUnavailable: 0`).

**Крок 14. Причина.**

```bash
kubectl -n notes-app describe pod <проблемний под>
kubectl -n notes-app get events --sort-by=.lastTimestamp | tail -15
```

Показати: у розділі Events рядок на кшталт `Failed to pull image "notes-api:9.9.9" … not found`.

**Крок 15. Логи і вхід у контейнер.**

```bash
kubectl -n notes-app logs deploy/notes-api --tail=20
kubectl -n notes-app exec -it deploy/notes-api -- sh
```

Усередині контейнера:

```bash
whoami
ls /app
env | grep DB_
exit
```

Показати: логи запитів uvicorn; користувач `app` (не root), файли застосунку.

> Якщо Git Bash пише «the input device is not a TTY», додайте `winpty` на початок: `winpty kubectl -n notes-app exec -it deploy/notes-api -- sh`.

**Крок 16. Виправлення.**

```bash
kubectl -n notes-app rollout undo deployment/notes-api
kubectl -n notes-app rollout status deployment/notes-api
kubectl -n notes-app get pods
```

Показати: усі поди знову `Running`, проблемного немає.

**Після ЛР3** (обов'язково перед ЛР4):

```bash
kubectl delete -f k8s/
```

## ЛР4. Helm-чарт

Мета показу: ті самі об'єкти, що й у ЛР3, тепер описано чартом `chart/notes-app`; один чарт дає dev і prod, а реліз проходить повний цикл: встановлення → оновлення → історія → відкат → видалення. Ім'я релізу в усіх командах — `notes`.

### Підготовка (пункт 1)

**Крок 1.**

```bash
helm version
minikube status
kubectl delete -f k8s/ --ignore-not-found
```

Показати: `v3.22.2`; кластер працює; об'єкти ЛР3 видалено, щоб не було конфлікту.

### Структура чарта (пункти 2–5)

**Крок 2.** Відкрийте в PyCharm `chart/notes-app/` і покажіть:

- `Chart.yaml` — `name`, `description`, `version: 0.1.0`, `appVersion: "1.0.0"`. Пояснення: **version** — версія самого чарта (шаблонів), **appVersion** — версія застосунку, тобто тег образів за замовчуванням;
- `values.yaml` — образ і тег, кількість реплік, тип і порт сервісу, ресурси, параметри конфігурації, `ingress.enabled`, `postgres.persistence.enabled`; значення за замовчуванням — для dev;
- `templates/_helpers.tpl` — іменовані шаблони `notes-app.fullname` (ім'я з релізу) і `notes-app.labels` / `componentLabels` (мітки);
- будь-який шаблон, напр. `templates/notes-api-deployment.yaml` — замість чисел і тегів `{{ .Values.notesApi.replicaCount }}`, `{{ include "notes-app.image" … }}`, мітки через `include`;
- `templates/secret.yaml` — пароль береться з `.Values.secret.dbPassword`, у шаблоні його немає;
- `templates/NOTES.txt` — підказка, як відкрити застосунок.

### Два середовища (пункт 6)

**Крок 3. Різниця без встановлення.**

```bash
helm template notes chart/notes-app -f chart/notes-app/values-dev.yaml > dev.yaml
helm template notes chart/notes-app -f chart/notes-app/values-prod.yaml --set secret.dbPassword=demo > prod.yaml
diff dev.yaml prod.yaml
```

Показати: відрізняються `replicas` (1 → 3), `resources`, `image` (`1.0.0` → `1.1.0`), у prod з'являється Ingress.

**Крок 4. Пріоритет значень.**

```bash
helm template notes chart/notes-app -f chart/notes-app/values-prod.yaml --set secret.dbPassword=demo --set notesApi.replicaCount=5 | grep replicas
```

Показати і пояснити: `values.yaml` < файли `-f` (кожен наступний сильніший) < `--set`. Тут `--set` перебив 3 з prod-файлу на 5.

Після цього кроку видаліть `dev.yaml` і `prod.yaml`, щоб не закомітити їх.

### Перевірка і встановлення (пункт 7)

**Крок 5. Лінт.**

```bash
helm lint chart/notes-app
```

Показати: `1 chart(s) linted, 0 chart(s) failed`.

**Крок 6. Порівняння з ЛР3.**

```bash
helm template notes chart/notes-app -f chart/notes-app/values-dev.yaml | grep -E "^kind:"
```

Показати: ті самі типи об'єктів — ConfigMap, Secret, PVC, 3 Service, 3 Deployment (Ingress вимкнено в dev, у prod він є). Namespace створює сам Helm прапорцем `--create-namespace`.

**Крок 7. Встановлення.**

```bash
helm install notes chart/notes-app -n notes-app --create-namespace -f chart/notes-app/values-dev.yaml
kubectl -n notes-app get pods -w
```

Показати: текст із `NOTES.txt` після встановлення; поди в `Running` (`Ctrl+C`, щоб вийти).

**Крок 8. Застосунок.**

```bash
minikube service notes-notes-app-gateway -n notes-app
```

Показати: сторінку з текстом «Привіт з Helm (dev)!».

**Крок 9. Інформація про реліз.**

```bash
helm list -n notes-app
helm status notes -n notes-app
helm get values notes -n notes-app
```

Показати: реліз `notes`, статус `deployed`, ревізія 1, значення з `values-dev.yaml`.

**Крок 10. Де Helm зберігає стан.**

```bash
kubectl -n notes-app get secrets -l owner=helm
```

Показати і пояснити: кожна ревізія релізу — це Secret типу `helm.sh/release.v1` з назвою `sh.helm.release.v1.notes.vN` у namespace релізу.

### Життєвий цикл (пункт 8)

**Крок 11. Оновлення через --set.**

```bash
helm upgrade notes chart/notes-app -n notes-app -f chart/notes-app/values-dev.yaml --set gateway.image.tag=1.1.0 --set notesApi.image.tag=1.1.0
kubectl -n notes-app get events --sort-by=.lastTimestamp | grep pre-upgrade
kubectl -n notes-app get pods
```

Показати: у подіях видно, що перед оновленням відпрацював хук — Job `notes-notes-app-pre-upgrade` (після успіху Helm його видаляє, тому в `get pods` його вже немає); поди замінилися; на сторінці версія `1.1.0`.

**Крок 12. Оновлення файлом prod.**

```bash
helm upgrade notes chart/notes-app -n notes-app -f chart/notes-app/values-prod.yaml --set secret.dbPassword=lab4-demo
kubectl -n notes-app get pods,ingress
```

Показати: по 3 поди gateway і notes-api, з'явився Ingress.

**Крок 13. Історія.**

```bash
helm history notes -n notes-app
helm get values notes -n notes-app --revision 2
helm get values notes -n notes-app --revision 3
```

Показати і пояснити: ревізія 1 — install (dev, 1.0.0), 2 — upgrade через `--set` (теги 1.1.0), 3 — upgrade на prod (3 репліки, Ingress).

**Крок 14. Відкат.**

```bash
helm rollback notes 1 -n notes-app
helm history notes -n notes-app
kubectl -n notes-app get pods
```

Показати: з'явилась ревізія 4 з описом `Rollback to 1`; знову по 1 поду, Ingress зник.

### Завдання на вибір (пункт 9, варіант b)

**Крок 15. Тест релізу.**

```bash
helm test notes -n notes-app --logs
```

Показати: `Phase: Succeeded` і лог з `all checks passed`. Пояснити: тест-под іде ланцюжком gateway → notes-api → PostgreSQL. Хук `pre-upgrade` (файл `templates/hook-pre-upgrade.yaml`) ви вже бачили в кроці 11.

### Видалення (пункт 8e)

**Крок 16.**

```bash
helm uninstall notes -n notes-app
kubectl -n notes-app get all,configmap,secret,pvc,ingress
```

Показати: лишається тільки системний `configmap/kube-root-ca.crt` — він є в кожному namespace; об'єктів застосунку немає.

## Типові питання викладача

| Питання | Коротка відповідь |
| --- | --- |
| Навіщо двостадійний Dockerfile? | У фінальний образ потрапляє лише потрібне для запуску — образ менший і безпечніший. |
| Чому контейнер не від root? | Якщо застосунок зламають, зловмисник не отримає прав root у контейнері. |
| Що робить `depends_on: condition: service_healthy`? | notes-api стартує лише після того, як PostgreSQL пройшов healthcheck. |
| Як працює кеш у CI? | `setup-python`/`setup-node` зберігають завантажені пакети за хешем файлів залежностей; шари Docker кешуються через `type=gha`. |
| Чому образ не публікується з PR? | Код у PR ще не схвалений; крок push має `if: github.event_name == 'push'`. |
| Де пароль до реєстру? | `GITHUB_TOKEN` — тимчасовий токен, який GitHub створює для кожного запуску; у репозиторії його немає. |
| Чим liveness відрізняється від readiness? | Liveness впала — контейнер перезапускається. Readiness впала — под працює, але Service не шле на нього трафік (у notes-api це стається, якщо немає з'єднання з БД). |
| Що таке requests і limits? | Requests — скільки ресурсів гарантовано (за ними планувальник обирає вузол). Limits — стеля: пам'ять понад ліміт → контейнер вбивається (OOMKilled). |
| Чому під час оновлення немає простою? | `maxUnavailable: 0` + `maxSurge: 1`: спершу стартує новий под, і лише після його readiness видаляється старий. |
| Навіщо PVC? | Дані бази переживають видалення або перезапуск пода PostgreSQL. |
| Секрети в Kubernetes зашифровані? | Ні, лише закодовані в base64. Тому в репозиторій кладуть лише навчальні паролі, а для prod пароль передається через `--set`. |
| `version` чи `appVersion`? | `version` — версія чарта (шаблонів), `appVersion` — версія застосунку (тег образів за замовчуванням). |
| Як встановити чарт двічі? | Імена об'єктів будуються з імені релізу, тому `helm install notes2 …` створить `notes2-notes-app-…` без конфліктів. |

## Якщо щось пішло не так

| Симптом | Що зробити |
| --- | --- |
| `docker: command not found` або «cannot connect to the Docker daemon» | Запустіть Docker Desktop і дочекайтесь *Engine running*. |
| Порт 8080 зайнятий | У `.env` замініть `GATEWAY_PORT=8081` і відкривайте http://localhost:8081. |
| У CI падає крок Push з `denied` | Settings → Actions → Workflow permissions → Read and write. |
| У CI падає Trivy | В базовому образі з'явилась нова вразливість: перезапустіть запуск (Re-run) або надішліть лог — оновимо версію пакета. |
| `docker pull ghcr.io/…` → `denied` або `not found` | Зробіть пакет Public і пишіть логін малими літерами. |
| Поди в `ImagePullBackOff` одразу після `apply` | Образи не в minikube: запустіть `./scripts/build-images.sh`, коли minikube вже працює. |
| notes-api `0/1 Running` довго | Postgres ще стартує — зачекайте 30 с; далі `kubectl -n notes-app logs deploy/notes-api`. |
| `minikube service` нічого не відкриває | Скопіюйте адресу з терміналу в браузер вручну; термінал не закривайте. |
| `kubectl exec -it` → «not a TTY» | Додайте `winpty` перед командою. |
| `helm install` → «cannot re-use a name» | Реліз уже є: `helm uninstall notes -n notes-app` і створіть знову. |
| `helm install`/`template` prod → «secret.dbPassword is required» | Так задумано: додайте `--set secret.dbPassword=...`. |
