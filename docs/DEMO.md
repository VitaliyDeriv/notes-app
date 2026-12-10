# Сценарії демонстрацій для звітів

Команди для кожного пункту, який треба показати у звіті. Знімайте скриншоти або
зберігайте вивід (`команда | tee docs/out/<пункт>.txt`).

---

## ЛР2. CI

### Перший запуск і PR
```bash
git checkout -b feature/ci
git add . && git commit -m "Add CI pipeline"
git push -u origin feature/ci
# на GitHub створіть PR feature/ci → main і дочекайтесь чотирьох зелених перевірок
```

### Публікація образів і версії
```bash
# після злиття PR у main: образи з тегами sha-…, build-N, latest
git checkout main && git pull
git tag v1.0.0 && git push origin v1.0.0          # → образ із тегом 1.0.0
# змініть щось (наприклад, GREETING за замовчуванням), закомітьте через PR, потім:
git tag v1.1.0 && git push origin v1.1.0          # → образ із тегом 1.1.0

docker pull ghcr.io/<owner>/notes-api:1.0.0
docker run --rm -e STORAGE=memory -p 8000:8000 ghcr.io/<owner>/notes-api:1.0.0
curl localhost:8000/info
```

### Заблокований PR
```bash
git checkout -b demo/broken
# зламати тест:
sed -i 's/"status": "ok"/"status": "broken"/' services/notes-api/app/main.py
# або зламати лінт:
echo "var unused = 1;" >> services/gateway/src/app.js
git commit -am "Break build on purpose" && git push -u origin demo/broken
# створіть PR → перевірка червона, кнопка Merge заблокована (скриншот)
```

---

## ЛР3. Kubernetes

### 2. Кластер
```bash
minikube start --driver=docker
kubectl get nodes -o wide
kubectl get pods -n kube-system
minikube addons enable metrics-server
minikube addons enable ingress
```

### 5. Розгортання
```bash
./scripts/build-images.sh
kubectl apply -f k8s/
kubectl -n notes-app get pods,deployments,replicasets,services,ingress,pvc -o wide
minikube service gateway -n notes-app        # відкриває браузер

# ConfigMap і Secret справді потрапили в контейнер:
kubectl -n notes-app exec deploy/notes-api -- env | grep -E 'APP_ENV|LOG_LEVEL|DB_'
kubectl -n notes-app exec deploy/gateway -- printenv GREETING NOTES_API_URL
kubectl -n notes-app exec deploy/notes-api -- python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8000/info').read().decode())"
```

### 6. Життєвий цикл
```bash
# a) самовідновлення
kubectl -n notes-app get pods -l app.kubernetes.io/name=gateway
kubectl -n notes-app delete pod <ім'я-пода>
kubectl -n notes-app get pods -l app.kubernetes.io/name=gateway -w

# b) масштабування і розподіл трафіку (hostname у відповіді змінюється)
kubectl -n notes-app scale deployment gateway --replicas=4
kubectl -n notes-app get pods -o wide
URL=$(minikube service gateway -n notes-app --url)
for i in $(seq 1 10); do curl -s $URL/info | grep -o '"hostname":"[^"]*"'; done
kubectl top pods -n notes-app

# c) rolling update + e) доступність під час оновлення
# у другому терміналі:
while true; do curl -s -o /dev/null -w "%{http_code} " $URL/health; sleep 0.2; done
# у першому:
kubectl -n notes-app set image deployment/gateway gateway=gateway:1.1.0
kubectl -n notes-app annotate deployment/gateway kubernetes.io/change-cause="gateway 1.1.0" --overwrite
kubectl -n notes-app rollout status deployment/gateway
# у другому терміналі мають бути лише коди 200 (maxUnavailable: 0 + readinessProbe)

# d) історія і відкат
kubectl -n notes-app rollout history deployment/gateway
kubectl -n notes-app rollout undo deployment/gateway
kubectl -n notes-app rollout history deployment/gateway
kubectl -n notes-app get deploy gateway -o jsonpath='{.spec.template.spec.containers[0].image}'; echo
```

### 7. Діагностика
```bash
kubectl -n notes-app set image deployment/notes-api notes-api=notes-api:9.9.9
kubectl -n notes-app get pods -l app.kubernetes.io/name=notes-api      # ErrImagePull / ImagePullBackOff
kubectl -n notes-app describe pod <проблемний-под>                     # розділ Events
kubectl -n notes-app get events --sort-by=.lastTimestamp | tail -20
# старі поди продовжують працювати завдяки maxUnavailable: 0

kubectl -n notes-app logs deploy/notes-api
kubectl -n notes-app exec -it deploy/notes-api -- sh
#   $ env | grep DB_ ; ls /app ; exit

kubectl -n notes-app rollout undo deployment/notes-api      # або: set image ... notes-api:1.0.0
kubectl -n notes-app rollout status deployment/notes-api
```

### Видалення
```bash
kubectl delete -f k8s/
```

---

## ЛР4. Helm

### 1, 7. Підготовка, перевірка, встановлення
```bash
helm version
kubectl delete -f k8s/ --ignore-not-found
helm lint chart/notes-app
helm template notes chart/notes-app -f chart/notes-app/values-dev.yaml > /tmp/helm-dev.yaml
diff <(cat k8s/*.yaml) /tmp/helm-dev.yaml | less       # порівняння з ЛР3

helm install notes chart/notes-app -n notes-app --create-namespace -f chart/notes-app/values-dev.yaml
helm list -n notes-app
helm status notes -n notes-app
helm get values notes -n notes-app            # значення, задані користувачем
helm get values notes -n notes-app --all      # усі обчислені значення
# де Helm зберігає стан: Secret типу helm.sh/release.v1 для кожної ревізії
kubectl -n notes-app get secrets -l owner=helm
kubectl -n notes-app get secret sh.helm.release.v1.notes.v1 -o jsonpath='{.data.release}' \
  | base64 -d | base64 -d | gunzip | head -c 400; echo
```

### 6. Різниця середовищ без встановлення
```bash
helm template notes chart/notes-app -f chart/notes-app/values-dev.yaml  > /tmp/dev.yaml
helm template notes chart/notes-app -f chart/notes-app/values-prod.yaml --set secret.dbPassword=x > /tmp/prod.yaml
diff /tmp/dev.yaml /tmp/prod.yaml
# пріоритет: --set перекриває -f, а -f перекриває values.yaml
helm template notes chart/notes-app -f chart/notes-app/values-prod.yaml \
  --set secret.dbPassword=x --set notesApi.replicaCount=5 | grep replicas
```

### 8. Життєвий цикл релізу
```bash
# a) оновлення через --set (спрацює хук pre-upgrade)
helm upgrade notes chart/notes-app -n notes-app -f chart/notes-app/values-dev.yaml \
  --set gateway.image.tag=1.1.0 --set notesApi.image.tag=1.1.0
kubectl -n notes-app get jobs,pods

# b) оновлення з файлом іншого середовища (--reuse-values не потрібен)
helm upgrade notes chart/notes-app -n notes-app -f chart/notes-app/values-prod.yaml \
  --set secret.dbPassword=lab4-demo-password
kubectl -n notes-app get pods,ingress

# c) історія
helm history notes -n notes-app
helm get values notes -n notes-app --revision 2
helm get values notes -n notes-app --revision 3

# d) відкат
helm rollback notes 1 -n notes-app
helm history notes -n notes-app        # з'явиться нова ревізія "Rollback to 1"

# 9b) тест релізу
helm test notes -n notes-app --logs

# e) видалення
helm uninstall notes -n notes-app
kubectl -n notes-app get all,cm,secret,pvc,ingress
```
