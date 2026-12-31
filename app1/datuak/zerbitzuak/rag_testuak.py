"""LLMari bidaltzen zaizkion testuak: bi promptak eta rag_datuak bistaren deskribapena.

Groq-ekin egindako probetan neurtuta daude: aldatuz gero, proba horiek errepikatu behar dira.
"""
from llama_index.core import PromptTemplate

BISTA = "rag_datuak"
# LLMak hau itzultzen du galdera bistako adierazleei buruzkoa ez denean
EZ_DAGO = "EZ_DAGO"

# Adibideetan, zutabe berak beti
ZUTABEAK = "adierazlea, lurraldea, aldia, balioa, unitatea, urte_arteko_aldaketa_pct, iturria"

SQL_PROMPTA = PromptTemplate(
    "Sortu {dialect} kontsulta bakar bat galderari erantzuteko.\n"
    "Itzuli SQLa bakarrik: azalpenik, markdownik eta beste testurik gabe.\n"
    "Erabili eskeman dauden taula eta zutabeak bakarrik.\n"
    f"Hautatu beti: {ZUTABEAK}. "
    "Agregazioetan (AVG...) bakarrik: kendu aldia eta urte_arteko_aldaketa_pct, eta erabili GROUP BY.\n"
    "Serieak aldiaren arabera ordenatu. Ez erabili LIMIT, sailkapenetan edo azken datua eskatzean izan ezik.\n"
    f"Galdera zerrendako adierazleei buruzkoa ez bada, itzuli {EZ_DAGO} bakarrik. "
    "Ez ordeztu adierazle bat beste batekin.\n"
    "Eskema:\n{schema}\n\nGaldera: {query_str}\nSQL: "
)

ERANTZUN_PROMPTA = PromptTemplate(
    "Galdera bat emanda, SQL kontsulta bat exekutatu da eta emaitza hau lortu da.\n"
    "Erantzun galderari euskaraz, emaitzan oinarrituta soilik, gehienez 3 esaldi laburretan eta markdownik gabe.\n"
    "Idatzi balioak eta aldiak emaitzan dauden bezala. Ez gehitu iruzkinik, arrazoirik edo beste daturik, "
    "eta ez aipatu iturria.\n"
    "Ez kopiatu zerrenda: eman lehen eta azken balioa, minimoa eta maximoa, eta gomendatu DatuGuneko "
    "Esploratzailea serie osoa ikusteko.\n"
    "Galdera: {galdera}\nEmaitza:\n{emaitza}\nErantzuna: "
)

TESTUINGURUA = f"""\
{BISTA}: datu sozioekonomikoen taula laua. Errenkada bakoitza balio bat da.
aldia testua da: '2024' (urtekoa), '2024-Q4' (hiruhilekoa), '2024-11' (hilekoa).
Adierazleak (izen zehatzak):
  - 'BPG' (milioi euro, urtekoa)
  - 'Biztanleria' (pertsona, urtekoa)
  - 'BPG biztanleko' (euro, urtekoa)
  - 'Langabezia-tasa' (%): aldia 'YYYY' urte baterako (lurralde guztiak), 'YYYY-Qn' hiruhileko baterako \
(Espainia eta erkidegoak bakarrik)
  - 'Gazteen langabezia-tasa' (%, urtekoa): 25 urtetik beherakoak
  - 'KPI indizea' (hilekoa; Espainia eta erkidegoak): prezioen indizea, ez inflazioa
  - 'Inflazio-tasa (KPI)' (%; Espainia eta erkidegoak)
  - 'Inflazio-tasa (KPIH)' (%; EB27 eta herrialdeak, erkidegorik ez)
Galderan, komatxo edo parentesi artean dauden izenak, aldiak eta iragazkiak zehatzak dira: erabili bere horretan.
Inflazio-tasa aurreko urteko aldi berarekikoa da: irakurri balioa, ez kalkulatu. Galderak hilabete bat aipatzen \
badu, aldia 'YYYY-MM'; bestela 'YYYY' (abendutik abendura).
urte_arteko_aldaketa_pct: aurreko urteko aldi berarekiko aldaketa edo hazkundea (%), kalkulatuta.
Galderak aldirik aipatzen ez badu, eman azken datua: ORDER BY aldia DESC LIMIT 1.
Serieetan, maiztasuna = 'urtekoa', galderak hiruhilekoak edo hilabeteak eskatzen ez baditu.
Sailkapenetan: iragazi lurralde_mota eta aldi bakarra (aipatzen ez bada, MAX(aldia)), ORDER BY balioa eta LIMIT \
(LIMIT 1 handiena edo txikiena galdetzen bada).
Adibideak (galdera -> SQLa):
- 'Madril' urte arteko inflazioa 2022ko maiatzean (2022-05)?
SELECT {ZUTABEAK} FROM {BISTA} WHERE adierazlea = 'Inflazio-tasa (KPI)' AND lurraldea = 'Madril' \
AND aldia = '2022-05';
- Alderatu 'Aragoi' eta 'Italia' inflazioa 2019an.
SELECT {ZUTABEAK} FROM {BISTA} WHERE (adierazlea, lurraldea) IN (('Inflazio-tasa (KPI)', 'Aragoi'), \
('Inflazio-tasa (KPIH)', 'Italia')) AND aldia = '2019';
- Zein lurralde_mota = 'erkidegoa' izan zuen inflazio txikiena 2018an?
SELECT {ZUTABEAK} FROM {BISTA} WHERE adierazlea = 'Inflazio-tasa (KPI)' AND lurralde_mota = 'erkidegoa' \
AND aldia = '2018' ORDER BY balioa ASC LIMIT 1;
- ¿Cuánto creció el 'BPG' de 'Belgika' en 2017?
SELECT {ZUTABEAK} FROM {BISTA} WHERE adierazlea = 'BPG' AND lurraldea = 'Belgika' AND aldia = '2017';
- How has 'Langabezia-tasa' changed in 'Asturias' since 2012?
SELECT {ZUTABEAK} FROM {BISTA} WHERE adierazlea = 'Langabezia-tasa' AND lurraldea = 'Asturias' \
AND maiztasuna = 'urtekoa' AND aldia >= '2012' ORDER BY aldia;
Inflazio metatua (bi aldiren artean): 'KPI indizea'-rekin bakarrik, ez batu inflazio-tasak. Adibidea \
(Espainia, 2021eko urtarriletik 2024ko abendura):
SELECT a.lurraldea, a.aldia AS hasiera_aldia, b.aldia AS amaiera_aldia, \
ROUND((b.balioa / a.balioa - 1) * 100, 2) AS inflazio_metatua_pct, a.iturria \
FROM {BISTA} a JOIN {BISTA} b ON b.adierazlea = a.adierazlea AND b.lurraldea = a.lurraldea \
WHERE a.adierazlea = 'KPI indizea' AND a.lurraldea = 'Espainia' AND a.aldia = '2021-01' AND b.aldia = '2024-12';"""
