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

Administratzailea sortzeko:

```bash
docker compose exec app1 python manage.py createsuperuser
```

Gelditzeko: `docker compose down` (datuak `db_datuak` bolumenean gordetzen dira).

## Datu-iturriak

- [Eurostat](https://ec.europa.eu/eurostat)
- [INE — Instituto Nacional de Estadística](https://www.ine.es)

Iturri bakoitzaren lizentzia eta aipamena aplikazioaren adierazleen katalogoan eta dokumentazioan zehazten dira.

## Egilea

[lopezibon-dev](https://github.com/lopezibon-dev) — Web Aplikazioen Garapena goi-mailako zikloko proiektua.
