"""Txatbotaren testak: bista, RAG zerbitzua (LLM simulatuarekin), endpointa, muga eta erregistroa.

RAGak bere konexioa du (SQLAlchemy). Horregatik TransactionTestCase: testeko datuak benetan gorde behar dira.
"""
from datetime import timedelta
from unittest.mock import patch

from django.db import connection
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from sqlalchemy import URL

from datuak.models import Adierazlea, Ezarpenak, Lurraldea, TxatKontsulta
from datuak.zerbitzuak import rag
from datuak.zerbitzuak.aldiak import aldia_testuz
from datuak.zerbitzuak.rag_galdera import LURRALDEAK, adierazlea_ezaguna, ez_dago, prestatu
from datuak.zerbitzuak.txat import GALDERAREN_LUZERA

from .factories import (
    AdierazleaFactory,
    AdministratzaileaFactory,
    BalioaFactory,
    IkasleaFactory,
    IturriaFactory,
    LurraldeaFactory,
    TxatKontsultaFactory,
)

Maiztasuna, Mota = Adierazlea.Maiztasuna, Adierazlea.Mota
ZUTABEAK = "adierazlea, lurraldea, aldia, balioa, unitatea, iturria"


def testeko_url():
    """Testeko datu-basearen URLa (test_...), SQLAlchemy-rentzat."""
    db = connection.settings_dict
    return URL.create(
        "mysql+mysqldb", db["USER"], db["PASSWORD"] or None, db["HOST"], int(db["PORT"]), db["NAME"],
        query={"charset": "utf8mb4"},
    ).render_as_string(hide_password=False)


class TxatTestCase(TransactionTestCase):
    def setUp(self):
        ezarpenak = override_settings(RAG_DB_URL=testeko_url(), RAG_MODO="mock")
        ezarpenak.enable()
        self.addCleanup(ezarpenak.disable)
        self.ine = IturriaFactory(izena="INE")
        self.espainia = LurraldeaFactory(izena="Espainia")

    def adierazlea(self, kodea, balioak, maiztasuna=Maiztasuna.HILEKOA, mota=Mota.INDIZEA, **aukerak):
        aukerak.setdefault("iturria", self.ine)
        adierazlea = AdierazleaFactory(kodea=kodea, maiztasuna=maiztasuna, mota=mota, **aukerak)
        for aldia, balioa in balioak.items():
            BalioaFactory(adierazlea=adierazlea, lurraldea=self.espainia, aldia=aldia, balioa=balioa)
        return adierazlea

    def bista(self, adierazlea):
        with connection.cursor() as kurtsorea:
            kurtsorea.execute(
                "SELECT aldia, balioa, urte_arteko_aldaketa_pct, iturria FROM rag_datuak "
                "WHERE adierazlea = %s ORDER BY aldia",
                [adierazlea],
            )
            return [(a, float(b), None if u is None else float(u), i) for a, b, u, i in kurtsorea.fetchall()]


class BistaTest(TxatTestCase):
    def test_inflazio_tasa_hilekoa_eta_urtekoa(self):
        self.adierazlea("kpi", {"2023-11": 100, "2023-12": 100, "2024-11": 102, "2024-12": 103})
        self.assertEqual(
            self.bista("Inflazio-tasa (KPI)"),
            [("2024", 3, None, "INE"), ("2024-11", 2, None, "INE"), ("2024-12", 3, None, "INE")],
        )
        self.assertEqual(self.bista("KPI indizea")[-1], ("2024-12", 103, 3, "INE"))

    def test_kpih_tasa_bakarrik(self):
        self.adierazlea("kpih", {"2023-10": 100, "2024-10": 104})
        self.assertEqual(self.bista("Inflazio-tasa (KPIH)"), [("2024-10", 4, None, "INE")])
        self.assertEqual(self.bista("KPIH indizea"), [])

    def test_aurreko_urtea_falta_bada_ez_dago_aldaketarik(self):
        self.adierazlea("biztanleria", {"2012": 80, "2014": 82, "2015": 82.82}, Maiztasuna.URTEKOA, Mota.MAILA)
        self.assertEqual([u for _, _, u, _ in self.bista("Biztanleria")], [None, None, 1])

    def test_langabezia_izen_bakarra_aldiaren_arabera(self):
        self.adierazlea(
            "langabezia_tasa", {"2023": 12.2, "2024": 11.4}, Maiztasuna.URTEKOA, Mota.TASA,
            iturria=IturriaFactory(izena="Eurostat"),
        )
        self.adierazlea("langabezia_tasa_bja", {"2024-Q4": 10.6}, Maiztasuna.HIRUHILEKOA, Mota.TASA)
        self.assertEqual(
            self.bista("Langabezia-tasa"),
            [("2023", 12.2, None, "Eurostat"), ("2024", 11.4, None, "Eurostat"), ("2024-Q4", 10.6, None, "INE (BJA)")],
        )

    def test_gainerako_adierazleak_ez_daude(self):
        self.adierazlea("zor_publikoa", {"2024": 101}, Maiztasuna.URTEKOA, Mota.TASA)
        with connection.cursor() as kurtsorea:
            kurtsorea.execute("SELECT COUNT(*) FROM rag_datuak")
            self.assertEqual(kurtsorea.fetchone()[0], 0)


class RagTest(TxatTestCase):
    def setUp(self):
        super().setUp()
        self.adierazlea("kpi", {"2023-10": 100, "2024-10": 102.93, "2024-11": 103}, unitatea="indizea")

    def galdetu(self, sql):
        return rag.galdetu("Galdera?", rag.LlmSimulatua(sql=sql))

    def test_errenkada_bakarra_kodeak_idazten_du(self):
        emaitza = self.galdetu(
            f"SELECT {ZUTABEAK} FROM rag_datuak WHERE adierazlea = 'Inflazio-tasa (KPI)' AND aldia = '2024-10'"
        )
        self.assertEqual(emaitza.erantzuna, "Inflazio-tasa (KPI), Espainia, 2024ko urria: % 2,93. Iturria: INE.")

    def test_inflazio_metatua(self):
        emaitza = self.galdetu(
            "SELECT a.lurraldea, a.aldia AS hasiera_aldia, b.aldia AS amaiera_aldia, "
            "ROUND((b.balioa / a.balioa - 1) * 100, 2) AS inflazio_metatua_pct, a.iturria "
            "FROM rag_datuak a JOIN rag_datuak b ON b.adierazlea = a.adierazlea AND b.lurraldea = a.lurraldea "
            "WHERE a.adierazlea = 'KPI indizea' AND a.aldia = '2023-10' AND b.aldia = '2024-11'"
        )
        self.assertEqual(
            emaitza.erantzuna, "Espainia, 2023ko urria – 2024ko azaroa: inflazio metatua: % 3. Iturria: INE."
        )

    def test_errenkada_gutxi_kodeak_idazten_ditu(self):
        emaitza = self.galdetu(
            f"SELECT {ZUTABEAK}, urte_arteko_aldaketa_pct FROM rag_datuak WHERE adierazlea = 'KPI indizea' ORDER BY aldia"
        )
        self.assertEqual(
            emaitza.erantzuna,
            "KPI indizea, Espainia: 2023ko urria: 100 indizea; "
            "2024ko urria: 102,93 indizea (urte arteko aldaketa: % 2,93); 2024ko azaroa: 103 indizea. Iturria: INE.",
        )

    def test_serie_luzeak_kodeak_laburtzen_ditu(self):
        with patch.object(rag, "KODEAREN_ERRENKADAK", 2):
            emaitza = self.galdetu(f"SELECT {ZUTABEAK} FROM rag_datuak WHERE adierazlea = 'KPI indizea' ORDER BY aldia")
        self.assertEqual(
            emaitza.erantzuna,
            "KPI indizea, Espainia: lehena, 100 indizea (2023ko urria); azkena, 103 indizea (2024ko azaroa); "
            "txikiena, 100 indizea (2023ko urria); handiena, 103 indizea (2024ko azaroa). "
            "Serie osoa ikusteko, erabili Esploratzailea. Iturria: INE.",
        )
        self.assertEqual(len(emaitza.errenkadak), 3)

    def test_aldi_bakarreko_zerrenda_osorik_idazten_da(self):
        for izena in ("Euskadi", "Galizia", "Madril"):
            BalioaFactory(
                adierazlea=Adierazlea.objects.get(kodea="kpi"), lurraldea=LurraldeaFactory(izena=izena),
                aldia="2024-11", balioa=101,
            )
        with patch.object(rag, "KODEAREN_ERRENKADAK", 2):
            emaitza = self.galdetu(f"SELECT {ZUTABEAK} FROM rag_datuak WHERE aldia = '2024-11' AND balioa > 100")
        for izena in ("Espainia", "Euskadi", "Galizia", "Madril"):
            self.assertIn(izena, emaitza.erantzuna)

    def test_bi_aldiren_arteko_aldaketak_izen_finkoa_du(self):
        """LLMak nahi duen izena jartzen dio zutabeari: erantzunean ez da ikusten."""
        aldia = {"lurraldea": "Irlanda", "aldia_inicio": "2014", "aldia_amaitu": "2024", "hazi_pct": 180.56}
        self.assertEqual(
            rag._idatzi([aldia], "... WHERE a.adierazlea = 'BPG'"), "Irlanda, 2014 – 2024: BPG aldaketa: % 180,56."
        )
        self.assertIn("inflazio metatua: % 180,56", rag._idatzi([aldia], "... WHERE a.adierazlea = 'KPI indizea'"))

    def test_bistan_ez_dagoena_llmari_deitu_gabe(self):
        with patch.object(rag, "sortu_llm") as sortu_llm:
            for galdera in ("¿Cuál es la deuda pública de Italia?", "emakumeen langabezia-tasa"):
                self.assertEqual(rag.galdetu(galdera).erantzuna, rag.DATURIK_EZ)
        sortu_llm.assert_not_called()

    def test_huts_egindako_sqla_behin_zuzentzen_da(self):
        ona = f"SELECT {ZUTABEAK} FROM rag_datuak WHERE adierazlea = 'KPI indizea' AND aldia = '2024-11'"
        txarrak = (
            "SELECT zutabea FROM rag_datuak",
            "SELECT 1; SELECT 2",
            "SELECT b.balioa / a.balioa FROM rag_datuak a JOIN rag_datuak b WHERE a.adierazlea = 'Inflazio-tasa (KPI)'",
        )
        for txarra in txarrak:
            with self.subTest(txarra=txarra), patch.object(rag, "_sortu_sql", side_effect=[txarra, ona]) as sortu_sql:
                emaitza = rag.galdetu("Galdera?", rag.LlmSimulatua())
                self.assertEqual(emaitza.sql, ona)
                self.assertIn(txarra, sortu_sql.call_args.args[0])

    def test_sqlak_galderako_izenak_izan_behar_ditu(self):
        prestatua = "'Langabezia-tasa' 'Espainia' 2024\nIragazkia: maiztasuna = 'urtekoa'"
        osoa = "adierazlea = 'Langabezia-tasa' AND lurraldea = 'Espainia' AND aldia >= '2024' AND maiztasuna = 'urtekoa'"
        rag._egiaztatu_izenak(osoa, prestatua)
        for hitza in ("Langabezia-tasa", "Espainia", "2024", "maiztasuna = 'urtekoa'"):
            with self.subTest(hitza=hitza), self.assertRaisesMessage(ValueError, hitza):
                rag._egiaztatu_izenak(osoa.replace(hitza, ""), prestatua)

    def test_daturik_ez(self):
        hutsik = f"SELECT {ZUTABEAK} FROM rag_datuak WHERE lurraldea = 'Atlantis'"
        batezbestekoa = "SELECT AVG(balioa) AS batez_bestekoa FROM rag_datuak WHERE lurraldea = 'Atlantis'"
        for sql in (hutsik, batezbestekoa, "EZ_DAGO"):
            with self.subTest(sql=sql):
                self.assertEqual(self.galdetu(sql).erantzuna, rag.DATURIK_EZ)

    def test_errenkada_gehiegi_ez_doaz_llmara(self):
        with patch.object(rag, "GEHIENEZKO_ERRENKADAK", 2):
            emaitza = self.galdetu(f"SELECT {ZUTABEAK} FROM rag_datuak")
        self.assertTrue(emaitza.erantzuna.startswith(rag.ERRENKADA_GEHIEGI))

    def test_idazketak_eta_kontsulta_anitzak_baztertzen_dira(self):
        for sql in (
            "DELETE FROM datuak_balioa",
            "SELECT 1; DELETE FROM datuak_balioa",
            "WITH x AS (SELECT 1) DELETE FROM datuak_balioa",
            "SELECT * FROM ez_dago",
        ):
            with self.subTest(sql=sql), self.assertRaises(rag.RagErrorea) as testuingurua:
                self.galdetu(sql)
            self.assertEqual(testuingurua.exception.sql, sql)
        self.assertEqual(Adierazlea.objects.get(kodea="kpi").balioak.count(), 3)

    def test_llmak_testuingurua_jasotzen_du(self):
        promptak = []

        class LlmEntzulea(rag.LlmSimulatua):
            def complete(self, prompt, formatted=False, **kwargs):
                promptak.append(prompt)
                return super().complete(prompt, formatted, **kwargs)

        rag.galdetu("Zein da inflazioa?", LlmEntzulea(sql="EZ_DAGO"))
        for testua in ("mysql", "urte_arteko_aldaketa_pct", "'2022-05'", "Zein da inflazioa?"):
            self.assertIn(testua, promptak[0])


class TxatEndpointaTest(TxatTestCase):
    def setUp(self):
        super().setUp()
        self.ikaslea = IkasleaFactory()
        self.client = APIClient()
        self.client.force_authenticate(self.ikaslea)

    def bidali(self, galdera="Zein da Euskadiko langabezia-tasa?"):
        return self.client.post(reverse("api:txat"), {"galdera": galdera}, format="json")

    def test_tokenik_gabe_401(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.bidali().status_code, 401)

    def test_mock_moduan_erantzun_eta_erregistratzen_du(self):
        euskadi = LurraldeaFactory(izena="Euskadi")
        langabezia = self.adierazlea("langabezia_tasa", {}, Maiztasuna.URTEKOA, Mota.TASA)
        BalioaFactory(adierazlea=langabezia, lurraldea=euskadi, aldia="2025", balioa=7.3)
        erantzuna = self.bidali()
        self.assertEqual(erantzuna.status_code, 200)
        self.assertEqual(erantzuna.data, {"erantzuna": "Langabezia-tasa, Euskadi, 2025: % 7,3. Iturria: INE."})
        kontsulta = TxatKontsulta.objects.get()
        self.assertEqual(kontsulta.erabiltzailea, self.ikaslea)
        self.assertEqual(kontsulta.galdera, "Zein da Euskadiko langabezia-tasa?")
        self.assertIn("SELECT", kontsulta.sql_kodea)
        self.assertIn("7.3", kontsulta.emaitza)
        self.assertIsNotNone(kontsulta.erantzun_denbora)

    def test_errorearen_xehetasunak_ez_dira_itzultzen(self):
        llm = rag.LlmSimulatua(sql="SELECT sekretua FROM rag_datuak")
        with patch.object(rag, "sortu_llm", return_value=llm), self.assertLogs("datuak.zerbitzuak.txat", "ERROR"):
            erantzuna = self.bidali()
        self.assertEqual(erantzuna.status_code, 503)
        self.assertNotIn("sekretua", str(erantzuna.data))
        self.assertEqual(TxatKontsulta.objects.get().sql_kodea, "SELECT sekretua FROM rag_datuak")

    def test_galdera_hutsa_edo_luzeegia_400(self):
        for galdera in ("", "a" * (GALDERAREN_LUZERA + 1)):
            self.assertEqual(self.bidali(galdera).status_code, 400)
        self.assertFalse(TxatKontsulta.objects.exists())

    def test_eguneko_muga(self):
        TxatKontsultaFactory.create_batch(5, erabiltzailea=self.ikaslea)
        with patch.object(rag, "galdetu") as galdetu:
            self.assertEqual(self.bidali().status_code, 429)
        galdetu.assert_not_called()

    def test_eguneko_muga_ezarpenetan_aldatzen_da(self):
        Ezarpenak(txat_eguneko_muga=1).save()
        self.assertEqual([self.bidali().status_code for _ in range(2)], [200, 429])

    def test_atzoko_galderek_ez_dute_kontatzen(self):
        TxatKontsultaFactory.create_batch(5, erabiltzailea=self.ikaslea)
        TxatKontsulta.objects.update(data=timezone.now() - timedelta(days=1))
        self.assertEqual(self.bidali().status_code, 200)

    def test_administratzaileak_ez_du_mugarik(self):
        administratzailea = AdministratzaileaFactory()
        TxatKontsultaFactory.create_batch(5, erabiltzailea=administratzailea)
        self.client.force_authenticate(administratzailea)
        self.assertEqual(self.bidali().status_code, 200)


class AldiaTestuzTest(SimpleTestCase):
    def test_aldiak_euskaraz(self):
        for aldia, testua in {
            "2024": "2024",
            "2024-10": "2024ko urria",
            "2021-03": "2021eko martxoa",
            "2025-Q4": "2025eko 4. hiruhilekoa",
            "2010-01": "2010eko urtarrila",
            "2020-12": "2020ko abendua",
        }.items():
            self.assertEqual(aldia_testuz(aldia), testua)


class GalderaPrestatuTest(TestCase):
    fixtures = ["hasierako_katalogoa"]

    def test_hilabeteak_hiru_hizkuntzatan(self):
        for galdera, espero in {
            "prezioak 2022ko urrian?": "prezioak 2022ko urrian (2022-10)?",
            "2020ko urtarriletik 2025eko abendura": "2020ko urtarriletik (2020-01) 2025eko abendura (2025-12)",
            "en octubre de 2022?": "en octubre de 2022 (2022-10)?",
            "in May 2023": "in May 2023 (2023-05)",
            "2024an": "2024an",
        }.items():
            self.assertEqual(prestatu(galdera).splitlines()[0], espero)

    def test_izenak_hiru_hizkuntzatan(self):
        for galdera, espero in {
            "Kataluniako langabezia-tasa": "'Katalunia' 'Langabezia-tasa'",
            "la tasa de paro de Cataluña": "la 'Langabezia-tasa' de 'Katalunia'",
            "paro juvenil en Navarra": "'Gazteen langabezia-tasa' en 'Nafarroa'",
            "Germany's GDP per capita": "'Alemania' 'BPG biztanleko'",
            "Herbehereetako BPG": "'Herbehereak' 'BPG'",
            "EBko biztanleria": "'EB27' 'Biztanleria'",
            "unemployment in the Basque Country": "'Langabezia-tasa' in the 'Euskadi'",
            "PIB de Castilla y León y del País Vasco": "'BPG' de 'Gaztela eta Leon' y del 'Euskadi'",
        }.items():
            self.assertEqual(prestatu(galdera).splitlines()[0], espero)

    def test_lurralde_motak(self):
        for galdera, mota in {
            "EBko zein herrialdek du...?": "herrialdea",
            "¿Qué país de la UE tiene...?": "herrialdea",
            "Which EU country has...?": "herrialdea",
            "Zein erkidegotan...?": "erkidegoa",
            "las tres comunidades autónomas": "erkidegoa",
            "Which autonomous community...?": "erkidegoa",
        }.items():
            with self.subTest(galdera=galdera):
                prestatua = prestatu(galdera)
                self.assertIn(f"lurralde_mota = '{mota}'", prestatua)
                self.assertNotIn("EB27", prestatua)

    def test_katalogoko_lurralde_guztiak_ezagutzen_dira(self):
        kodeak = set()
        for lurraldea in Lurraldea.objects.all():
            with self.subTest(lurraldea=lurraldea.izena):
                self.assertEqual(prestatu(lurraldea.izena).splitlines()[0], f"'{lurraldea.izena}'")
            kodeak.add(lurraldea.kodea)
        self.assertEqual(kodeak, set(LURRALDEAK))

    def test_inflaziorako_kpi_edo_kpih(self):
        for galdera, bikoteak in {
            "Espainiako inflazioa": "('Inflazio-tasa (KPI)', 'Espainia')",
            "inflación de España y Alemania": "('Inflazio-tasa (KPIH)', 'Alemania'), ('Inflazio-tasa (KPIH)', 'Espainia')",
            "Euskadi eta EB27 inflazioa": "('Inflazio-tasa (KPIH)', 'EB27'), ('Inflazio-tasa (KPI)', 'Euskadi')",
        }.items():
            self.assertIn(f"IN ({bikoteak})", prestatu(galdera))

    def test_oharrak(self):
        for galdera, oharra in {
            "¿Cómo ha evolucionado el paro en Galicia desde 2015?": "maiztasuna = 'urtekoa'",
            "Zein erkidegotan izan zen inflazioa handiena 2024an?": "adierazlea = 'Inflazio-tasa (KPI)'",
            "Which EU country had the highest inflation in 2024?": "adierazlea = 'Inflazio-tasa (KPIH)'",
            "¿Cuánto creció la población de Irlanda en 2024?": "urte_arteko_aldaketa_pct",
        }.items():
            self.assertIn(oharra, prestatu(galdera))
        hiruhilekoa = prestatu("Euskadiko langabezia-tasa 2024ko laugarren hiruhilekoan")
        self.assertIn("maiztasuna = 'hiruhilekoa'", hiruhilekoa)
        self.assertIn("bi aldiren artean", prestatu("Zenbat hazi zen Italiako biztanleria 2020tik 2025era?"))
        self.assertIn("maiztasuna = 'urtekoa'", prestatu("¿En qué año fue más alto el paro en Andalucía?"))

    def test_inflazio_metatuak_indizea_erabiltzen_du(self):
        prestatua = prestatu("¿Cuál fue la inflación acumulada en España desde enero de 2021 hasta mayo de 2024?")
        self.assertIn("'KPI indizea' erabili", prestatua)
        self.assertNotIn("Inflazio-tasa (", prestatua)
        self.assertIn("EZ_DAGO", prestatu("Alemaniako inflazio metatua 2020tik"))
        self.assertIn("'KPI indizea' erabili", prestatu("¿Cuánto subieron los precios en España entre 2020 y 2025?"))
        self.assertNotIn("KPI", prestatu("¿Cuánto subió el precio de la vivienda en España entre 2020 y 2025?"))

    def test_sailkapenak(self):
        self.assertIn("LIMIT 1", prestatu("2022ko zein hilabetetan izan zen Espainiako inflazioa handiena?"))
        self.assertNotIn("LIMIT 1", prestatu("Zein hiru erkidegok dute BPG handiena?"))
        self.assertIn("MAX(aldia)", prestatu("¿Qué tres países de la UE tienen más población?"))

    def test_eb_multzoa_eta_batezbestekoa(self):
        self.assertNotIn("EB27", prestatu("Zein herrialdek zuen BPG biztanleko handiena EBn 2023an?"))
        self.assertIn("EB27", prestatu("¿Qué países superan la media de la UE en paro en 2024?"))

    def test_herritarren_izenak(self):
        for galdera, espero in {
            "Basque GDP": "'Euskadi' 'BPG'",
            "PIB alemán": "'BPG' 'Alemania'",
            "la población catalana": "la 'Biztanleria' 'Katalunia'",
            "French population": "'Frantzia' 'Biztanleria'",
        }.items():
            self.assertEqual(prestatu(galdera).splitlines()[0], espero)

    def test_aldirik_gabe_azken_datua(self):
        self.assertIn("LIMIT 1", prestatu("¿Cuál es la tasa de paro de Navarra?"))
        for galdera in ("Nafarroako langabezia-tasaren bilakaera", "Compare unemployment in Spain and France",
                        "el paro en Navarra en los últimos años", "Nola aldatu da langabezia Nafarroan?"):
            with self.subTest(galdera=galdera):
                self.assertNotIn("LIMIT", prestatu(galdera))

    def test_sinonimoak(self):
        for galdera, espero in {
            "¿Cuántos habitantes tiene Aragón?": "'Biztanleria'",
            "Zenbat biztanle ditu Errioxak?": "'Biztanleria'",
            "Is Spain richer than Italy?": "'BPG biztanleko'",
            "¿Qué comunidad tiene más paro?": "lurralde_mota = 'erkidegoa'",
            "¿Qué comunidades tienen menos paro?": "lurralde_mota = 'erkidegoa'",
        }.items():
            with self.subTest(galdera=galdera):
                self.assertIn(espero, prestatu(galdera).splitlines()[0])
        self.assertNotIn("lurralde_mota", prestatu("el paro en la Comunidad Valenciana"))

    def test_metatua_urteekin_bakarrik(self):
        for galdera, aldiak in {
            "¿Cuánto ha subido el IPC en Aragón de 2020 a 2024?": ("a.aldia = '2020-01'", "aldia <= '2024-12'"),
            "Zenbat igo da bizitzaren kostua Galizian 2015etik?": ("a.aldia = '2015-01'", "MAX(aldia)"),
        }.items():
            with self.subTest(galdera=galdera):
                for zatia in ("'KPI indizea' erabili", *aldiak):
                    self.assertIn(zatia, prestatu(galdera))

    def test_maiztasuna_kodeak_erabakitzen_du(self):
        for galdera, maiztasuna in {
            "Frantziako batez besteko inflazioa 2021 eta 2024 artean": "urtekoa",
            "la inflación en España en los últimos 10 años": "urtekoa",
            "Monthly inflation in Germany in 2023": "hilekoa",
            "Paro trimestral en Madrid desde 2020": "hiruhilekoa",
        }.items():
            with self.subTest(galdera=galdera):
                self.assertIn(f"Iragazkia: maiztasuna = '{maiztasuna}'", prestatu(galdera))

    def test_urtea_kodeak_erabakitzen_du(self):
        self.assertIn("Aldia: aldia = '2021'", prestatu("inflacion españa 2021"))
        self.assertNotIn("Aldia: aldia =", prestatu("el PIB de España desde 2010"))
        # Adierazle bakoitzak bere azken urtea du
        self.assertIn(
            "MAX(aldia) FROM rag_datuak WHERE adierazlea = 'BPG'", prestatu("Which has a higher GDP, Denmark or Ireland?")
        )

    def test_lurraldeak_alderatzean_zerrenda_osoa(self):
        for galdera, zerrenda in {
            "Gazteen langabezia EBko batezbestekoaren gainetik dago Italian 2024an?": "IN ('EB27', 'Italia')",
            "el PIB de Euskadi y la media de la UE en 2023": "IN ('EB27', 'Euskadi')",
            "¿Cuántos habitantes más tiene Madrid que Euskadi?": "IN ('Euskadi', 'Madril')",
        }.items():
            with self.subTest(galdera=galdera):
                self.assertIn(zerrenda, prestatu(galdera))

    def test_galdera_moten_oharrak(self):
        for galdera, oharra in {
            "Galiziako biztanleria azken 5 urteetan": "LIMIT 5",
            "¿En qué años bajó el PIB de España?": "urte_arteko_aldaketa_pct < 0",
            "Espainiako langabezia eta inflazioa 2023an": "kontsulta bakar batean",
            "la tasa de paro media de España entre 2015 y 2019": "AVG(balioa)",
        }.items():
            with self.subTest(galdera=galdera):
                self.assertIn(oharra, prestatu(galdera))

    def test_ez_dago_eta_adierazle_ezagunak(self):
        for galdera in ("paro de las mujeres", "Italiako zor publikoa", "precio de la vivienda", "housing prices"):
            self.assertTrue(ez_dago(galdera), galdera)
        for galdera in ("el paro en Francia", "Madrilgo biztanleria"):
            self.assertFalse(ez_dago(galdera), galdera)
        self.assertTrue(adierazlea_ezaguna(prestatu("¿Cuánto ha crecido el PIB de Cataluña?")))
        self.assertFalse(adierazlea_ezaguna(prestatu("¿Quién es el presidente?")))
