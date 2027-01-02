# Erabilera-kasuak

MVPak 20 erabilera-kasu ditu, hiru aktorerentzat: Ikaslearenak 8, Administratzailearenak 7 eta Sistemarenak 1, eta lau partekatu: saioa hastea eta amaitzea (EK-01, EK-02), inportazioa (EK-18) eta galdera erantzutea (EK-20). Negozio-arauak (NA-xx): [negozio-arauak.md](negozio-arauak.md).

## Aktoreak

| Aktorea | Mota | Non | Deskribapena |
| --- | --- | --- | --- |
| Ikaslea | nagusia | app2 (weba) eta aplikazio mugikorra | Administratzaileak alta emandako ikasle aktiboa. Datuak kontsultatzen ditu eta txatbotari galdetzen dio. |
| Administratzailea | nagusia | app1 (Django) | `is_staff` duen erabiltzailea. Ikasleak, katalogoa eta lurraldeak kudeatzen ditu, eta inportazioak jarraitzen ditu. |
| Sistema (programatutako zeregina) | nagusia | zerbitzaria (cron) | Hilero, datuak modu inkrementalean eguneratzen ditu. |
| Eurostat APIa | bigarren mailakoa | kanpoan | Datuak JSON-stat formatuan ematen ditu, gakorik gabe. |
| INE APIa | bigarren mailakoa | kanpoan | Datuak JSON formatuan ematen ditu, gakorik gabe. |
| Groq (LLM) | bigarren mailakoa | kanpoan | Txatbotaren galderak SQL bihurtzen ditu. |

## Erabilera-kasuen zerrenda

Ikaslearen kasu guztiak bi bezeroetan daude (weba eta mugikorra), konexiorik gabeko portaera izan ezik (ikus NA-12). Lurraldeak alderatzea ez da kasu bereizia: EK-04an lurralde bat baino gehiago aukeratzea da.

| ID | Erabilera-kasua | Aktorea | Aplikazioa | Harremana |
| --- | --- | --- | --- | --- |
| EK-01 | Saioa hasi | Ikaslea, Administratzailea | app2, mugikorra, app1 | — |
| EK-02 | Saioa amaitu | Ikaslea, Administratzailea | app2, mugikorra, app1 | — |
| EK-03 | Hasierako panela ikusi (Euskadiko, Espainiako eta EBko adierazle nagusiak) | Ikaslea | app2, mugikorra | — |
| EK-04 | Datuak esploratu: adierazlea, lurraldeak eta aldia → grafikoa eta taula | Ikaslea | app2, mugikorra | — |
| EK-05 | Bigarren adierazle bat gehitu (bi ardatz bertikal) | Ikaslea | app2, mugikorra | EK-04 hedatzen du (extend) |
| EK-06 | Eraldaketa bat aplikatu adierazle bati | Ikaslea | app2, mugikorra | EK-04 hedatzen du (extend) |
| EK-07 | Taula CSVn deskargatu | Ikaslea | app2, mugikorra | EK-04 hedatzen du (extend) |
| EK-08 | Lurralde-fitxa ikusi (menuko ikuspegi propioa: adierazle guztien azken balioa, kontzeptuka) | Ikaslea | app2, mugikorra | — |
| EK-09 | Adierazleen katalogoa kontsultatu (iturria eta azken eguneratzea) | Ikaslea | app2, mugikorra | — |
| EK-10 | Txatbotari galdetu | Ikaslea (+ Groq) | app2, mugikorra | EK-20 barne hartzen du (include) |
| EK-11 | Ikasleak kudeatu (alta, aldatu, desaktibatu, pasahitza aldatu) | Administratzailea | app1 | — |
| EK-12 | Adierazleen katalogoa kudeatu (kontzeptuak, adierazleak, iturriak) | Administratzailea | app1 | — |
| EK-13 | Lurraldeak kudeatu | Administratzailea | app1 | — |
| EK-14 | Kontrol-panela ikusi (azken inportazioa eta txatbotaren azken kontsultak, SQLarekin) | Administratzailea | app1 | — |
| EK-15 | Datuak eskuz eguneratu: inkrementala («Eguneratu orain») edo karga osoa («Kargatu datu guztiak») | Administratzailea | app1 | EK-18 barne hartzen du (include) |
| EK-16 | Inportazioen historia kontsultatu | Administratzailea | app1 | — |
| EK-17 | Datuak hilero eguneratu | Sistema | zerbitzaria | EK-18 barne hartzen du (include) |
| EK-18 | Datuak inportatu (inkrementala edo osoa) | Administratzailea, Sistema (+ Eurostat, INE) | app1 | — |
| EK-19 | Txatbota probatu kontrol-paneletik (erantzuna, SQLa, errenkadak eta denbora) | Administratzailea | app1 | EK-20 barne hartzen du (include) |
| EK-20 | Galdera erantzun (SQL sortu, exekutatu eta erantzuna idatzi) | (+ Groq) | app1 | — |

## Erabilera-kasuen diagrama

![Erabilera-kasuen diagrama](irudiak/erabilera-kasuak-DatuGune.png)

## Erabilera-kasu nagusien deskribapena

Bost kasu deskribatzen dira xehe: sarbidea, esploratzailea, txatbota, katalogoa eta inportazioa. Gainerakoak zerrendako lerroarekin ulertzen dira.

### EK-01 Saioa hasi

- **Aktorea:** Ikaslea (app2 edo mugikorra). Administratzaileak Django-ren saio-hasiera estandarra erabiltzen du app1en.
- **Aurrebaldintza:** administratzaileak ikaslea alta emanda du, eta aktibo dago.
- **Fluxu nagusia:**
  1. Ikasleak emaila eta pasahitza idazten ditu.
  2. app2k edo mugikorrak APIari bidaltzen dizkio.
  3. APIak egiaztatzen ditu eta token bat itzultzen du.
  4. Bezeroak tokena gordetzen du eta hasierako panela erakusten du (EK-03).
- **Fluxu alternatiboak:**
  - Datu okerrak edo ikasle inaktiboa: APIak sarbidea ukatzen du; mezu orokorra, arrazoia zehaztu gabe.
  - Mugikorra: tokena SecureStore-n dago eta baliozkoa da → saioa zuzenean irekitzen da.
- **Postbaldintza:** ikasleak saioa irekita du eta APIa tokenarekin deitzen du.

### EK-04 Datuak esploratu

- **Aktorea:** Ikaslea.
- **Aurrebaldintza:** saioa irekita.
- **Fluxu nagusia:**
  1. Ikasleak kontzeptua eta adierazlea (aldaera) aukeratzen ditu.
  2. Lurralde bat edo gehiago aukeratzen ditu.
  3. Aldia (hasiera eta amaiera) eta grafiko-mota aukeratzen ditu.
  4. app2k APIari datuak eskatzen dizkio, erakusten den tartea bakarrik.
  5. Sistemak grafikoa, taula eta adierazle nagusiak erakusten ditu, unitatearekin eta iturriarekin.
- **Hedapenak:** EK-05 (bigarren adierazlea, maiztasun berekoa), EK-06 (eraldaketa), EK-07 (CSV).
- **Fluxu alternatiboak:**
  - Tartean daturik ez: mezua, grafiko hutsik gabe.
  - Mugikorra konexiorik gabe: abisua; gordetako azken kontsulta erakusten da, bere datarekin (NA-12).

### EK-10 Txatbotari galdetu

- **Aktorea:** Ikaslea; bigarren mailakoa: Groq.
- **Aurrebaldintza:** saioa irekita eta eguneko muga gainditu gabe.
- **Fluxu nagusia:**
  1. Ikasleak galdera idazten du hizkuntza naturalean.
  2. app1ek galderako izenak eta aldiak bistakoekin ordezten ditu, eta SQL bihurtzen du LLMarekin, `rag_datuak` bistaren gainean.
  3. app1ek SQLa egiaztatzen du (izenak, urteak, maiztasuna) eta irakurtzeko soilik den erabiltzaile batekin exekutatzen du. Huts eginez gero, LLMari behin eskatzen dio zuzentzeko.
  4. app1ek erantzun laburra itzultzen du, interfazearen hizkuntzan eta iturriarekin. Kodeak idazten du beti: 12 errenkada edo gutxiago, edo aldi bakarreko zerrenda bat, osorik; serie luzeagoetan, lehen eta azken balioa, minimoa eta maximoa.
  5. Galdera, SQLa, emaitza eta denbora `TxatKontsulta`-n gordetzen dira.
- **Fluxu alternatiboak:**
  - Eguneko muga gaindituta edo galdera luzeegia: mezua, LLMari deitu gabe.
  - Adierazlea ez dago bistan: katalogora bideratzen du. Sexua, zor publikoa, etxebizitza edo Espainiatik kanpoko inflazio metatua eskatuz gero, LLMari deitu gabe.
  - Errorea (SQL baliogabea, Groq ez dago erabilgarri): mezu orokorra; xehetasuna zerbitzarian erregistratzen da.
  - Errenkada asko: laburpena eta Esploratzailea erabiltzeko gomendioa.

### EK-12 Adierazleen katalogoa kudeatu

- **Aktorea:** Administratzailea.
- **Fluxu nagusia (adierazle berri bat gehitu):**
  1. Kontzeptua sortzen du, berria bada.
  2. Adierazlea sortzen du.
  3. Karga osoa exekutatzen du (EK-15), balioak `Balioa` taulara iristeko.
- **Oharra:** lurralde bat gehitzean (EK-13) edo adierazle baten dataseta edo iragazkiak aldatzean ere karga osoa behar da.

### EK-18 Datuak inportatu

- **Aktorea:** Administratzailea (EK-15, Kontrol-paneletik edo komando bidez) edo Sistema (EK-17); bigarren mailakoak: Eurostat eta INE.
- **Fluxu nagusia:**
  1. Inportazioa abiatzen da, modu inkrementalean (uneko urtea eta aurreko hirurak) edo osoan (20 urte).
  2. Adierazle bakoitzeko, bere iturriaren adaptatzaileak datuak deskargatzen ditu, lurraldearen eta aldiaren arabera iragazita.
  3. Errenkada komunetara bihurtzen dira eta update/insert bidez gordetzen dira, transakzio batean.
  4. Bigarren fasean, adierazle kalkulatuak kalkulatu eta gordetzen dira.
  5. Inportazioa `Inportazioa`-n erregistratzen da (data, iturria, modua, egoera, errenkada kopurua).
- **Fluxu alternatiboak:**
  - Iturri batek huts egiten du: haren transakzioa atzera botatzen da, egoera «errorea» gisa erregistratzen da, eta lehendik zeuden datuak bere horretan geratzen dira.
  - Modu inkrementalean, baliorik gabeko adierazleak ez dira deskargatzen: abisua ematen da, karga osoa behar dutela adieraziz. `Balioa` hutsik badago, ez da ezer inportatzen.
