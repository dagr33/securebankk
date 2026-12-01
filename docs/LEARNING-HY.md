# DevOps ուսուցման ուղի՝ SecureBank-ի վրա

Ամեն փուլից հետո պահիր կատարածդ քայլերն ու արդյունքը `docs/lab-notes.md`-ում։
Այս ուղին սկսիր աշխատող Compose տարբերակից։ Միանգամից բոլոր գործիքները միացրու
միայն այն ժամանակ, երբ հասկանում ես նախորդ փուլի աշխատանքի ձևը։

## Փուլ 1 — Git և նախագծի կառուցվածք

```bash
git init -b main
git add .
git commit -m "Initial SecureBank learning project"
git switch -c feature/bank-title
```

Փոխիր frontend-ի որևէ վերնագիր, վերակառուցիր և commit արա։ Ստուգիր `git diff`-ը։
Ստեղծիր քո `securebank-devops` GitHub repository-ն և կապիր այն `git remote add origin`-ով։
`.env`-ը չպետք է երևա `git status`-ում։

Արդյունք՝ հասկանում ես working tree, branch, commit, diff, pull request հասկացությունները։

## Փուլ 2 — Dockerfile և image

Կարդա երկու Dockerfile-ները։ Գտիր build և runtime stage-երը, `USER`-ը և healthcheck-ը։

```bash
docker compose build api web
docker image ls securebank-api
docker compose up -d --wait
docker compose exec api id
```

Արդյունք՝ backend-ը աշխատում է UID 10001-ով։ Frontend-ի runtime-ում Node.js
պետք չէ․ այն ծառայում է նախապես հավաքված ֆայլերը Nginx-ով։

## Փուլ 3 — Compose, DNS, environment և volumes

```bash
docker compose ps
docker compose logs migrate
docker compose exec api python -c "import socket; print(socket.gethostbyname('db'))"
docker compose restart api
```

Գրանցվիր, կատարիր փոխանցում, restart արա API-ն և ստուգիր պահպանված տվյալները։
Հետո կատարիր `docker compose down`, նորից գործարկիր և համոզվիր, որ տվյալները կան։

Արդյունք՝ տարբերում ես container, image, network և volume։ Գիտես՝ ինչու է API-ի
DB host-ը `db`, ոչ թե `localhost`։

## Փուլ 4 — API և ավտոմատ թեստեր

```bash
./scripts/smoke.sh
./scripts/test.sh
```

Բացիր `/api/docs`-ը։ Թեստերի մեջ գտիր միաժամանակյա փոխանցումների և կրկնակի
request ID-ի ստուգումները։ Փոխիր validation-ի մի կանոն և ստուգիր՝ որ թեստը կբռնի սխալը։

Արդյունք՝ տարբերում ես unit, integration և smoke ստուգումները։

## Փուլ 5 — CI և Container Registry

Կարդա `docs/CI-CD.md`-ը։ Push արա GitHub և դիտիր Actions-ի backend/frontend/Helm job-երը։
`main`-ի հաջող build-ը image-ները scan անելուց հետո հրապարակում է GHCR-ում՝ commit SHA tag-ով։

Արդյունք՝ հասկանում ես՝ ինչու deploy-ի համար օգտագործել նույն ստուգված SHA image-ը։

## Փուլ 6 — Kubernetes և Helm

```bash
./scripts/k8s-dev.sh
kubectl --context securebank -n securebank-lab-dev get deploy,sts,pod,svc,pvc
kubectl --context securebank -n securebank-lab-dev describe deployment securebank-lab-api
kubectl --context securebank -n securebank-lab-dev logs deployment/securebank-lab-api -c migrations
```

Գտիր chart-ի readiness, liveness և startup probes-ը։ Համեմատի՛ր Compose-ի volume-ը
Kubernetes PVC-ի հետ։ Դիտիր Service-ի selectors-ը և pod labels-ը։

Արդյունք՝ կարողանում ես բացատրել Pod, Deployment, Service, StatefulSet, Secret և PVC։

## Փուլ 7 — Rolling update և rollback

Փոխիր frontend-ի վերնագիրը, նորից գործարկիր `./scripts/k8s-dev.sh`։ Այն rebuild է
անում տեղային image-ները և փոխում rollout annotation-ը, որպեսզի նոր pod-երը վերցնեն դրանք։

```bash
kubectl --context securebank -n securebank-lab-dev rollout status deployment/securebank-lab-api
helm --kube-context securebank -n securebank-lab-dev history securebank-lab
```

Իսկական image rollback փորձարկելու համար օգտագործիր **տարբեր, անփոփոխ tag-եր**։
Տեղային `:dev` tag-ի բովանդակությունը փոխվում է, և հին Helm revision-ը հին image-ը
վերականգնելու երաշխիք չունի։ SHA tag-երով deployment-ը լուծում է այս խնդիրը։

```bash
helm --kube-context securebank -n securebank-lab-dev rollback securebank-lab 1 --wait
```

Rollback-ի revision-ը ընտրիր `helm history`-ից։ DB migrations-ը ինքնաշխատ հետ չի
շրջվում․ օգտագործիր հետադարձ համատեղելի migrations և պահիր backup։

## Փուլ 8 — RBAC և NetworkPolicy

Chart-ը ստեղծում է `securebank-lab-observer` Role, որը կարող է կարդալ pods/logs,
services/events և deployments։ Հավելվածի ServiceAccount-ը API իրավունքներ չի ստանում։

```bash
kubectl --context securebank -n securebank-lab-dev create rolebinding lab-observer --role=securebank-lab-observer --user=developer1
kubectl --context securebank -n securebank-lab-dev auth can-i list pods --as=developer1
kubectl --context securebank -n securebank-lab-dev auth can-i get secrets --as=developer1
kubectl --context securebank -n securebank-lab-dev auth can-i delete deployments --as=developer1
```

Սպասվող արդյունք՝ yes, no, no։

NetworkPolicy-ն միացրու այն կլաստերում, որի CNI-ն իրականում կատարում է այդ կանոնները
(օրինակ՝ Calico)։ Այն հետո թույլ է տալիս web→api և api→db կապերը ու DNS-ը։

```bash
helm --kube-context securebank -n securebank-lab-dev upgrade securebank-lab ./charts/securebank --reuse-values --set networkPolicy.enabled=true
```

Միայն NetworkPolicy օբյեկտի առկայությունը չի ապացուցում, որ այն կիրառվում է․ փորձիր
առանձին test pod-ից արգելված կապը և ստուգիր արդյունքը։

## Փուլ 9 — Prometheus, Grafana և alert-եր

Compose-ում․

```bash
docker compose --profile observability up -d
```

- Prometheus՝ http://localhost:9091
- Grafana՝ http://localhost:3001
- Grafana user՝ `admin`, գաղտնաբառը՝ `.env`-ի `GRAFANA_ADMIN_PASSWORD`։
- Պատրաստ dashboard՝ **SecureBank / SecureBank Operations**։

Kubernetes-ում, եթե արդեն ունես `monitoring` Helm release-ը և ServiceMonitor CRD-ները․

```bash
helm --kube-context securebank -n securebank-lab-dev upgrade securebank-lab ./charts/securebank --reuse-values --set monitoring.enabled=true --set monitoring.releaseLabel=monitoring
```

Կանոնները ներառում են API down և HTTP 5xx բարձր տոկոս։ Telegram ուղարկումը կատարվում
է քո Alertmanager receiver-ի միջոցով․ հավելվածը bot token չի պահում։ Compose-ի
Prometheus-ը ցույց է տալիս alert-երը, բայց առանձին Alertmanager այս փաթեթում չկա։

## Փուլ 10 — HPA և resource limits

```bash
minikube -p securebank addons enable metrics-server
helm --kube-context securebank -n securebank-lab-dev upgrade securebank-lab ./charts/securebank --reuse-values --set autoscaling.enabled=true
kubectl --context securebank -n securebank-lab-dev get hpa
kubectl --context securebank -n securebank-lab-dev top pods
```

Փորձարկիր ծանրաբեռնվածություն և դիտիր CPU utilization-ը ու replicas-ը։
Վերլուծիր՝ ինչ կլինի, եթե memory limit-ը չափազանց փոքր դնես։

## Փուլ 11 — Argo CD և staging

1. Ստեղծիր registry image-ները CI-ով։
2. Պատճենիր `values-staging.example.yaml`-ը `values-staging.yaml`։
3. Լրացրու քո registry-ն, SHA tag-երը, domain/TLS տվյալները։
4. Staging namespace-ում ստեղծիր DB և, եթե պետք է, image pull Secret-ները։
5. Լրացրու `gitops/application.example.yaml`-ի repoURL-ը և apply արա այն քո Argo CD-ում։
6. Առաջին manual sync-ից հետո փորձարկիր drift և automated sync։

Արդյունք՝ image build-ը և deployment desired state-ը տարբեր, ստուգելի փուլեր են։

## Փուլ 12 — Backup և միջադեպի վերականգնում

```bash
./scripts/backup.sh
```

Վերականգնիր backup-ը առանձին test DB-ում՝ ըստ `RUNBOOK-HY.md`-ի։ Ստուգիր տվյալները,
հետո գրիր՝ ինչքան ժամանակ տևեց backup-ը և restore-ը։

Վերջնական արդյունք՝ կարողանում ես ինքնուրույն build, test, deploy, monitor և
վերականգնել այս հավելվածը։
