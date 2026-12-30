"""REST APIaren testak: sarbidea, parametroak eta erantzunen egitura."""
from django.urls import reverse
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from datuak.models import Adierazlea, Inportazioa, Lurraldea
from datuak.zerbitzuak.kontsultak import HASIERAKO_TXARTELAK

from .factories import (
    AdierazleaFactory,
    AdministratzaileaFactory,
    BalioaFactory,
    IkasleaFactory,
    InportazioaFactory,
    KontzeptuaFactory,
    LurraldeaFactory,
)

PASAHITZA = "Proba-pasahitza-2026"

BABESTUAK = [
    ("api:katalogoa", []),
    ("api:lurraldeak", []),
    ("api:lurralde-fitxa", ["ES21"]),
    ("api:balioak", []),
    ("api:hasiera", []),
]


class SarbideaTest(APITestCase):
    def setUp(self):
        self.ikaslea = IkasleaFactory()
        self.ikaslea.set_password(PASAHITZA)
        self.ikaslea.save()

    def saioa_hasi(self, pasahitza=PASAHITZA):
        return self.client.post(
            reverse("api:saioa-hasi"), {"username": self.ikaslea.username, "password": pasahitza}, format="json"
        )

    def test_saioa_hastean_token_bera_itzultzen_da_beti(self):
        lehena, bigarrena = self.saioa_hasi(), self.saioa_hasi()
        self.assertEqual(lehena.status_code, 200)
        self.assertEqual(lehena.data["token"], Token.objects.get(user=self.ikaslea).key)
        self.assertEqual(lehena.data["token"], bigarrena.data["token"])

    def test_pasahitz_okerrarekin_ez_dago_tokenik(self):
        self.assertEqual(self.saioa_hasi("okerra").status_code, 400)
        self.assertFalse(Token.objects.exists())

    def test_ikasle_inaktiboak_ezin_du_saiorik_hasi(self):
        self.ikaslea.is_active = False
        self.ikaslea.save()
        self.assertEqual(self.saioa_hasi().status_code, 400)

    def test_tokenik_gabe_401(self):
        for izena, argumentuak in BABESTUAK:
            with self.subTest(endpointa=izena):
                self.assertEqual(self.client.get(reverse(izena, args=argumentuak)).status_code, 401)

    def test_tokenarekin_sartzen_da_eta_desaktibatzean_401(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.saioa_hasi().data['token']}")
        self.assertEqual(self.client.get(reverse("api:lurraldeak")).status_code, 200)
        self.ikaslea.is_active = False
        self.ikaslea.save()
        self.assertEqual(self.client.get(reverse("api:lurraldeak")).status_code, 401)

    def test_osasuna_irekita_dago(self):
        self.assertEqual(self.client.get(reverse("osasuna")).status_code, 200)

    def test_administratzaileak_pasahitza_aldatzean_tokena_ezabatzen_da(self):
        self.saioa_hasi()
        self.client.force_login(AdministratzaileaFactory())
        berria = "Beste-pasahitza-2026"
        self.client.post(
            reverse("admin:auth_user_password_change", args=[self.ikaslea.pk]),
            {"password1": berria, "password2": berria, "usable_password": "true"},
        )
        self.assertFalse(Token.objects.filter(user=self.ikaslea).exists())
        self.assertEqual(self.saioa_hasi().status_code, 400)
        self.assertEqual(self.saioa_hasi(berria).status_code, 200)


class ApiTestOinarria(APITestCase):
    def setUp(self):
        self.client.force_authenticate(IkasleaFactory())

    def eskatu(self, izena, *argumentuak, **parametroak):
        return self.client.get(reverse(f"api:{izena}", args=argumentuak), parametroak)


class BalioakTest(ApiTestOinarria):
    @classmethod
    def setUpTestData(cls):
        cls.kpi = AdierazleaFactory(
            kodea="kpi", mota=Adierazlea.Mota.INDIZEA, maiztasuna=Adierazlea.Maiztasuna.HILEKOA, unitatea="indizea"
        )
        cls.tasa = AdierazleaFactory(kodea="langabezia")
        for kodea, balioak in {"ES21": (100, 104), "ES": (100, 103)}.items():
            lurraldea = LurraldeaFactory(kodea=kodea)
            for aldia, balioa in zip(("2023-12", "2024-12"), balioak):
                BalioaFactory(adierazlea=cls.kpi, lurraldea=lurraldea, aldia=aldia, balioa=balioa)

    def test_balio_gordeak_lurralde_batekin(self):
        erantzuna = self.eskatu("balioak", adierazlea="kpi", lurraldeak="ES21")
        self.assertEqual(
            erantzuna.json(),
            {
                "adierazlea": "kpi",
                "eraldaketa": None,
                "unitatea": "indizea",
                "datuak": [
                    {"lurraldea": "ES21", "aldia": "2023-12", "balioa": 100.0},
                    {"lurraldea": "ES21", "aldia": "2024-12", "balioa": 104.0},
                ],
            },
        )

    def test_eraldatuta_lurralde_batzuekin_eta_tartearekin(self):
        erantzuna = self.eskatu(
            "balioak",
            adierazlea="kpi",
            lurraldeak="ES21,ES",
            eraldaketa="urte_artekoa",
            hasiera_aldia="2024-01",
            amaiera_aldia="2024-12",
        ).json()
        self.assertEqual(erantzuna["unitatea"], "%")
        self.assertEqual(
            erantzuna["datuak"],
            [
                {"lurraldea": "ES21", "aldia": "2024-12", "balioa": 4.0},
                {"lurraldea": "ES", "aldia": "2024-12", "balioa": 3.0},
            ],
        )

    def test_daturik_gabeko_eskaera_zuzena_zerrenda_hutsa_da(self):
        erantzuna = self.eskatu("balioak", adierazlea="langabezia", lurraldeak="ES")
        self.assertEqual((erantzuna.status_code, erantzuna.json()["datuak"]), (200, []))

    def test_parametro_okerrekin_400(self):
        for kodea in range(9):
            LurraldeaFactory(kodea=f"X{kodea}")
        zuzena = {"adierazlea": "kpi", "lurraldeak": "ES"}
        kasuak = {
            "adierazlerik gabe": ({"lurraldeak": "ES"}, "adierazlea"),
            "adierazle ezezaguna": (zuzena | {"adierazlea": "ez_dago"}, "adierazlea"),
            "lurralderik gabe": ({"adierazlea": "kpi"}, "lurraldeak"),
            "lurralde ezezaguna": (zuzena | {"lurraldeak": "ES,ZZ"}, "lurraldeak"),
            "lurralde hutsak": (zuzena | {"lurraldeak": ","}, "lurraldeak"),
            "lurralde gehiegi": (zuzena | {"lurraldeak": ",".join(f"X{n}" for n in range(9))}, "lurraldeak"),
            "eraldaketa ezezaguna": (zuzena | {"eraldaketa": "ez_dago"}, "eraldaketa"),
            "eraldaketa debekatua": (
                {"adierazlea": "langabezia", "lurraldeak": "ES", "eraldaketa": "oinarria100"},
                "eraldaketa",
            ),
            "aldiaren formatua": (zuzena | {"hasiera_aldia": "2024"}, "hasiera_aldia"),
            "alderantzizko tartea": (
                zuzena | {"hasiera_aldia": "2024-12", "amaiera_aldia": "2024-01"},
                "hasiera_aldia",
            ),
        }
        for izena, (parametroak, eremua) in kasuak.items():
            with self.subTest(kasua=izena):
                erantzuna = self.eskatu("balioak", **parametroak)
                self.assertEqual(erantzuna.status_code, 400)
                self.assertEqual(list(erantzuna.json()), [eremua])


class KatalogoaTest(ApiTestOinarria):
    def test_kontzeptuak_beren_adierazleekin(self):
        KontzeptuaFactory(kodea="hutsik")
        balioa = BalioaFactory(
            adierazlea__kodea="langabezia", adierazlea__kontzeptua__kodea="lana", lurraldea__kodea="ES", aldia="2024"
        )
        BalioaFactory(adierazlea=balioa.adierazlea, lurraldea=balioa.lurraldea, aldia="2025")
        ondo = InportazioaFactory(iturria=balioa.adierazlea.iturria)
        InportazioaFactory(iturria=balioa.adierazlea.iturria, egoera=Inportazioa.Egoera.ERROREA)

        erantzuna = self.eskatu("katalogoa")
        (kontzeptua,) = erantzuna.data["kontzeptuak"]
        self.assertEqual(kontzeptua["kodea"], "lana")
        (adierazlea,) = erantzuna.json()["kontzeptuak"][0]["adierazleak"]
        self.assertEqual(adierazlea["kodea"], "langabezia")
        self.assertEqual(adierazlea["eraldaketak"], ["urte_artekoa", "aurrekoarekiko"])
        self.assertEqual(adierazlea["lurraldeak"], ["ES"])
        self.assertEqual((adierazlea["lehen_aldia"], adierazlea["azken_aldia"]), ("2024", "2025"))
        self.assertEqual(adierazlea["iturria"]["izena"], balioa.adierazlea.iturria.izena)
        self.assertEqual(kontzeptua["adierazleak"][0]["azken_eguneratzea"], ondo.data)


class LurraldeakTest(ApiTestOinarria):
    def test_zerrenda(self):
        LurraldeaFactory(kodea="ES21", izena="Euskadi", maila=Lurraldea.Maila.ERKIDEGOA)
        self.assertEqual(
            self.eskatu("lurraldeak").json(), [{"kodea": "ES21", "izena": "Euskadi", "maila": "erkidegoa"}]
        )

    def test_fitxan_azken_balioak_eta_guztizkoa_aldaeren_aurretik(self):
        kontzeptua = KontzeptuaFactory(kodea="lana")
        euskadi = LurraldeaFactory(kodea="ES21")
        aldaera = AdierazleaFactory(kontzeptua=kontzeptua, kodea="gazteak", izena="A", adina="25 urtetik beherakoak")
        guztira = AdierazleaFactory(kontzeptua=kontzeptua, kodea="guztira", izena="B", kalkulua="kalkulu_bat")
        AdierazleaFactory(kontzeptua=kontzeptua, kodea="daturik_gabe")
        BalioaFactory(adierazlea=aldaera, lurraldea=euskadi, aldia="2025", balioa=18)
        BalioaFactory(adierazlea=guztira, lurraldea=euskadi, aldia="2025", balioa=7)
        BalioaFactory(adierazlea=guztira, lurraldea=euskadi, aldia="2024", balioa=8)

        (taldea,) = self.eskatu("lurralde-fitxa", "ES21").json()["kontzeptuak"]
        self.assertEqual(
            [(a["kodea"], a["aldaera"], a["kalkulatua"], a["aldia"], a["balioa"]) for a in taldea["adierazleak"]],
            [("guztira", False, True, "2025", 7.0), ("gazteak", True, False, "2025", 18.0)],
        )

    def test_lurralde_ezezagunaren_fitxa_404(self):
        self.assertEqual(self.eskatu("lurralde-fitxa", "ZZ").status_code, 404)


class HasieraTest(ApiTestOinarria):
    fixtures = ["hasierako_katalogoa"]

    def test_txartel_guztien_adierazleak_eta_lurraldeak_katalogoan_daude(self):
        for txartela in HASIERAKO_TXARTELAK:
            for lurraldea, adierazlea in txartela["adierazleak"].items():
                with self.subTest(txartela=txartela["kodea"], lurraldea=lurraldea):
                    self.assertTrue(Lurraldea.objects.filter(kodea=lurraldea).exists())
                    self.assertTrue(Adierazlea.objects.filter(kodea=adierazlea).exists())

    def test_lurralde_bakoitzaren_azken_datua_bere_aldiarekin(self):
        for adierazlea, lurraldea, aldia, balioa in (
            ("kpi", "ES21", "2024-11", 100),
            ("kpi", "ES21", "2025-11", 103),
            ("kpih", "EU27_2020", "2024-10", 100),
            ("kpih", "EU27_2020", "2025-10", 102),
        ):
            BalioaFactory(
                adierazlea=Adierazlea.objects.get(kodea=adierazlea),
                lurraldea=Lurraldea.objects.get(kodea=lurraldea),
                aldia=aldia,
                balioa=balioa,
            )
        txartelak = {txartela["kodea"]: txartela for txartela in self.eskatu("hasiera").json()["txartelak"]}
        self.assertEqual(list(txartelak), ["langabezia", "inflazioa", "gazteen_langabezia", "etxebizitza"])
        self.assertEqual(txartelak["langabezia"]["balioak"], [])
        self.assertEqual(
            txartelak["inflazioa"],
            {
                "kodea": "inflazioa",
                "izena": "Urteko inflazioa",
                "unitatea": "%",
                "balioak": [
                    {"lurraldea": "ES21", "adierazlea": "kpi", "aldia": "2025-11", "balioa": 3.0},
                    {"lurraldea": "EU27_2020", "adierazlea": "kpih", "aldia": "2025-10", "balioa": 2.0},
                ],
            },
        )

    def test_katalogotik_kendutako_adierazleak_ez_du_errorerik_sortzen(self):
        Adierazlea.objects.filter(kodea="kpih").delete()
        self.assertEqual(self.eskatu("hasiera").status_code, 200)
