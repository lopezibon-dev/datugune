"""Datu-ereduaren arauen testak (docs/datu-eredua.md, «Arauak»)."""
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from datuak.models import AdierazleJatorria, Balioa

from .factories import AdierazleaFactory, BalioaFactory, LurraldeaFactory


class BalioaTest(TestCase):
    def test_ezin_da_balioa_errepikatu(self):
        balioa = BalioaFactory()
        with self.assertRaises(IntegrityError), transaction.atomic():
            BalioaFactory(adierazlea=balioa.adierazlea, lurraldea=balioa.lurraldea, aldia=balioa.aldia)
        self.assertEqual(Balioa.objects.count(), 1)

    def test_beste_aldi_bateko_balioa_onartzen_da(self):
        balioa = BalioaFactory(aldia="2024")
        BalioaFactory(adierazlea=balioa.adierazlea, lurraldea=balioa.lurraldea, aldia="2025")
        self.assertEqual(Balioa.objects.count(), 2)

    def test_datuak_dituen_adierazlea_edo_lurraldea_ezin_da_ezabatu(self):
        balioa = BalioaFactory()
        with self.assertRaises(ProtectedError):
            balioa.adierazlea.delete()
        with self.assertRaises(ProtectedError):
            balioa.lurraldea.delete()

    def test_daturik_gabeko_lurraldea_ezabatu_daiteke(self):
        lurraldea = LurraldeaFactory()
        lurraldea.delete()
        self.assertIsNone(lurraldea.pk)


class AdierazleJatorriaTest(TestCase):
    def setUp(self):
        self.deskargatua = AdierazleaFactory()
        self.kalkulatua = AdierazleaFactory(kalkulua="bpg_biztanleko")

    def test_kalkulatu_batek_jatorri_deskargatua_izan_dezake(self):
        AdierazleJatorria(kalkulatua=self.kalkulatua, jatorria=self.deskargatua).full_clean()

    def test_ezin_da_jatorria_errepikatu(self):
        AdierazleJatorria.objects.create(kalkulatua=self.kalkulatua, jatorria=self.deskargatua)
        with self.assertRaises(IntegrityError), transaction.atomic():
            AdierazleJatorria.objects.create(kalkulatua=self.kalkulatua, jatorria=self.deskargatua)

    def test_jatorria_ezin_da_beste_kalkulatu_bat_izan(self):
        beste_kalkulatua = AdierazleaFactory(kalkulua="urteko_batez_bestekoa")
        with self.assertRaises(ValidationError) as testuingurua:
            AdierazleJatorria(kalkulatua=self.kalkulatua, jatorria=beste_kalkulatua).full_clean()
        self.assertIn("jatorria", testuingurua.exception.message_dict)

    def test_deskargatutako_adierazleak_ezin_du_jatorririk_izan(self):
        with self.assertRaisesMessage(ValidationError, "Kalkulatuek bakarrik"):
            AdierazleJatorria(kalkulatua=self.deskargatua, jatorria=AdierazleaFactory()).full_clean()

    def test_jatorri_bat_ezin_da_kalkulatu_bihurtu(self):
        AdierazleJatorria.objects.create(kalkulatua=self.kalkulatua, jatorria=self.deskargatua)
        self.deskargatua.kalkulua = "urteko_batez_bestekoa"
        with self.assertRaises(ValidationError) as testuingurua:
            self.deskargatua.full_clean()
        self.assertIn("kalkulua", testuingurua.exception.message_dict)
