"""Hasierako katalogoaren (fixture) testak."""
from django.core.management import call_command
from django.test import TestCase

from datuak.models import Adierazlea, Iturria, Kontzeptua, Lurraldea


class HasierakoKatalogoaTest(TestCase):
    fixtures = ["hasierako_katalogoa"]

    def test_errenkada_guztiek_ereduaren_arauak_betetzen_dituzte(self):
        for eredua in (Iturria, Kontzeptua, Lurraldea, Adierazlea):
            for errenkada in eredua.objects.all():
                with self.subTest(errenkada=errenkada):
                    errenkada.full_clean()

    def test_lurraldeak_eb27_herrialdeak_eta_erkidegoak_dira(self):
        kopuruak = {maila: Lurraldea.objects.filter(maila=maila).count() for maila in Lurraldea.Maila.values}
        self.assertEqual(kopuruak, {"eb": 1, "herrialdea": 27, "erkidegoa": 17})

    def test_eurostateko_sei_adierazleek_dataseta_eta_iragazkiak_dituzte(self):
        adierazleak = Adierazlea.objects.filter(iturria__kodea="eurostat")
        self.assertEqual(adierazleak.count(), 6)
        for adierazlea in adierazleak:
            with self.subTest(adierazlea=adierazlea):
                self.assertTrue(adierazlea.dataset_kodea)
                self.assertTrue(adierazlea.iragazkiak)

    def test_berriro_kargatzeak_ez_du_ezer_bikoizten(self):
        call_command("loaddata", "hasierako_katalogoa", verbosity=0)
        self.assertEqual(Lurraldea.objects.count(), 45)
