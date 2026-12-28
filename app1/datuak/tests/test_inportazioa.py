"""Inportazio-zerbitzuaren eta komandoaren testak: sarerik gabe, iturri faltsuekin."""
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from datuak.iturriak.datu_iturria import BalioLerroa, DatuIturria, IturriErrorea
from datuak.models import AdierazleJatorria, Balioa, Inportazioa
from datuak.zerbitzuak.inportazioa import inportatu, inportatu_guztiak, karga_osoaren_zain

from .factories import AdierazleaFactory, BalioaFactory, IturriaFactory, LurraldeaFactory

INKREMENTALA = Inportazioa.Modua.INKREMENTALA
OSOA = Inportazioa.Modua.OSOA


class IturriFaltsua(DatuIturria):
    """Adierazle bakoitzaren lerro finkoak itzultzen ditu; lerrorik ez badago, huts egiten du."""

    def __init__(self, lerroak):
        self.lerroak = lerroak  # {adierazlearen kodea: [(lurraldea, aldia, balioa)]}
        self.eskaerak = []

    def lortu_balioak(self, adierazlea, lurraldeak, hasiera_urtea):
        self.eskaerak.append((adierazlea.kodea, hasiera_urtea))
        if adierazlea.kodea not in self.lerroak:
            raise IturriErrorea("Deskargak huts egin du.")
        return [
            BalioLerroa(lurraldea, aldia, Decimal(balioa))
            for lurraldea, aldia, balioa in self.lerroak[adierazlea.kodea]
        ]


class InportazioTestOinarria(TestCase):
    """Bi iturri: Eurostat (BPG, biztanleria eta BPG biztanleko) eta INE (BJA)."""

    def setUp(self):
        self.euskadi = LurraldeaFactory(kodea="ES21")
        self.eurostat = IturriaFactory(kodea="eurostat", izena="Eurostat")
        self.ine = IturriaFactory(kodea="ine", izena="INE")
        self.bpg = AdierazleaFactory(kodea="bpg", iturria=self.eurostat)
        self.biztanleria = AdierazleaFactory(kodea="biztanleria", iturria=self.eurostat)
        self.bja = AdierazleaFactory(kodea="bja", iturria=self.ine)
        self.kalkulatua = AdierazleaFactory(
            kodea="bpg_biztanleko", iturria=self.eurostat, kalkulua="bpg_biztanleko"
        )
        for jatorria in (self.bpg, self.biztanleria):
            AdierazleJatorria.objects.create(kalkulatua=self.kalkulatua, jatorria=jatorria)
        self.eurostat_faltsua = IturriFaltsua(
            {"bpg": [("ES21", "2024", "90000")], "biztanleria": [("ES21", "2024", "2250000")]}
        )
        self.ine_faltsua = IturriFaltsua({"bja": [("ES21", "2024-Q1", "7.5")]})
        self.adaptatzaileak = {"eurostat": self.eurostat_faltsua, "ine": self.ine_faltsua}

    def balioa(self, adierazlea):
        return Balioa.objects.get(adierazlea=adierazlea).balioa


class InportatuTest(InportazioTestOinarria):
    def test_karga_osoak_balioak_eta_kalkulatuak_gordetzen_ditu(self):
        inportazioa = inportatu(self.eurostat, self.eurostat_faltsua, OSOA)

        self.assertEqual(self.balioa(self.bpg), Decimal(90000))
        self.assertEqual(self.balioa(self.kalkulatua), Decimal(40000))
        self.assertEqual(
            (inportazioa.modua, inportazioa.egoera, inportazioa.errenkada_kopurua),
            (OSOA, Inportazioa.Egoera.ONDO, 3),
        )

    def test_bi_aldiz_exekutatuta_ez_du_bikoizten_eta_balio_berrikusiak_eguneratzen_ditu(self):
        inportatu(self.eurostat, self.eurostat_faltsua, OSOA)
        self.eurostat_faltsua.lerroak["bpg"] = [("ES21", "2024", "99000")]
        inportatu(self.eurostat, self.eurostat_faltsua, OSOA)

        self.assertEqual(Balioa.objects.count(), 3)
        self.assertEqual(self.balioa(self.bpg), Decimal(99000))
        self.assertEqual(self.balioa(self.kalkulatua), Decimal(44000))
        self.assertEqual(Inportazioa.objects.count(), 2)

    def test_iturrian_agertzen_ez_diren_balioak_ez_dira_ezabatzen(self):
        BalioaFactory(adierazlea=self.bpg, lurraldea=self.euskadi, aldia="1990")
        inportatu(self.eurostat, self.eurostat_faltsua, OSOA)
        self.assertTrue(Balioa.objects.filter(adierazlea=self.bpg, aldia="1990").exists())

    def test_hasiera_urtea_moduaren_araberakoa_da(self):
        BalioaFactory(adierazlea=self.bja, lurraldea=self.euskadi, aldia="2024-Q1")
        inportatu(self.ine, self.ine_faltsua, OSOA)
        inportatu(self.ine, self.ine_faltsua, INKREMENTALA)
        aurten = timezone.localdate().year
        self.assertEqual(self.ine_faltsua.eskaerak, [("bja", aurten - 20), ("bja", aurten - 3)])

    def test_kalkuluak_huts_egiten_badu_deskargatutakoak_ere_atzera_botatzen_dira(self):
        self.kalkulatua.kalkulua = "ez_dago"
        self.kalkulatua.save()
        with self.assertLogs("datuak.zerbitzuak.inportazioa", "ERROR"):
            inportazioa = inportatu(self.eurostat, self.eurostat_faltsua, OSOA)
        self.assertEqual(inportazioa.egoera, Inportazioa.Egoera.ERROREA)
        self.assertFalse(Balioa.objects.exists())


class InkrementalaTest(InportazioTestOinarria):
    def test_baliorik_gabeko_adierazleak_ez_ditu_deskargatzen(self):
        BalioaFactory(adierazlea=self.bpg, lurraldea=self.euskadi, aldia="2024")
        inportatu(self.eurostat, self.eurostat_faltsua, INKREMENTALA)

        self.assertEqual([kodea for kodea, _ in self.eurostat_faltsua.eskaerak], ["bpg"])
        self.assertCountEqual(karga_osoaren_zain(), [self.biztanleria, self.bja])

    def test_balioa_hutsik_badago_ez_du_ezer_egiten(self):
        self.assertEqual(inportatu_guztiak(INKREMENTALA, self.adaptatzaileak), [])
        self.assertFalse(Inportazioa.objects.exists())


class InportatuGuztiakTest(InportazioTestOinarria):
    def test_iturri_batek_huts_egiten_badu_bestea_gordetzen_da_eta_lehengo_datuak_mantentzen_dira(self):
        BalioaFactory(adierazlea=self.bpg, lurraldea=self.euskadi, aldia="2024", balioa=Decimal(1))
        del self.eurostat_faltsua.lerroak["biztanleria"]  # bigarren deskargak huts egiten du
        with self.assertLogs("datuak.zerbitzuak.inportazioa", "ERROR"):
            inportazioak = inportatu_guztiak(OSOA, self.adaptatzaileak)

        self.assertEqual(
            {inportazioa.iturria.kodea: inportazioa.egoera for inportazioa in inportazioak},
            {"eurostat": Inportazioa.Egoera.ERROREA, "ine": Inportazioa.Egoera.ONDO},
        )
        self.assertEqual(self.balioa(self.bpg), Decimal(1))
        self.assertEqual(self.balioa(self.bja), Decimal("7.5"))


class EguneratuDatuakKomandoaTest(InportazioTestOinarria):
    def setUp(self):
        super().setUp()
        adabakia = patch("datuak.zerbitzuak.inportazioa.ADAPTATZAILEAK", self.adaptatzaileak)
        adabakia.start()
        self.addCleanup(adabakia.stop)
        self.irteera, self.abisuak = StringIO(), StringIO()

    def exekutatu(self, *argumentuak):
        call_command("eguneratu_datuak", *argumentuak, stdout=self.irteera, stderr=self.abisuak)

    def test_osoa_eta_gero_inkrementala(self):
        self.exekutatu("--osoa")
        self.exekutatu()
        self.assertEqual(Inportazioa.objects.filter(modua=OSOA).count(), 2)
        self.assertEqual(Inportazioa.objects.filter(modua=INKREMENTALA).count(), 2)
        self.assertIn("Eurostat: Ondo (3 errenkada)", self.irteera.getvalue())
        self.assertEqual(self.abisuak.getvalue(), "")

    def test_baliorik_gabe_inkrementalak_karga_osoa_eskatzen_du(self):
        with self.assertRaisesMessage(CommandError, "--osoa"):
            self.exekutatu()
        self.assertIn("bpg: baliorik gabe", self.abisuak.getvalue())

    def test_iturri_batek_huts_egiten_badu_errore_kodearekin_amaitzen_da(self):
        self.ine_faltsua.lerroak = {}
        with self.assertLogs("datuak.zerbitzuak.inportazioa", "ERROR"), self.assertRaises(CommandError):
            self.exekutatu("--osoa")
        self.assertIn("INE: Errorea", self.irteera.getvalue())
        self.assertEqual(self.balioa(self.bpg), Decimal(90000))
