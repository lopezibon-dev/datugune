# Negozio-arauak

Aplikazioak bete behar dituen arauak, gaika. Erabilera-kasuek ([erabilera-kasuak.md](erabilera-kasuak.md)) eta datu-ereduak ([datu-eredua.md](datu-eredua.md)) arau hauei erreferentzia egiten diete.

| ID | Gaia | Araua |
| --- | --- | --- |
| NA-01 | Sarbidea | Administratzaileak bakarrik ematen die alta ikasleei, app1en. Ez dago erregistrorik app2n ezta mugikorrean ere. Pasahitzak administratzaileak bakarrik aldatzen ditu; ikasleak ezin du bere pasahitza aldatu ezta berreskuratu ere. Ikaslearen erabiltzaile-izena bere emaila da. |
| NA-02 | Sarbidea | Ikasleak desaktibatu egiten dira (`is_active`); ezabatzea salbuespena da, eta haien txat-kontsultak ere ezabatzen ditu. Ikasle inaktibo batek ezin du saioa hasi ezta APIa erabili ere. Administratzaileak pasahitza aldatzean, ikaslearen tokena ezabatzen da, eta berriro saioa hasi behar du. |
| NA-03 | Sarbidea | Rola: `is_staff` = administratzailea (app1); gainerakoak, ikasleak (app2 eta mugikorra). Administratzailea superuser kontua da. Weba eta mugikorra saioa hasita bakarrik erabil daitezke. |
| NA-04 | Datuak | Lurraldeak: EB27ko herrialdeak, Espainia eta autonomia-erkidegoak (NUTS2 eta autonomia-erkidegoak bat datoz). |
| NA-05 | Datuak | Iragazkiek guztizkoak hartzen dituzte, adinaren eta sexuaren banakapenik gabe, adierazleak berak definitzen ez badu (adibidez, gazteen langabezia). |
| NA-06 | Datuak | Adierazle kalkulatuak: BPG biztanleko = BPG / biztanleria; BJA urtekoa = lau hiruhilekoen batez bestekoa, urte osoekin bakarrik. Deskargatutako adierazleetatik bakarrik ateratzen dira, eta «kalkulatua» etiketa dute. |
| NA-07 | Datuak | Prezio-indizeetatik (KPI, KPIH) indizea bakarrik gordetzen da. Inflazio-tasak kontsultatzean kalkulatzen dira; metatua = azken indizea / hasierako indizea − 1. |
| NA-08 | Esploratzailea | Bi adierazle desberdin alderatzen dira, eta baldintza bakarra maiztasun bera izatea da. Adierazle bakoitzak bere lurraldeak eta bere eraldaketa ditu. |
| NA-09 | Esploratzailea | Eraldaketa baimenduak adierazlearen motaren araberakoak dira: `maila` (BPG, biztanleria): urte arteko aldakuntza, aurreko aldiarekiko aldakuntza eta 100 oinarria; `indizea` (KPI, KPIH, etxebizitzaren prezioa): horiek gehi inflazio metatua; `tasa` (langabezia, zorra): urte arteko eta aurreko aldiarekiko aldakuntza, puntuetan. APIak 400 itzultzen du konbinazioa baimenduta ez badago. |
| NA-10 | Inportazioa | Transakzio bat iturri bakoitzeko: iturri batek huts egiten badu, haren aldaketak atzera botatzen dira eta besteenak gordetzen dira. Inportazioa idenpotentea da: adierazlea + lurraldea + aldia bakarra, update/insert bidez (badago, eguneratu; ez badago, txertatu). `Balioa` ez da inoiz husten. Inkrementala: uneko urtea eta aurreko hirurak, eta baliorik baduten adierazleak bakarrik; osoa: 20 urte, adierazle guztiak. Adierazle baten lehen balioak karga oso batekin iristen dira beti. Inportazio guztiak erregistratzen dira. |
| NA-11 | Txatbota | Ikasle bakoitzak eguneko galdera kopuru mugatua eta galderaren luzera maximoa ditu. Erantzuna interfazearen hizkuntzan da. SQLa ez zaio ikasleari erakusten. Emaitza errenkada bakarrekoa denean, zenbakia eta aldia kodeak idazten ditu. |
| NA-12 | Mugikorra | Konexiorik gabe: abisua eta kontsulta berriak desgaituta. Esploratzaileko azken kontsulta (iragazkiak, datuak eta data) eta txataren historia gailuan gordetzen dira eta erakusten dira. |
| NA-13 | Mugikorra | Saioa mantentzen da aplikazioa berriro irekitzean (tokena biltegi seguruan). Saioa amaitzean tokena ezabatzen da, baina gordetako datuak ez. Datuak gordetzen dituen erabiltzailearekin batera gordetzen dira: saioa beste ikasle batek hasten badu, aurrekoaren datuak ezabatzen dira. |
| NA-14 | Lurralde-fitxa | Adierazleak kontzeptuka taldekatzen dira: guztizkoa lehenik, eta adinaren edo sexuaren araberako aldaerak koskatuta azpian. Errenkada bakoitzak azken balioa, bere aldia, unitatea eta iturria ditu; kalkulatuek «kalkulatua» etiketa dute. |
