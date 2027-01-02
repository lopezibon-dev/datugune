"""Administrazio-panelaren testak: sarbidea, baimenak eta ikasleen kudeaketa."""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from datuak.models import Adierazlea, Ezarpenak, TxatKontsulta

from .factories import (
    AdierazleaFactory,
    AdministratzaileaFactory,
    BalioaFactory,
    IkasleaFactory,
    InportazioaFactory,
    IturriaFactory,
    KontzeptuaFactory,
    TxatKontsultaFactory,
)


class SarbideaTest(TestCase):
    def test_ikaslea_ezin_da_panelean_sartu(self):
        self.client.force_login(IkasleaFactory())
        erantzuna = self.client.get(reverse("admin:index"))
        self.assertRedirects(erantzuna, f"{reverse('admin:login')}?next={reverse('admin:index')}")

    def test_administratzailea_panelean_sartzen_da(self):
        self.client.force_login(AdministratzaileaFactory())
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 200)

    def test_saioa_ixtean_ez_dago_ingelesezko_testurik(self):
        self.client.force_login(AdministratzaileaFactory())
        erantzuna = self.client.post(reverse("admin:logout"))
        self.assertContains(erantzuna, "Hasi saioa berriro")
        self.assertNotContains(erantzuna, "Thanks for")


class AdminTestOinarria(TestCase):
    def setUp(self):
        self.client.force_login(AdministratzaileaFactory())


class SistemakIdatziakTest(AdminTestOinarria):
    def test_ikusi_bai_baina_ezin_dira_sortu_ezta_aldatu_ere(self):
        for objektua in (BalioaFactory(), InportazioaFactory(), TxatKontsultaFactory()):
            izena = objektua._meta.model_name
            fitxa = reverse(f"admin:datuak_{izena}_change", args=[objektua.pk])
            with self.subTest(eredua=izena):
                self.assertEqual(self.client.get(reverse(f"admin:datuak_{izena}_changelist")).status_code, 200)
                self.assertEqual(self.client.get(fitxa).status_code, 200)
                # 403 erantzunen abisuak jaso, testen irteera garbi geratzeko
                with self.assertLogs("django.request", "WARNING"):
                    self.assertEqual(self.client.get(reverse(f"admin:datuak_{izena}_add")).status_code, 403)
                    self.assertEqual(self.client.post(fitxa, {}).status_code, 403)


class IkasleakTest(AdminTestOinarria):
    PASAHITZA = "Proba-pasahitza-2026"

    def alta_eman(self, izena):
        return self.client.post(
            reverse("admin:auth_user_add"),
            {
                "username": izena,
                "usable_password": "true",
                "password1": self.PASAHITZA,
                "password2": self.PASAHITZA,
            },
        )

    def test_alta_emailarekin(self):
        self.alta_eman("ane@example.com")
        ikaslea = User.objects.get(username="ane@example.com")
        self.assertFalse(ikaslea.is_staff)
        self.assertTrue(ikaslea.check_password(self.PASAHITZA))

    def test_alta_emailik_gabe_ez_da_onartzen(self):
        erantzuna = self.alta_eman("ane")
        self.assertContains(erantzuna, "baliozko email bat")
        self.assertFalse(User.objects.filter(username="ane").exists())

    def test_ikaslea_desaktibatu(self):
        ikaslea = IkasleaFactory()
        self.client.post(reverse("admin:auth_user_change", args=[ikaslea.pk]), {"username": ikaslea.username})
        ikaslea.refresh_from_db()
        self.assertFalse(ikaslea.is_active)

    def test_ikaslearen_izena_ezin_da_email_ez_den_batera_aldatu(self):
        ikaslea = IkasleaFactory()
        erantzuna = self.client.post(
            reverse("admin:auth_user_change", args=[ikaslea.pk]), {"username": "ane", "is_active": "on"}
        )
        self.assertContains(erantzuna, "baliozko email bat")

    def test_ikaslea_ezabatzean_bere_kontsultak_ere_ezabatzen_dira(self):
        kontsulta = TxatKontsultaFactory()
        ikaslea = kontsulta.erabiltzailea
        self.client.post(reverse("admin:auth_user_delete", args=[ikaslea.pk]), {"post": "yes"})
        self.assertFalse(User.objects.filter(pk=ikaslea.pk).exists())
        self.assertFalse(TxatKontsulta.objects.exists())


class AdierazleakTest(AdminTestOinarria):
    def bidali(self, kalkulua, jatorria):
        return self.client.post(
            reverse("admin:datuak_adierazlea_add"),
            {
                "kontzeptua": KontzeptuaFactory().pk,
                "iturria": IturriaFactory().pk,
                "kodea": "bpg_biztanleko",
                "izena": "BPG biztanleko",
                "unitatea": "EUR",
                "maiztasuna": "urtekoa",
                "mota": "maila",
                "adina": "Guztira",
                "sexua": "guztira",
                "kalkulua": kalkulua,
                "iragazkiak": "{}",
                "jatorriak-TOTAL_FORMS": "1",
                "jatorriak-INITIAL_FORMS": "0",
                "jatorriak-0-jatorria": jatorria.pk,
            },
        )

    def test_kalkulatua_jatorriekin_sortu(self):
        jatorria = AdierazleaFactory()
        self.assertEqual(self.bidali("bpg_biztanleko", jatorria).status_code, 302)
        kalkulatua = Adierazlea.objects.get(kodea="bpg_biztanleko")
        self.assertEqual(kalkulatua.jatorriak.get().jatorria, jatorria)

    def test_deskargatua_jatorriekin_ez_da_onartzen(self):
        self.assertContains(self.bidali("", AdierazleaFactory()), "Kalkulatuek bakarrik")
        self.assertFalse(Adierazlea.objects.filter(kodea="bpg_biztanleko").exists())


class EzarpenakAdminTest(TestCase):
    def setUp(self):
        self.client.force_login(AdministratzaileaFactory())

    def test_errenkada_bakarra_aldatu_bakarrik(self):
        self.assertContains(self.client.get(reverse("admin:datuak_ezarpenak_changelist")), "1 ezarpenak")
        self.assertEqual(self.client.get(reverse("admin:datuak_ezarpenak_add")).status_code, 403)
        helbidea = reverse("admin:datuak_ezarpenak_change", args=[1])
        self.assertEqual(self.client.post(helbidea, {"txat_eguneko_muga": 0}).status_code, 200)
        self.assertEqual(self.client.post(helbidea, {"txat_eguneko_muga": 8}).status_code, 302)
        self.assertEqual(Ezarpenak.objects.get().txat_eguneko_muga, 8)
