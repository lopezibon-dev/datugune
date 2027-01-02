# Eskakizunak

DatuGunek hiru aktore ditu: **Ikaslea** (weba eta aplikazio mugikorra), **Administratzailea** (app1) eta **Sistema** (hileko programatutako zeregina). Erabilera-kasuen zerrenda eta diagrama: [erabilera-kasuak.md](erabilera-kasuak.md). Arau zehatzak: [negozio-arauak.md](negozio-arauak.md).

## Eskakizun funtzionalak

**Ikaslea.** Saioa hasi behar du DatuGune erabiltzeko, weban (app2) zein Android-erako aplikazio mugikorrean; bi bezeroek funtzio berak dituzte. Hasierako panelean Euskadiko, Espainiako eta EBko adierazle nagusiak ikusten ditu, txarteletan. Esploratzailean adierazle bat, lurralde bat edo gehiago eta aldi bat aukeratzen ditu, eta datuak grafikoan eta taulan ikusten ditu; taula CSVn deskarga dezake. Maiztasun bereko bigarren adierazle bat gehi dezake grafiko berean, bi ardatz bertikalekin, eta adierazle bakoitzari eraldaketa bat aplika diezaioke (urte arteko aldakuntza, aurreko aldiarekiko aldakuntza, 100 oinarria edo inflazio metatua), bere motak baimentzen dituenen artean. Lurralde-fitxan lurralde baten adierazle guztien azken balioa ikusten du, kontzeptuka taldekatuta. Txatbotari galderak egiten dizkio hizkuntza naturalean, eta adierazleen katalogoan bakoitzaren iturria eta azken eguneratzea kontsultatzen ditu. Aplikazio mugikorrak, konexiorik gabe, gordetako azken kontsulta eta txataren historia erakusten ditu.

**Administratzailea.** app1en ikasleei alta ematen die eta desaktibatzen ditu, eta adierazleen katalogoa eta lurraldeak kudeatzen ditu. Kontrol-panelean azken inportazioaren egoera eta txatbotaren azken kontsultak ikusten ditu, sortutako SQLarekin, eta datuak eskuz eguneratzen ditu: inkrementala («Eguneratu orain») edo karga osoa («Kargatu datu guztiak»). Lehen karga osoa instalazioaren ondoren egiten du. Inportazioen historia ere kontsultatzen du. Kontrol-panelean txatbota proba dezake: galdera bat egin eta erantzunarekin batera sortutako SQLa, emaitza eta erantzun-denbora ikusten ditu. Ikasleen txatak erabiltzen duen zerbitzu bera da, app2tik pasatu gabe.

**Sistema.** Hilero, programatutako zeregin batek uneko urteko eta aurreko hiru urteetako datuak berriro deskargatzen eta eguneratzen ditu. Karga osoa (20 urte) administratzaileak abiarazten du.

## Eskakizun ez-funtzionalak

| ID | Gaia | Eskakizuna |
| --- | --- | --- |
| EEF-01 | Segurtasuna | Ikaslea app2ra eta haren bidez `/api/`-ra bakarrik iristen da. app1en administrazioa eta kontrol-panela ez daude kanpora argitaratuta. |
| EEF-02 | Segurtasuna | APIa tokenekin (DRF TokenAuthentication) eta rolen araberako baimenekin babestuta dago. |
| EEF-03 | Segurtasuna | Txatbotak `rag_datuak` bista bakarrik ikusten du (zerrenda zuri programatikoa), irakurtzeko soilik den datu-baseko erabiltzaile batekin. Erroreak ez zaizkio bezeroari erakusten. |
| EEF-04 | Segurtasuna | Sekretuak ingurune-aldagaietan eta GitHub Secrets-en, inoiz ez biltegian. Mugikorrean, tokena SecureStore-n. |
| EEF-05 | Erabilgarritasuna | app2 responsive da (pantaila zabala, tableta, mugikorra) eta HTML semantikoa erabiltzen du. |
| EEF-06 | Hizkuntza | MVPa euskaraz dago, baina interfazeko testu guztiak itzulgarriak dira (`t()`, react-i18next). |
| EEF-07 | Errendimendua eta kostua | Txatbotak Groqen doako planarekin funtzionatzen du: 100 eskaera egunean (galdera bakoitzak 1, edo 2 SQLa zuzendu behar bada) eta minutuko 8K token; ikasle bakoitzak eguneko muga du. |
| EEF-08 | Mantengarritasuna | Adierazle berri bat = katalogoan errenkada bat; iturri berri bat = `DatuIturria` inplementatzen duen adaptatzaile bat. Logika zerbitzu-geruzan dago. |
| EEF-09 | Kalitatea | Probak push eta PR bakoitzean (GitHub Actions); SonarCloud-en Quality Gate hito bakoitzean, eta huts eginez gero ezin da `main`-era batu. Proba automatikoek ez dute Groq erabiltzen. |
| EEF-10 | Hedapena | Garapenean dena Docker Compose bidez. Ekoizpenean app1 eta app2 zerbitzari bereizietan egon daitezke, HTTPS bidez lotuta. |
| EEF-11 | Mugikorra | Android, React Native + Expo. REST API bera erabiltzen du, app1 aldatu gabe. |
