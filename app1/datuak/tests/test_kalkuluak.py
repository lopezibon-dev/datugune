"""Adierazle kalkulatuen funtzioen testak (NA-06): datu-baserik gabe."""
from decimal import Decimal

from django.test import SimpleTestCase

from datuak.zerbitzuak.kalkuluak import bpg_biztanleko, urteko_batez_bestekoa


class BpgBiztanlekoTest(SimpleTestCase):
    def test_milioi_eurotatik_eurotara_pasatzen_du(self):
        emaitza = bpg_biztanleko(
            {"bpg": {(1, "2024"): Decimal(90000)}, "biztanleria": {(1, "2024"): Decimal(2250000)}}
        )
        self.assertEqual(emaitza, {(1, "2024"): Decimal(40000)})

    def test_bi_datuak_dituzten_aldiak_bakarrik_kalkulatzen_ditu(self):
        emaitza = bpg_biztanleko(
            {
                "bpg": {(1, "2023"): Decimal(10), (1, "2024"): Decimal(10), (2, "2024"): Decimal(10)},
                "biztanleria": {(1, "2024"): Decimal(100), (1, "2025"): Decimal(100), (2, "2024"): Decimal(0)},
            }
        )
        self.assertEqual(list(emaitza), [(1, "2024")])


class UrtekoBatezBestekoaTest(SimpleTestCase):
    def test_lau_hiruhilekoen_batez_bestekoa_urte_osoekin_bakarrik(self):
        seriea = {(1, f"2024-Q{n}"): Decimal(balioa) for n, balioa in enumerate(("8", "7", "6", "9"), start=1)}
        seriea |= {(1, "2025-Q1"): Decimal(5), (1, "2025-Q2"): Decimal(5), (1, "2025-Q3"): Decimal(5)}
        seriea |= {(2, "2024-Q1"): Decimal(3)}
        self.assertEqual(urteko_batez_bestekoa({"bja": seriea}), {(1, "2024"): Decimal("7.5")})

    def test_zero_balioa_ez_da_datu_falta(self):
        seriea = {(1, f"2024-Q{n}"): Decimal(0) for n in range(1, 5)}
        self.assertEqual(urteko_batez_bestekoa({"bja": seriea}), {(1, "2024"): Decimal(0)})
