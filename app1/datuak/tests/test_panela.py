"""Kontrol-panelaren testak: sarbidea, inportazio-botoiak, Proba-txat eta azken kontsultak. Sarerik eta Groq-ik gabe."""
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse

from datuak.models import Balioa, Inportazioa, TxatKontsulta
from datuak.zerbitzuak import inportazioa, rag
from datuak.zerbitzuak.txat import GALDERAREN_LUZERA

from .factories import (
    AdierazleaFactory,
    AdministratzaileaFactory,
    BalioaFactory,
    IkasleaFactory,
    InportazioaFactory,
    IturriaFactory,
    LurraldeaFactory,
    TxatKontsultaFactory,
)
from .test_inportazioa import IturriFaltsua

PANELA = reverse("kontrol-panela")
INPORTATU = reverse("kontrol-panela-inportatu")
INKREMENTALA, OSOA = Inportazioa.Modua.INKREMENTALA, Inportazioa.Modua.OSOA


class SarbideaTest(TestCase):
    def test_administratzailea_ez_dena_saio_hasierara_doa(self):
        for erabiltzailea in (None, IkasleaFactory()):
            if erabiltzailea:
                self.client.force_login(erabiltzailea)
            with self.subTest(erabiltzailea=erabiltzailea):
                self.assertRedirects(self.client.get(PANELA), f"{reverse('admin:login')}?next={PANELA}")
                self.assertRedirects(
                    self.client.post(INPORTATU, {"modua": OSOA}), f"{reverse('admin:login')}?next={INPORTATU}"
                )
        self.assertFalse(Inportazioa.objects.exists())


@override_settings(RAG_MODO="mock")
class PanelaTestOinarria(TestCase):
    def setUp(self):
        self.administratzailea = AdministratzaileaFactory()
        self.client.force_login(self.administratzailea)


class PanelaTest(PanelaTestOinarria):
    def test_hutsik_dagoela_eguneratu_orain_desaktibatuta_dago(self):
        erantzuna = self.client.get(PANELA)
        self.assertContains(erantzuna, '<button class="nagusia" disabled>Eguneratu orain</button>', html=True)
        self.assertContains(erantzuna, "Oraindik ez dago kontsultarik.")

    def test_iturri_bakoitzaren_azken_inportazioa_erakusten_du(self):
        eurostat, ine = IturriaFactory(izena="Eurostat"), IturriaFactory(izena="INE")
        InportazioaFactory(iturria=eurostat, egoera=Inportazioa.Egoera.ERROREA)
        azkena = InportazioaFactory(iturria=eurostat, errenkada_kopurua=12345)
        erantzuna = self.client.get(PANELA)
        self.assertEqual(erantzuna.context["inportazioak"], [(eurostat, azkena), (ine, None)])
        self.assertContains(erantzuna, "12.345")
        self.assertContains(erantzuna, "Oraindik ez da inportatu.")

    def test_baliorik_gabeko_adierazleen_abisua(self):
        BalioaFactory(adierazlea__izena="Balioduna")
        AdierazleaFactory(izena="Berria")
        erantzuna = self.client.get(PANELA)
        self.assertContains(erantzuna, "<strong>Karga osoaren zain:</strong> Berria")
        self.assertContains(erantzuna, '<button class="nagusia">Eguneratu orain</button>', html=True)

    def test_azken_hamar_kontsultak_sqlarekin_eta_html_ihes_eginda(self):
        TxatKontsultaFactory.create_batch(10)
        azkena = TxatKontsultaFactory(galdera="<script>alert(1)</script>", sql_kodea="SELECT 'azkena'")
        erantzuna = self.client.get(PANELA)
        self.assertEqual(len(erantzuna.context["kontsultak"]), 10)
        self.assertEqual(erantzuna.context["kontsultak"][0], azkena)
        self.assertContains(erantzuna, "SELECT &#x27;azkena&#x27;")
        self.assertNotContains(erantzuna, "<script>alert(1)")

    def test_administrazioak_panelerako_esteka_du(self):
        self.assertContains(self.client.get(reverse("admin:index")), f'<a href="{PANELA}">Kontrol-panela</a>')


class InportatuTest(PanelaTestOinarria):
    def setUp(self):
        super().setUp()
        self.ine = IturriaFactory(kodea="ine", izena="INE")
        self.bja = AdierazleaFactory(kodea="bja", iturria=self.ine)
        self.euskadi = LurraldeaFactory(kodea="ES21")
        self.iturria = IturriFaltsua({"bja": [("ES21", "2024-Q1", "7.5")]})
        adabakia = patch.dict(inportazioa.ADAPTATZAILEAK, {"ine": self.iturria}, clear=True)
        adabakia.start()
        self.addCleanup(adabakia.stop)

    def inportatu(self, modua):
        return self.client.post(INPORTATU, {"modua": modua}, follow=True)

    def test_karga_osoa(self):
        erantzuna = self.inportatu(OSOA)
        self.assertRedirects(erantzuna, PANELA)
        self.assertContains(erantzuna, "INE: ondo (1 errenkada).")
        self.assertEqual(Inportazioa.objects.get().modua, OSOA)
        self.assertEqual(Balioa.objects.count(), 1)

    def test_eguneratu_orain_inkrementala_da(self):
        BalioaFactory(adierazlea=self.bja, lurraldea=self.euskadi, aldia="2024-Q1", balioa=5)
        self.inportatu(INKREMENTALA)
        self.assertEqual(Inportazioa.objects.get().modua, INKREMENTALA)
        self.assertEqual(float(Balioa.objects.get().balioa), 7.5)

    def test_inkrementalak_daturik_gabe_abisua_ematen_du(self):
        self.assertContains(self.inportatu(INKREMENTALA), "Ez da ezer inportatu")
        self.assertFalse(Inportazioa.objects.exists())

    def test_iturriak_huts_egitean_mezu_orokorra(self):
        self.iturria.lerroak = {}
        with self.assertLogs("datuak.zerbitzuak.inportazioa", "ERROR"):
            erantzuna = self.inportatu(OSOA)
        self.assertContains(erantzuna, "INE: inportazioak huts egin du.")
        self.assertNotContains(erantzuna, "Deskargak huts egin du.")

    def test_get_eskaerak_ez_du_inportatzen(self):
        with self.assertLogs("django.request", "WARNING"):
            self.assertEqual(self.client.get(INPORTATU).status_code, 405)


class ProbaTxatTest(PanelaTestOinarria):
    def galdetu(self, galdera="Zein da langabezia-tasa?"):
        return self.client.post(PANELA, {"galdera": galdera})

    def test_erantzuna_sqla_emaitza_eta_denbora(self):
        emaitza = rag.RagErantzuna("Euskadi: % 7,1.", "SELECT balioa FROM rag_datuak", [{"balioa": 7.1}])
        with patch.object(rag, "galdetu", return_value=emaitza):
            erantzuna = self.galdetu()
        kontsulta = TxatKontsulta.objects.get()
        self.assertEqual(kontsulta.erabiltzailea, self.administratzailea)
        self.assertEqual(
            erantzuna.context["proba"],
            {
                "erantzuna": "Euskadi: % 7,1.",
                "sql": "SELECT balioa FROM rag_datuak",
                "emaitza": "7.1",
                "denbora": kontsulta.erantzun_denbora,
            },
        )
        self.assertContains(erantzuna, "Euskadi: % 7,1.")

    def test_hutsegitean_sqla_bai_baina_errorearen_xehetasunik_ez(self):
        errorea = rag.RagErrorea("Barneko xehetasuna", "SELECT okerra")
        with patch.object(rag, "galdetu", side_effect=errorea), self.assertLogs("datuak.zerbitzuak.txat", "ERROR"):
            erantzuna = self.galdetu()
        self.assertContains(erantzuna, "Txatbotak ezin izan du galdera erantzun.")
        self.assertContains(erantzuna, "SELECT okerra")
        self.assertNotContains(erantzuna, "Barneko xehetasuna")

    def test_galdera_hutsa_edo_luzeegia_ez_da_txatbotera_iristen(self):
        with patch.object(rag, "galdetu") as galdetu:
            for galdera in ("", "a" * (GALDERAREN_LUZERA + 1)):
                with self.subTest(luzera=len(galdera)):
                    self.assertTrue(self.galdetu(galdera).context["formularioa"].errors)
        galdetu.assert_not_called()
