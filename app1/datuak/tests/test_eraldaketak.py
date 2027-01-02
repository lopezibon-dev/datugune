"""Aldien eta eraldaketen testak (NA-07, NA-09): datu-baserik gabe."""
from decimal import Decimal

from django.test import SimpleTestCase

from datuak.models import Adierazlea
from datuak.zerbitzuak.aldiak import aurreko_aldia, formatu_egokia_du
from datuak.zerbitzuak.eraldaketak import Eraldaketa, eraldatu, unitatea

from .factories import AdierazleaFactory

Maiztasuna, Mota = Adierazlea.Maiztasuna, Adierazlea.Mota


def seriea(**balioak):
    """seriea(a2024=1) -> {"2024": Decimal(1)}; aldien «-» ikurra «_» da: a2024_01."""
    return {aldia[1:].replace("_", "-"): Decimal(str(balioa)) for aldia, balioa in balioak.items()}


def adierazlea(mota, maiztasuna=Maiztasuna.URTEKOA):
    return AdierazleaFactory.build(
        kontzeptua=None, iturria=None, mota=mota, maiztasuna=maiztasuna, unitatea="jatorrizkoa"
    )


class AldiakTest(SimpleTestCase):
    def test_aurreko_aldia_urte_aldaketarekin(self):
        kasuak = [
            ("2025", Maiztasuna.URTEKOA, 1, "2024"),
            ("2025-Q1", Maiztasuna.HIRUHILEKOA, 1, "2024-Q4"),
            ("2025-Q3", Maiztasuna.HIRUHILEKOA, 4, "2024-Q3"),
            ("2025-01", Maiztasuna.HILEKOA, 1, "2024-12"),
            ("2025-12", Maiztasuna.HILEKOA, 1, "2025-11"),
            ("2025-02", Maiztasuna.HILEKOA, 12, "2024-02"),
        ]
        for aldia, maiztasuna, atzera, espero_dena in kasuak:
            with self.subTest(aldia=aldia, atzera=atzera):
                self.assertEqual(aurreko_aldia(aldia, maiztasuna, atzera), espero_dena)

    def test_formatua_maiztasunaren_araberakoa_da(self):
        self.assertTrue(formatu_egokia_du("2025-12", Maiztasuna.HILEKOA))
        for aldia in ("2025", "2025-13", "2025-Q1", "2025-1", "2025-12-01"):
            with self.subTest(aldia=aldia):
                self.assertFalse(formatu_egokia_du(aldia, Maiztasuna.HILEKOA))


class EraldatuTest(SimpleTestCase):
    KPI = seriea(a2023_12=100, a2024_11="103.5", a2024_12=104, a2025_12="107.12")

    def kpi(self, eraldaketa=None, hasiera=None, amaiera=None):
        return eraldatu(self.KPI, adierazlea(Mota.INDIZEA, Maiztasuna.HILEKOA), eraldaketa, hasiera, amaiera)

    def test_eraldaketarik_gabe_tartea_bakarrik(self):
        self.assertEqual(self.kpi(hasiera="2024-11", amaiera="2024-12"), seriea(a2024_11="103.5", a2024_12=104))

    def test_urte_artekoak_tartearen_aurreko_aldiak_erabiltzen_ditu(self):
        self.assertEqual(self.kpi(Eraldaketa.URTE_ARTEKOA, hasiera="2024-12"), seriea(a2024_12=4, a2025_12=3))

    def test_aurrekorik_gabeko_aldiak_ez_dira_itzultzen(self):
        self.assertEqual(self.kpi(Eraldaketa.AURREKOAREKIKO), seriea(a2024_12="0.48"))

    def test_metatua_tartearen_hasieratik(self):
        self.assertEqual(
            self.kpi(Eraldaketa.METATUA), seriea(a2023_12=0, a2024_11="3.5", a2024_12=4, a2025_12="7.12")
        )
        self.assertEqual(self.kpi(Eraldaketa.METATUA, hasiera="2024-12"), seriea(a2024_12=0, a2025_12=3))

    def test_100_oinarria(self):
        emaitza = eraldatu(seriea(a2023=40, a2024=50), adierazlea(Mota.MAILA), Eraldaketa.OINARRIA_100)
        self.assertEqual(emaitza, seriea(a2023=100, a2024=125))

    def test_tasak_puntuetan_kentzen_dira(self):
        emaitza = eraldatu(seriea(a2023=10, a2024=12), adierazlea(Mota.TASA), Eraldaketa.URTE_ARTEKOA)
        self.assertEqual(emaitza, seriea(a2024=2))

    def test_zero_oinarria_tasetan_bakarrik_da_baliozkoa(self):
        zerotik = seriea(a2023=0, a2024=2)
        self.assertEqual(eraldatu(zerotik, adierazlea(Mota.TASA), Eraldaketa.URTE_ARTEKOA), seriea(a2024=2))
        self.assertEqual(eraldatu(zerotik, adierazlea(Mota.MAILA), Eraldaketa.URTE_ARTEKOA), {})

    def test_serie_hutsa(self):
        self.assertEqual(eraldatu({}, adierazlea(Mota.INDIZEA), Eraldaketa.METATUA), {})

    def test_unitatea_eraldaketaren_araberakoa_da(self):
        self.assertEqual(unitatea(adierazlea(Mota.MAILA)), "jatorrizkoa")
        self.assertEqual(unitatea(adierazlea(Mota.MAILA), Eraldaketa.URTE_ARTEKOA), "%")
        self.assertEqual(unitatea(adierazlea(Mota.TASA), Eraldaketa.URTE_ARTEKOA), "puntu")
        self.assertEqual(unitatea(adierazlea(Mota.INDIZEA), Eraldaketa.OINARRIA_100), "indizea (hasiera = 100)")
