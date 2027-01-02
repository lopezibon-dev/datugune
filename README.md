# DatuGune

*Datu sozioekonomikoak, toki bakarrean.*

DatuGune Eurostat eta INEren datu sozioekonomiko ofizialak leku bakarrean biltzen dituen web aplikazioa da. Ekonomia eta Enpresa Zientzietako ikasleentzat pentsatuta dago: ohiko kontsultetarako grafikoak eta taulak eskaintzen ditu, eta hizkuntza naturalean egindako galderei erantzuten dien txatbot bat (RAG Text-to-SQL).

## Egoera

Proiektua **garapen fasean** dago. Garapen-ingurunea prest dago: Docker Compose-rekin app1 (Django), app2 (React) eta MySQL abiarazten dira.

## Ezaugarri nagusiak (MVP)

- Adierazle nagusien panela: Euskadi, Espainia eta Europar Batasuna.
- Esploratzailea: adierazlea, lurraldeak eta aldia aukeratu, eta grafikoa eta taula ikusi (taula CSVn deskargatu daiteke).
- Lurraldeak alderatzea, eta bi adierazle grafiko berean, bi ardatz bertikalekin.
- Txatbota: datuei buruzko galderak hizkuntza naturalean.
- Aplikazio mugikorra (Android), web aplikazioaren funtzio berberekin.
- Administrazioa: ikasleak, adierazleen katalogoa eta datuen inportazioa.

## Arkitektura

- **app1 — Django:** REST APIa, administrazioa, datuen inportazioa eta txatbota.
- **app2 — React:** ikasleen web aplikazioa. REST APIaren bidez bakarrik jasotzen ditu datuak.
- **Aplikazio mugikorra — React Native + Expo:** REST API bera erabiltzen duen beste bezero bat.
- **MySQL** datu-basea, eta dena **Docker Compose**-rekin.

## Teknologiak

Python · Django · Django REST Framework · LlamaIndex · React · React-Bootstrap · Chart.js · React Native · Expo · MySQL · Docker · Apache · GitHub Actions · SonarCloud

## Instalazioa

Behar da: [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Docker Compose barne).

1. Klonatu biltegia eta sartu karpetan.
2. Kopiatu `.env.example` fitxategia `.env` izenarekin eta aldatu balioak (pasahitzak eta `DJANGO_SECRET_KEY`).
3. Abiarazi zerbitzuak:

   ```bash
   docker compose up --build
   ```

4. Ireki:
   - **app2** (ikasleen web aplikazioa): <http://localhost:8080>
   - **APIaren egoera**: <http://localhost:8080/api/osasuna/>
   - **app1 administrazio-panela** (ekipotik bakarrik): <http://127.0.0.1:8000/admin/>
   - **app1 Kontrol-panela** (ekipotik bakarrik): <http://127.0.0.1:8000/kontrol-panela/>

Administratzailea sortzeko:

```bash
docker compose exec app1 python manage.py createsuperuser
```

Hasierako katalogoa kargatzeko (iturriak, kontzeptuak, lurraldeak eta adierazleak; baliorik gabe):

```bash
docker compose exec app1 python manage.py loaddata hasierako_katalogoa
```

Berriro kargatzen bada, administrazio-panelean errenkada horietan egindako aldaketak gainidazten dira.

Katalogoa kargatu ondoren, lehen karga osoa egin behar da (20 urte), balioak izateko:

```bash
docker compose exec app1 python manage.py eguneratu_datuak --osoa
```

Kontrol-paneletik ere egin daiteke, «Kargatu datu guztiak» botoiarekin.

Txatbotak datu-baseko erabiltzaile berezi bat behar du: ikus [Txatbota](#txatbota).

Gelditzeko: `docker compose down` (datuak `db_datuak` bolumenean gordetzen dira).

## Datuak eguneratu

| Komandoa | Zer egiten du | Noiz |
| --- | --- | --- |
| `eguneratu_datuak` | Inkrementala: uneko urtea eta aurreko hirurak, baliorik baduten adierazleentzat bakarrik | Hilero |
| `eguneratu_datuak --osoa` | Karga osoa: 20 urte, adierazle guztiak | Instalazioaren ondoren, adierazle edo lurralde bat gehitzean, edo adierazle baten dataseta edo iragazkiak aldatzean |

Biek falta diren balioak gehitzen dituzte eta daudenak eguneratzen dituzte; ez dute ezer ezabatzen. Eskuz exekutatzeko:

```bash
docker compose exec app1 python manage.py eguneratu_datuak
```

Zerbitzarian, eguneratze inkrementala hilero programatzen da cron-ekin (`crontab -e`). Adibidez, hilaren 20an, 06:00etan (aldatu biltegiaren bidea):

```cron
0 6 20 * * cd /bidea/datugune && docker compose exec -T app1 python manage.py eguneratu_datuak >> "$HOME/datugune-inportazioa.log" 2>&1
```

Garapenean ez da programatu behar: nahikoa da komandoa eskuz exekutatzea. Iturri batek huts egiten badu, komandoa errore-kodearekin amaitzen da eta lehengo datuak mantentzen dira.

## Txatbota

Txatbotak MySQLko erabiltzaile propio bat erabiltzen du, `rag_datuak` bista bakarrik irakur dezakeena. **Behin bakarrik** sortu behar da ekipo bakoitzean, app1 lehen aldiz abiarazi ondoren (bista migrazioek sortzen dute):

1. Sartu MySQLn root gisa (pasahitza: `.env` fitxategiko `MYSQL_ROOT_PASSWORD`):

   ```bash
   docker compose exec db mysql -u root -p
   ```

2. Sortu erabiltzailea (aldatu pasahitza; letrak eta zenbakiak bakarrik, URL batean doa eta):

   ```sql
   CREATE USER 'datugune_rag'@'%' IDENTIFIED BY 'aldatu_hau';
   GRANT SELECT, SHOW VIEW ON datugune.rag_datuak TO 'datugune_rag'@'%';
   ```

3. Bete `.env` fitxategiko `RAG_DB_URL`, pasahitz horrekin, eta berrabiarazi: `docker compose up -d app1`.

`RAG_MODO=mock` moduan (lehenetsia) LLMa simulatua da: beti kontsulta bera egiten du, Groq-eko kuotarik gastatu gabe. Benetako erantzunetarako, jarri `RAG_MODO=groq` eta `GROQ_API_KEY`.

## Testak

Djangok datu-base huts bat sortzen du testetarako (`test_datugune`) eta amaitzean ezabatzen du. Horretarako, MySQLko erabiltzaileak baimen bat behar du. **Behin bakarrik** eman behar da ekipo bakoitzean:

1. Abiarazi MySQL eta sartu root gisa (pasahitza: `.env` fitxategiko `MYSQL_ROOT_PASSWORD`):

   ```bash
   docker compose up -d --wait db
   docker compose exec db mysql -u root -p
   ```

2. Eman baimena (`.env` fitxategian beste izen batzuk badaude, aldatu hemen ere):

   ```sql
   GRANT ALL PRIVILEGES ON `test\_datugune`.* TO 'datugune'@'%';
   ```

Testak exekutatzeko (PowerShell edo bash; `cmd` erabiliz gero, `%cd%` jarri `${PWD}`-ren ordez):

```bash
docker compose run --rm -u root -v "${PWD}/app1:/app" app1 sh -c "pip install -q -r requirements-dev.txt && python manage.py test"
```

app2-ren testak (Node 22 edo berriagoa), sarerik eta Dockerrik gabe:

```bash
cd app2
npm install
npm test
```

app2 garatzeko, `npm run dev` komandoak <http://localhost:5173> irekitzen du, eta `/api/` martxan dagoen app1era bideratzen du (`127.0.0.1:8000`).

GitHub-en, app1-en testak automatikoki exekutatzen dira `develop` eta `main` adarretara egindako push bakoitzean eta PR bakoitzean (`tests.yml`). SonarCloud-en analisia `main` adarrean eta `main`-erako PRetan egiten da (`sonar.yml`).

## Datu-iturriak

- [Eurostat](https://ec.europa.eu/eurostat)
- [INE — Instituto Nacional de Estadística](https://www.ine.es)

Iturri bakoitzaren lizentzia eta aipamena aplikazioaren adierazleen katalogoan eta dokumentazioan zehazten dira.

## Egilea

[lopezibon-dev](https://github.com/lopezibon-dev) — Web Aplikazioen Garapena goi-mailako zikloko proiektua.
