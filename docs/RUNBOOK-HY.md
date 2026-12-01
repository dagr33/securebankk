# SecureBank — գործնական միջադեպեր

Աշխատիր միայն քո ուսումնական միջավայրում։ Kubernetes հրամանների namespace-ը
`securebank-lab-dev` է, profile-ը՝ `securebank`։

## Հավելվածը չի բացվում

```bash
docker compose ps
docker compose logs --tail=80 migrate api web
./scripts/smoke.sh
```

Եթե host port-ն զբաղված է, փոխիր `.env`-ի `WEB_PORT`-ը և նորից գործարկիր։
Եթե API-ն չի միանում DB-ին, համեմատի՛ր `.env`-ի գաղտնաբառը և volume-ի սկզբնական
կարգավորումը։ Գործող PostgreSQL volume-ի գաղտնաբառը միայն env փոփոխելով չի փոխվում։

## DB-ի ժամանակավոր անջատում

```bash
docker compose stop db
```

Դիտիր՝ API-ի `/healthz`-ը հասանելի է, իսկ `/readyz`-ը DB-ի բացակայության դեպքում
503 է տալիս։ Pool timeout-ի պատճառով պատասխանը կարող է մի քանի վայրկյան տևել։

```bash
docker compose start db
./scripts/smoke.sh
```

Գրանցված օգտատերերի տվյալները պետք է պահպանված լինեն։

## Pod-ը Pending կամ CrashLoopBackOff է

```bash
kubectl --context securebank -n securebank-lab-dev get pods
kubectl --context securebank -n securebank-lab-dev get events --sort-by=.lastTimestamp
kubectl --context securebank -n securebank-lab-dev describe pod POD_NAME
kubectl --context securebank -n securebank-lab-dev logs POD_NAME --previous
kubectl --context securebank -n securebank-lab-dev logs POD_NAME -c migrations
```

Փնտրիր՝ image-ը կա՞, Secret-ը գտնվո՞ւմ է, PVC-ն Bound է՞, resource request-երը
տեղավորվո՞ւմ են node-ի մեջ։ Init container-ի DB connection error-ը կարող է նշանակել,
որ PostgreSQL-ը դեռ պատրաստ չէ։ Մի փոփոխիր արդեն կիրառված migration-ի SQL-ը։

## Անվտանգ restart-ի վարժություն

```bash
kubectl --context securebank -n securebank-lab-dev rollout restart deployment/securebank-lab-api
kubectl --context securebank -n securebank-lab-dev rollout status deployment/securebank-lab-api
```

Հավելվածի sessions-ը DB-ում են։ API pod restart-ից հետո օգտատերը պետք է շարունակի
մուտք գործած մնալ։

## Backup-ը վերականգնել առանձին test DB-ում

Նախ ստեղծիր backup՝ `./scripts/backup.sh`։ Ընտրիր դրա իրական filename-ը։

```bash
docker compose exec -T db sh -c 'createdb -U "$POSTGRES_USER" securebank_restore_test'
cat backups/REPLACE_WITH_FILENAME.dump | docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d securebank_restore_test --no-owner'
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d securebank_restore_test -c "SELECT count(*) FROM customers; SELECT count(*) FROM transactions;"'
```

Եթե test DB-ն արդեն գոյություն ունի, ստեղծիր նոր անունով test DB։ Գործող հավելվածի
բազան այս վարժության համար մի վերագրիր։ Backup-ը պարունակում է account/session
տվյալներ․ պահիր այն քո վերահսկողության տակ և Git-ում մի ներառիր։

## API image-ի սխալ տարբերակ

Դիտիր `helm history`-ը և օգտագործիր նախորդ **անփոփոխ tag-ով** revision-ը։

```bash
helm --kube-context securebank -n securebank-lab-dev history securebank-lab
helm --kube-context securebank -n securebank-lab-dev rollback securebank-lab PREVIOUS_REVISION --wait
```

Application rollback-ը DB schema rollback չէ։ Նոր migrations-ը գրիր այնպես, որ
նախորդ application version-ը դեռ կարողանա աշխատել դրանց հետ։
