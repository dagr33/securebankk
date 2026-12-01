# SecureBank — DevOps ուսումնական նախագիծ

Առանձին, ինքնուրույն աշխատող բանկային web հավելված՝ **React + FastAPI + PostgreSQL**։
Այն աշխատում է քո Mac-ում Docker-ով կամ քո Kubernetes կլաստերում։
Բոլոր գումարները, քարտերն ու վճարումները փորձնական են։

## 1. Առաջին գործարկում՝ քո Mac-ում

Նախ բացիր **Docker Desktop**-ը։ ZIP-ը բացելուց հետո Terminal-ում մտիր նախագծի պանակը․

```bash
cd ~/Downloads/securebank-devops
chmod +x scripts/*.sh
./scripts/dev.sh
```

Սկրիպտը ստեղծում է `.env`՝ պատահական տեղային գաղտնաբառերով, հավաքում image-ները,
գործարկում PostgreSQL-ը, կատարում migrations-ը և միացնում backend/frontend-ը։

Բացիր **http://localhost:8088** և գրանցվիր քո էլ․ հասցեով ու գաղտնաբառով։
Գաղտնաբառը պետք է լինի առնվազն 10 նիշ։ Հաճախորդի ID-ն կստեղծվի ինքնաշխատ։

Առաջին build-ը պահանջում է ինտերնետ և կարող է մի քանի րոպե տևել։

```bash
docker compose ps
./scripts/smoke.sh
docker compose logs -f api
```

`Ctrl+C`-ն ավարտում է լոգերի դիտումը։ Կոնտեյներները շարունակում են աշխատել։

## 2. Ինչ կա հավելվածում

- Սովորական գրանցում և մուտք՝ էլ․ հասցեով/գաղտնաբառով։
- Հաճախորդի եզակի `SB-...` ID։
- AMD, USD, EUR հաշիվներ և նոր հաշվի ստեղծում։
- Փոխանցում հաճախորդի ID-ով, սեփական հաշիվների միջև կամ խնայողության նպատակին։
- Արժույթի փոխանակում՝ տեսանելի փորձնական փոխարժեքով։
- Գործարքների հաստատում, պատմություն, որոնում, ֆիլտրեր և CSV արտահանում։
- Փորձնական քարտի սառեցում և օրական սահմանաչափի պահպանում։
- Խնայողությունների նպատակներ, փորձնական համալրում և կոմունալ վճարումներ։
- Ծախսերի վերլուծություն, հայերեն/անգլերեն և բջջային միջերես։

Գրանցվելիս ստանում ես փորձնական սկզբնական գումարներ։ Փոխանցումը կատարում է
երկու հաշիվների փոփոխությունը մեկ PostgreSQL transaction-ի ներսում։ Գումարները
պահվում են ամբողջ թվով՝ նվազագույն դրամական միավորներով։ Կրկնակի request ID-ն
երկրորդ փոխանցում չի ստեղծում, իսկ մնացորդը չի կարող բացասական դառնալ։

### Փորձիր երկու իրական ուսումնական օգտատեր

1. Գրանցիր առաջին օգտատիրոջը սովորական դիտարկիչում։
2. Բացիր Incognito և գրանցիր երկրորդին՝ այլ էլ․ հասցեով։
3. Երկրորդի **Կարգավորումներ** էջից պատճենիր հաճախորդի ID-ն։
4. Առաջինի **Փոխանցումներ** էջից ուղարկիր, օրինակ, 1,000 AMD։
5. Երկրորդում թարմացրու էջը և ստուգիր մուտքն ու մնացորդը։

Կարող ես նաև օգտվել `SB-DEMO-0001`, `SB-DEMO-0002`, `SB-DEMO-0003` փորձնական ստացողներից։

## 3. Ծառայությունները

| Մաս | Տեխնոլոգիա | Դեր |
|---|---|---|
| `frontend/` | React, TypeScript, Vite, Nginx | Միջերես և `/api` reverse proxy |
| `backend/` | Python, FastAPI, psycopg | Մուտք, հաշիվներ, փոխանցումներ, API |
| PostgreSQL | PostgreSQL 16 | Հաճախորդներ, sessions, հաշվապահական գրառումներ |
| `charts/securebank/` | Helm | Deployments, StatefulSet, PVC, probes, RBAC |
| `monitoring/` | Prometheus, Grafana | Metrics, dashboard և alert կանոններ |
| GitHub Actions | CI | Թեստեր, build, Trivy, GHCR image-ներ |
| `gitops/` | Argo CD օրինակ | Git-ից staging տեղադրում |

Միայն frontend-ի պորտն է բացվում տեղային համակարգչի վրա։ Backend-ը և DB-ն
հասանելի են Compose-ի ներքին ցանցում։ Լռելյայն պորտը 8088 է՝ այլ ծրագրերի հետ
բախումները նվազեցնելու համար։ Փոխելու դեպքում խմբագրիր `.env`-ի `WEB_PORT`-ը։

## 4. Հիմնական հրամաններ

```bash
# Վերահավաքել և գործարկել
./scripts/dev.sh

# Ստուգել վիճակը
docker compose ps

# Դիտել լոգերը
docker compose logs -f api web

# Ստուգել health/readiness-ը
./scripts/smoke.sh

# Գործարկել backend-ի թեստերը առանձին securebank_test DB-ով
./scripts/test.sh

# Backup
./scripts/backup.sh

# Կանգնեցնել՝ պահպանելով DB volume-ը
docker compose down
```

Գաղտնաբառերը պահվում են `.env`-ում։ Այդ ֆայլը և backup-ները Git-ում չեն ներառվում։
API documentation-ը՝ **http://localhost:8088/api/docs**։

## 5. Քո Minikube-ում՝ քայլ առ քայլ

Սկրիպտը լռելյայն օգտագործում է քո **securebank** profile-ը և առանձին
**securebank-lab-dev** namespace-ը։ Հավելվածի Helm release-ը՝ **securebank-lab**։

```bash
./scripts/k8s-dev.sh
```

Սա հավաքում է image-ները Minikube-ի մեջ, ստեղծում namespace/Secret-ը և Helm-ով
տեղադրում հավելվածը։ DB-ն ունի PVC։ Migrations-ը կատարվում են API pod-ի init
container-ում․ PostgreSQL advisory lock-ը կանխում է միաժամանակյա migration-ները։

Առանձին Terminal-ում․

```bash
kubectl --context securebank -n securebank-lab-dev port-forward svc/securebank-lab-web 8088:80
```

Բացիր **http://localhost:8088**։ Եթե նույն պորտով Compose-ը դեռ աշխատում է,
նախ այդ պանակում կատարիր `docker compose down`։

```bash
kubectl --context securebank -n securebank-lab-dev get pods,svc,pvc
kubectl --context securebank -n securebank-lab-dev logs deployment/securebank-lab-api
kubectl --context securebank -n securebank-lab-dev get events --sort-by=.lastTimestamp
helm --kube-context securebank -n securebank-lab-dev history securebank-lab
```

Այլ profile/namespace ընտրելու համար․

```bash
SB_PROFILE=securebank SB_NAMESPACE=my-bank-dev ./scripts/k8s-dev.sh
```

Compose-ի և Kubernetes-ի բազաներն առանձին են․ օգտատերերը ստեղծվում են տվյալ
միջավայրի մեջ։

## 6. Ինչ հերթականությամբ սովորել DevOps

Բացիր **[docs/LEARNING-HY.md](docs/LEARNING-HY.md)**․ այնտեղ կան գործնական
առաջադրանքներ՝ Git, Docker, Compose, CI, GHCR, Kubernetes, Helm, RBAC,
NetworkPolicy, monitoring, HPA, Argo CD, backup և rollback թեմաներով։

Միջադեպերի վարժությունները՝ **[docs/RUNBOOK-HY.md](docs/RUNBOOK-HY.md)**։
CI/CD կարգավորումը՝ **[docs/CI-CD.md](docs/CI-CD.md)**։
Տեղային development-ը առանց containers-ի՝ **[docs/DEVELOPMENT.md](docs/DEVELOPMENT.md)**։

## 7. Կարևոր տարբերակումներ

- `/healthz`-ը ստուգում է API գործընթացը, `/readyz`-ը՝ DB-ի պատրաստ լինելը։
- Տեղային HTTP-ի համար `COOKIE_SECURE=false` է։ TLS ունեցող միջավայրում այն
  պետք է լինի `true`, իսկ `ALLOWED_ORIGINS`-ում՝ քո իրական HTTPS հասցեն։
- Քարտի freeze/limit կարգավորումները փորձնական են և պահվում են DB-ում։
  Կոմունալ վճարումները կատարվում են հաշվի փորձնական մնացորդից։
- GitHub Actions-ը կաշխատի նախագիծը քո repository-ում push անելուց հետո։
  Argo CD-ի repo/registry/domain տվյալները լրացվում են քո միջավայրի համար։
- Սա սովորելու համար նախատեսված հավելված է, իրական բանկի կամ վճարային ցանցի հետ
  կապ չունի։
# securebankk
