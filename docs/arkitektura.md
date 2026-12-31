# Arkitektura

DatuGunek bi aplikazio ditu, Docker Compose bidez: **app1** (Django: ereduak, zerbitzu-geruza, administrazioa, Kontrol-panela, REST APIa, inportazioa eta RAG txatbota; Apache + mod_wsgi) eta **app2** (React: ikasleen frontend-a; Apachek bertsio konpilatua zerbitzatzen du eta `/api/` app1era bideratzen du `mod_proxy`-rekin). Datu-basea MySQL da. Aplikazio mugikorra (React Native + Expo) REST API bereko beste bezero bat da.

## Sistema

### Garapena

![Arkitektura: garapena](irudiak/arkitektura-DatuGune-v2-garapena.png)

Garapenean dena Docker Compose bidez exekutatzen da: app1, app2 eta MySQL edukiontzi bereizietan. Hileko programatutako zeregina zerbitzariaren cron-ean instalatzen da, eta `eguneratu_datuak` exekutatzen du app1 edukiontzian. Garapenean ez da programatzen: komandoa eskuz exekutatzen da. app1ek Eurostat eta INE APIetatik deskargatzen ditu datuak eta Groq erabiltzen du txatbotarentzat (garapenean, LLMaren simulazio-moduan).

### Ekoizpena

![Arkitektura: ekoizpena](irudiak/arkitektura-DatuGune-v2-ekoizpena.png)

Ekoizpenean app1 eta app2 zerbitzari bereizietan egon daitezke, Internet tartean dutela. app2ren Apachek `/api/` app1era bideratzen du HTTPS bidez, eta app1ek app2ren zerbitzariaren eskaerak bakarrik onartzen ditu. Nabigatzaileak eta aplikazio mugikorrak app2ren URLa bakarrik ezagutzen dute. app1en administrazioa eta Kontrol-panela ez daude kanpora argitaratuta.

## Geruzak

### app1 (Django)

![Geruzak: app1](irudiak/geruzak-app1.png)

Django MVT da, kontzeptuz MVC: Kontrolatzailea = ikuspegiak (views); Bista = HTML plantillak eta JSON serializers; Eredua = zerbitzuak + ORMa. Sarrera guztiek (Django admin, Kontrol-panela, REST APIa eta `eguneratu_datuak` komandoa) zerbitzu-geruza bera erabiltzen dute, eta logika ez dago ez ikuspegietan ez administrazioan. Inportazio-zerbitzuak `DatuIturria` interfazearen bidez lan egiten du, iturri bakoitzeko adaptatzaile batekin, eta txatbotak `rag_datuak` bista bakarrik ikusten du.

#### Karpetak eta geruzak

app1ek Django aplikazio bakarra du, `datuak`. Karpetek Django-ren ohiko egitura jarraitzen dute; taulak karpeta bakoitza zein geruzatakoa den adierazten du.

```
app1/
├── konfigurazioa/
└── datuak/
    ├── admin.py, forms.py      Aurkezpena
    ├── views.py, templates/, static/    Aurkezpena (Kontrol-panela)
    ├── api/                    Aurkezpena
    ├── management/commands/    Aurkezpena
    ├── zerbitzuak/             Zerbitzu-geruza
    ├── iturriak/               Iturrien adaptatzaileak
    ├── models.py               Datu-geruza
    ├── migrations/             Datu-geruza
    ├── fixtures/               Datu-geruza
    └── tests/
```

| Geruza | Karpetak | Zertarako |
| --- | --- | --- |
| Aurkezpena | `admin.py`, `forms.py`, `views.py`, `templates/`, `static/`, `api/`, `management/commands/` | Eskaerak jaso, zerbitzuei deitu eta erantzuna itzuli. |
| Zerbitzu-geruza | `zerbitzuak/` | Negozio-logika: inportazioa, kalkuluak, eraldaketak eta txata. |
| Iturrien adaptatzaileak | `iturriak/` | Eurostat eta INE APIei deitu, eta erantzuna formatu komunera bihurtu. |
| Datu-geruza | `models.py`, `migrations/`, `fixtures/` | Ereduak, taulen bertsioak eta hasierako katalogoa. |
| Geruzetatik kanpo | `konfigurazioa/`, `tests/` | Proiektuaren ezarpenak eta test automatikoak. |

- `templates/` eta `api/` paper bera dute: sistematik kanpora bidaltzen den eduki dinamikoa sortzen dute. Lehenengoak HTMLa sortzen du administratzailearen nabigatzailearentzat; bigarrenak, JSONa app2rentzat eta aplikazio mugikorrarentzat.
- `management/commands/` ere sarrera bat da: cron-ek komandoa abiarazten du, eta komandoak zerbitzuari deitzen dio.
- Deiak goitik behera doaz beti: aurkezpenak zerbitzuei deitzen die, eta zerbitzuek ereduak eta adaptatzaileak erabiltzen dituzte.

### Bezeroak (weba eta mugikorra)

![Geruzak: bezeroak](irudiak/geruzak-bezeroak.png)

Bezeroek Bista eta Kontrolatzailea baino ez dute: osagaiak (bista), hook propioak (kontrolatzailea: egoera, aukerak eta APIaren erantzuna grafikorako eta taularako antolatzea, datuak eraldatu gabe) eta `api/` modulua (`fetch`, URLa, tokena eta erroreak). Eredua app1en dago eta APIaren bidez erabiltzen da; eraldaketak app1en kalkulatzen dira, eta horregatik ez dira bezero bakoitzean bikoizten. Aplikazio mugikorrak gailuko biltegia ere badu (SecureStore tokenarentzat, AsyncStorage azken kontsultarentzat eta SQLite txat-historiarentzat), konexiorik gabe erabiltzeko.

**Erabakia: patroi bera, kode partekaturik gabe.** Aplikazio mugikorrak app2ren egitura bera jarraitzen du (bista, hookak eta `api/` modulua, izen berekin), baina kodea kopiatu eta egokitu egiten da, ez da partekatzen. Arrazoiak: monorepo batek konfigurazio gehigarria eskatzen du (Metro eta Vite pakete komunarekin, Docker eraikuntza), weba eta mugikorra React bertsio berean mantendu behar dira, eta mugikorreko hookak ez dira berdinak (gailuko biltegia, SecureStore). Bikoiztutako kodea fitxategi gutxi batzuk dira.

## Diseinu-ereduak (justifikatutakoak bakarrik)

- **MVC (MVT):** Django-ren egitura estandarra.
- **Zerbitzu-geruza:** logika ez dago ez ikuspegietan ez administrazio-panelean; guztiek zerbitzu berak erabiltzen dituzte.
- **Interfazea + iturri bakoitzeko adaptatzaileak:** `DatuIturria` interfazea, `EurostatIturria` eta `IneIturria` adaptatzaileekin; bakoitzak bere formatua formatu komunera bihurtzen du. Iturri berri bat = adaptatzaile berri bat.
- **Mendekotasun-injekzio sinplea:** inportazio-zerbitzuak iturria parametro gisa jasotzen du; sarerik gabe proba daiteke, iturri faltsu batekin.
- **Nahita baztertuak:** Repository, Unit of Work, faktoriak eta singletonak. Django-k jada ORMa eta `transaction.atomic` dakartza.

## Etorkizuneko hobekuntzak

- **Monorepo (npm workspaces):** `api/` modulua eta hookak pakete komun batean jarri, weban eta mugikorrean kode bera erabiltzeko. MVPan ez da egiten (ikus goiko erabakia).
