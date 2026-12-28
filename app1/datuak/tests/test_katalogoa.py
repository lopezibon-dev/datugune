"""Hasierako katalogoaren (fixture) testak."""
from django.core.management import call_command
from django.test import TestCase

from datuak.iturriak.ine import NUTS_KODEAK
from datuak.models import AdierazleJatorria, Adierazlea, Iturria, Kontzeptua, Lurraldea
from datuak.zerbitzuak.kalkuluak import KALKULUAK


class HasierakoKatalogoaTest(TestCase):
    fixtures = ["hasierako_katalogoa"]

    def test_errenkada_guztiek_ereduaren_arauak_betetzen_dituzte(self):
        for eredua in (Iturria, Kontzeptua, Lurraldea, Adierazlea, AdierazleJatorria):
            for errenkada in eredua.objects.all():
                with self.subTest(errenkada=errenkada):
                    errenkada.full_clean()

    def test_lurraldeak_eb27_herrialdeak_eta_erkidegoak_dira(self):
        kopuruak = {maila: Lurraldea.objects.filter(maila=maila).count() for maila in Lurraldea.Maila.values}
        self.assertEqual(kopuruak, {"eb": 1, "herrialdea": 27, "erkidegoa": 17})

    def test_deskargatutako_adierazleek_dataseta_eta_iragazkiak_dituzte(self):
        deskargatuak = Adierazlea.objects.filter(kalkulua__isnull=True)
        kopuruak = {kodea: deskargatuak.filter(iturria__kodea=kodea).count() for kodea in ("eurostat", "ine")}
        self.assertEqual(kopuruak, {"eurostat": 6, "ine": 2})
        for adierazlea in deskargatuak:
            with self.subTest(adierazlea=adierazlea):
                self.assertTrue(adierazlea.dataset_kodea)
                self.assertTrue(adierazlea.iragazkiak)

    def test_kalkulatuek_beren_funtzioa_eta_jatorriak_dituzte(self):
        jatorriak = {
            kalkulatua.kodea: {lotura.jatorria.kodea for lotura in kalkulatua.jatorriak.all()}
            for kalkulatua in Adierazlea.objects.filter(kalkulua__in=KALKULUAK)
        }
        self.assertEqual(
            jatorriak,
            {
                "bpg_biztanleko": {"bpg", "biztanleria"},
                "langabezia_tasa_bja_urtekoa": {"langabezia_tasa_bja"},
            },
        )

    def test_ineren_erkidego_kodeak_katalogoko_erkidegoak_dira(self):
        erkidegoak = Lurraldea.objects.filter(maila=Lurraldea.Maila.ERKIDEGOA).values_list("kodea", flat=True)
        self.assertCountEqual(NUTS_KODEAK.values(), erkidegoak)

    def test_berriro_kargatzeak_ez_du_ezer_bikoizten(self):
        call_command("loaddata", "hasierako_katalogoa", verbosity=0)
        self.assertEqual(Lurraldea.objects.count(), 45)
