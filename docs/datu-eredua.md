# Datu-eredua

Ereduaren erdigunea `Balioa` da: adierazle, lurralde eta aldi bakoitzeko balio bat. Adierazleak kontzeptuka taldekatzen dira, eta adierazle kalkulatuek beren jatorriak `AdierazleJatorria` taulan dituzte. Arau zehatzak: [negozio-arauak.md](negozio-arauak.md).

## Entitate-erlazio diagrama

![Entitate-erlazio eredua](irudiak/datu-eredua-ER.png)

Oharrak:

- `kodea`: barneko identifikatzaile egonkor eta irakurgarria, kodeak eta hasierako datuek erabiltzen dutena (adib. `ES21` lurraldea, `eurostat` iturria, `bpg` adierazlea); `izena` pertsonentzat da. Bakarra da (UQ) `Kontzeptua`, `Adierazlea`, `Iturria` eta `Lurraldea` entitateetan. Lurraldeen kodeak NUTS kodeak dira, eta iturri bakoitzaren egokitzaileak bere formatura itzultzen ditu.
- `Adierazlea.dataset_kodea`: datu-multzoaren kodea iturrian (adib. Eurostaten `prc_hicp_minr`).
- `Adierazlea.iragazkiak` (JSON): datu-multzoa serie bakar batera mugatzen duten dimentsioak (adina, sexua, unitatea…), iturriaren kodeekin. Egokitzaileak bakarrik irakurtzen ditu.
- `Adierazlea.mota`: adierazle-mota (`maila`, `indizea` edo `tasa`); zein eraldaketa onartzen dituen erabakitzen du (ikus [Arauak](#arauak)).
- `Adierazlea.kalkulua`: nulua, adierazlea iturritik deskargatzen bada; bestela, kalkulatzen duen kode-funtzioaren izena (adib. `bpg_biztanleko`, `urteko_batez_bestekoa`). Kalkulatu bat deskargatutako adierazleetatik bakarrik ateratzen da, inoiz ez beste kalkulatu batetik.
- `Balioa`: (`adierazlea_id`, `lurraldea_id`, `aldia`) bakarra (UQ).
- `AdierazleJatorria`: (`kalkulatua_id`, `jatorria_id`) bakarra (UQ).
- `Inportazioa.modua`: inkrementala / osoa.
- `Erabiltzailea` eta `Token`: Django-ren erabiltzaileak (`auth_user`) eta DRF-ren tokenak dira, ez guk sortutako taulak. `username` ikaslearen emaila da; `password` hash gisa gordetzen da; `is_staff` = administratzailea (app1), gainerakoak ikasleak; `is_active = false` duen erabiltzaileak ezin du saioa hasi ezta APIa erabili ere. Administratzailea superuser kontua da. Inplementazioan, tokenaren FKa `user_id` da (DRF-k ezartzen du).
- `Token`: lehen saio-hasieran sortzen da eta hurrengoetan berrerabiltzen da; ez da iraungitzen. Saioa amaitzean bezeroak bakarrik ezabatzen du. Administratzaileak pasahitza aldatzean, zerbitzarian ere baliogabetzen da.

<details>
<summary>Mermaid iturria</summary>

```mermaid
erDiagram
    Kontzeptua ||--o{ Adierazlea : taldekatzen
    Iturria ||--o{ Adierazlea : ematen
    Iturria ||--o{ Inportazioa : erregistratzen
    Adierazlea ||--o{ Balioa : dauka
    Lurraldea ||--o{ Balioa : dauka
    Adierazlea ||--o{ AdierazleJatorria : "kalkulatua"
    Adierazlea ||--o{ AdierazleJatorria : "jatorria"
    Erabiltzailea ||--o{ TxatKontsulta : egiten
    Erabiltzailea ||--|| Token : du

    Kontzeptua {
        int id PK
        string kodea
        string izena
        string deskribapena
    }
    Adierazlea {
        int id PK
        int kontzeptua_id FK
        string kodea
        string izena
        int iturria_id FK
        string dataset_kodea
        string unitatea
        string maiztasuna
        string mota
        string adina
        string sexua
        string kalkulua
        json iragazkiak
    }
    Iturria {
        int id PK
        string kodea
        string izena
        string url
        string lizentzia
        string aipamena
    }
    Lurraldea {
        int id PK
        string kodea
        string izena
        string maila
    }
    Balioa {
        int id PK
        int adierazlea_id FK
        int lurraldea_id FK
        string aldia
        decimal balioa
    }
    AdierazleJatorria {
        int id PK
        int kalkulatua_id FK
        int jatorria_id FK
    }
    Inportazioa {
        int id PK
        datetime data
        int iturria_id FK
        string modua
        string egoera
        int errenkada_kopurua
    }
    TxatKontsulta {
        int id PK
        int erabiltzailea_id FK
        text galdera
        text sql_kodea
        text emaitza
        float erantzun_denbora
        datetime data
    }
    Ezarpenak {
        int id PK
        int txat_eguneko_muga
    }
    Erabiltzailea {
        int id PK
        string username
        string password
        bool is_staff
        bool is_active
    }
    Token {
        string key PK
        int erabiltzailea_id FK
        datetime created
    }
```

</details>

## Entitateak

Hamaika entitate daude: lau datuetarako, bat kalkulatuen jatorrietarako, bat iturrietarako, bi erregistroetarako, bat ezarpenetarako, eta Django-ren erabiltzailea bere tokenarekin.

| Entitatea | Zertarako | Eremu nagusiak |
| --- | --- | --- |
| `Kontzeptua` | Gauza bera neurtzen duten adierazleak taldekatzen ditu (adib. langabezia-tasa). Taldekatu bakarrik egiten du; ez du konparazioa mugatzen. | `id`, `kodea` (UQ), `izena`, `deskribapena` |
| `Adierazlea` | Serie bakoitza: «adierazle berri bat = errenkada berri bat». | `id`, `kontzeptua_id` (FK), `kodea` (UQ), `izena`, `iturria_id` (FK), `dataset_kodea`, `unitatea`, `maiztasuna`, `mota`, `adina`, `sexua`, `kalkulua`, `iragazkiak` (JSON) |
| `Iturria` | Datu-iturriak (Eurostat, INE): esteka, lizentzia eta nola aipatu. Katalogoak eta kredituek hemendik erakusten dituzte. | `id`, `kodea` (UQ), `izena`, `url`, `lizentzia`, `aipamena` |
| `Lurraldea` | EB27, herrialdeak eta Espainiako erkidegoak. | `id`, `kodea` (UQ), `izena`, `maila` |
| `Balioa` | Adierazle, lurralde eta aldi bakoitzeko balio bat. | `id`, `adierazlea_id` (FK), `lurraldea_id` (FK), `aldia`, `balioa` |
| `AdierazleJatorria` | Adierazle kalkulatu bakoitza bere jatorrizko adierazleekin lotzen du. | `id`, `kalkulatua_id` (FK), `jatorria_id` (FK) |
| `Inportazioa` | Inportazioen historia. | `id`, `data`, `iturria_id` (FK), `modua` (inkrementala / osoa), `egoera`, `errenkada_kopurua` |
| `TxatKontsulta` | Txataren erregistroa; SQLa Kontrol-panelean bakarrik ikusten da, azken kontsultak `data`-ren arabera ordenatuta. | `id`, `erabiltzailea_id` (FK), `galdera`, `sql_kodea`, `emaitza`, `erantzun_denbora`, `data` |
| `Ezarpenak` | app1-en ezarpenak, administratzaileak alda ditzakeenak: zutabe bat ezarpen bakoitzeko. Errenkada bakarra du, eta ez du erlaziorik. | `id`, `txat_eguneko_muga` |
| `Erabiltzailea` eta `Token` | Django-ren erabiltzaileak eta DRF-ren tokenak (ikus Oharrak). Rola: `is_staff` = administratzailea (app1); gainerakoak ikasleak (app2 eta mugikorra). | `id`, `username`, `password`, `is_staff`, `is_active` · `key`, `erabiltzailea_id` (FK), `created` |

- `adina` eta `sexua` DatuGune-ren etiketak dira, iturri guztientzat berdinak (lehenetsia: Guztira). Iturri bakoitzaren kodeak `iragazkiak` JSONean daude, eta egokitzaileak bakarrik irakurtzen ditu.
- `aldia` testua da: `2026` (urtekoa), `2026-Q4` (hiruhilekoa) edo `2026-11` (hilekoa). Ez dago data-zutaberik.

## `rag_datuak` bista

Txatbotak ikusten duen bakarra. Migrazio batek sortzen du, eta ez du daturik gordetzen: `Balioa`-tik kalkulatzen da kontsulta bakoitzean. LLMak balioak irakurri besterik ez du egiten; formula finkoak bistak kalkulatzen ditu.

| Zutabea | Edukia |
| --- | --- |
| `adierazlea` | Bistako izena: BPG, Biztanleria, BPG biztanleko, Langabezia-tasa, Gazteen langabezia-tasa, KPI indizea, Inflazio-tasa (KPI) edo Inflazio-tasa (KPIH) |
| `unitatea`, `maiztasuna` | Katalogokoak; inflazio-tasetan, % |
| `lurraldea`, `lurralde_mota` | Izena eta mota (`eb`, `herrialdea` edo `erkidegoa`) |
| `aldia`, `balioa` | `Balioa`-koak |
| `urte_arteko_aldaketa_pct` | Aurreko urteko aldi berarekiko aldaketa (%). NULL tasetan, eta aurreko urteko datua falta denean |
| `iturria` | Eurostat, INE edo INE (BJA) |

- **Inflazio-tasa:** indizearen urte arteko aldaketa. `aldia` hilabetea bada, hilabete horretakoa; urtea bada, abendukoa.
- **Langabezia-tasa:** izen bakarra, eta aldiak erabakitzen du iturria. Urtekoa Eurostatena da (lurralde guztiak); hiruhilekoa, INEren BJA (Espainia eta erkidegoak).

## Erlazioak

Erlazio guztiak 1:N dira, erabiltzailea eta tokena izan ezik (1:1).

| Erlazioa | Kardinalitatea | Esanahia |
| --- | --- | --- |
| Kontzeptua → Adierazlea | 1:N | Kontzeptu batek adierazle bat edo gehiago taldekatzen ditu; adierazle bakoitza kontzeptu bakar batena da. |
| Iturria → Adierazlea | 1:N | Iturri batek adierazle asko ditu. Kalkulatu batek bere jatorrien iturria du. |
| Iturria → Inportazioa | 1:N | Inportazio bakoitza iturri bakar batena da. |
| Adierazlea → Balioa | 1:N | Adierazle batek balio asko ditu (lurralde eta aldi bakoitzeko bat). |
| Lurraldea → Balioa | 1:N | Lurralde batek balio asko ditu (adierazle eta aldi bakoitzeko bat). |
| Adierazlea → AdierazleJatorria (`kalkulatua_id`) | 1:N | Kalkulatu batek jatorri bat edo gehiago ditu (BPG biztanleko: BPG eta biztanleria). |
| Adierazlea → AdierazleJatorria (`jatorria_id`) | 1:N | Adierazle deskargatu bat kalkulatu baten edo gehiagoren jatorria izan daiteke. |
| Erabiltzailea → TxatKontsulta | 1:N | Erabiltzaile batek (ikasleak txatean, administratzaileak kontrol-paneleko proba-txatean) kontsulta asko egiten ditu. |
| Erabiltzailea → Token | 1:1 | Erabiltzaile bakoitzak token bat du. |

`AdierazleJatorria`-ren bi erlazioek `Adierazlea` bera beste `Adierazlea` batzuekin lotzen dute (N:M bere buruarekin). Taula da jatorrien iturri bakarra: kalkulu-funtzio bakoitzak jatorriak kodearen bidez jasotzen ditu, ez ordenaren bidez.

## Arauak

Ereduak arau hauek betetzen ditu; batzuk datu-basean daude (UQ, FK) eta beste batzuk zerbitzu-geruzan.

1. **Balio bakarra:** `Balioa`-n (adierazlea, lurraldea, aldia) bakarra da. Inportazioa idenpotentea da: update/insert bidez (`INSERT … ON DUPLICATE KEY UPDATE`), eta `Balioa` ez da inoiz husten.
2. **Bi faseko inportazioa:** lehenik iturrietatik deskargatzen da; gero, kalkulatuak kalkulatu eta gordetzen dira. Transakzio bat iturri bakoitzeko: iturri batek huts egiten badu, besteenak gordetzen dira. Kalkulatuak beren iturriaren transakzioaren amaieran gordetzen dira.
3. **Kalkulatuen jatorria:** kalkulatu bat adierazle deskargatuetatik bakarrik kalkulatzen da, inoiz ez beste kalkulatu batetik. `AdierazleJatorria` `kalkulua` nulua ez duten adierazleentzat bakarrik erabiltzen da.
4. **Kalkulatuak (MVP):** BPG biztanleko = BPG / biztanleria. BJA urtekoa = lau hiruhilekoen batez bestekoa, urte osoekin bakarrik.
5. **Konparazioa:** grafiko batean edozein adierazle eta lurralde konbina daiteke; baldintza bakarra maiztasun bera izatea da. Adierazle bakoitzak bere lurralde-hautaketa du. Interfazearen araua da, ez datu-basearena.
6. **Txatbota:** `rag_datuak` SQL bista laua da (ez entitatea), eta txatbotak ikusten duen bakarra. Irakurtzeko soilik den erabiltzaile batek atzitzen du.

**Eraldaketak `mota`-ren arabera.** `maila` (BPG, biztanleria): urte arteko aldakuntza, aurreko aldiarekiko aldakuntza eta 100 oinarria. `indizea` (KPI, KPIH, etxebizitzaren prezioa): horiek, gehi inflazio metatua. `tasa` (langabezia, zorra): urte arteko eta aurreko aldiarekiko aldakuntza, puntuetan; 100 oinarririk gabe. APIak balioztatzen du (400 baimenduta ez badago); app2k baimendutakoak bakarrik eskaintzen ditu.
