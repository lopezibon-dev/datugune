# DatuGune

*Datu sozioekonomikoak, toki bakarrean.*

DatuGune Eurostat eta INEren datu sozioekonomiko ofizialak leku bakarrean biltzen dituen web aplikazioa da. Ekonomia eta Enpresa Zientzietako ikasleentzat pentsatuta dago: ohiko kontsultetarako grafikoak eta taulak eskaintzen ditu, eta hizkuntza naturalean egindako galderei erantzuten dien txatbot bat (RAG Text-to-SQL).

## Egoera

Proiektua **analisi eta diseinu fasean** dago. Oraindik ez dago koderik.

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

## Datu-iturriak

- [Eurostat](https://ec.europa.eu/eurostat)
- [INE — Instituto Nacional de Estadística](https://www.ine.es)

Iturri bakoitzaren lizentzia eta aipamena aplikazioaren adierazleen katalogoan eta dokumentazioan zehazten dira.

## Egilea

[lopezibon-dev](https://github.com/lopezibon-dev) — Web Aplikazioen Garapena goi-mailako zikloko proiektua.
