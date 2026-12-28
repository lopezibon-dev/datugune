"""INEko adaptatzailearen testak, sarerik gabe.

json/ine_langabezia.json benetako erantzun baten zatia da (65335 taula, 2026ko hiru hiruhileko): Espainia,
Euskadi eta Ceuta, eta iragazkiek baztertu behar dituzten bi serie (gizonak eta 16-64 urte).
"""
import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import requests
from django.test import SimpleTestCase

from datuak.iturriak.datu_iturria import BalioLerroa, DatuIturria, IturriErrorea
from datuak.iturriak.ine import IneIturria
from datuak.models import Adierazlea

ERANTZUNA = (Path(__file__).parent / "json" / "ine_langabezia.json").read_text(encoding="utf-8")


def sortu_erantzuna(gorputza, egoera=200):
    """requests-en erantzun bat, APIari deitu gabe."""
    erantzuna = requests.Response()
    erantzuna.status_code = egoera
    erantzuna._content = gorputza.encode("utf-8")
    return erantzuna


class IneIturriaTest(SimpleTestCase):
    def setUp(self):
        self.adierazlea = Adierazlea(
            kodea="langabezia_tasa_bja",
            dataset_kodea="65335",
            iragazkiak={"Sexo": 454, "Semiintervalos de edad": 10559},
        )
        partxea = patch("datuak.iturriak.ine.requests.get", return_value=sortu_erantzuna(ERANTZUNA))
        self.get = partxea.start()
        self.addCleanup(partxea.stop)

    def lortu(self, lurraldeak=("ES", "ES21")):
        return IneIturria().lortu_balioak(self.adierazlea, lurraldeak, 2026)

    def erantzun_datuekin(self, *datuak):
        """Benetako erantzuna, Espainiako seriearen datuak aldatuta."""
        serieak = json.loads(ERANTZUNA)
        serieak[0]["Data"] = list(datuak)
        self.get.return_value = sortu_erantzuna(json.dumps(serieak))

    def test_kontratua_betetzen_du(self):
        self.assertIsInstance(IneIturria(), DatuIturria)

    def test_iragazkiak_betetzen_dituzten_serieak_bakarrik_bihurtzen_dira(self):
        self.assertCountEqual(
            self.lortu(),
            [
                BalioLerroa("ES", "2026-Q1", Decimal("10.83")),
                BalioLerroa("ES", "2026-Q2", Decimal("9.87")),
                BalioLerroa("ES", "2026-Q3", Decimal("10.18")),
                BalioLerroa("ES21", "2026-Q1", Decimal("8.23")),
                BalioLerroa("ES21", "2026-Q2", Decimal("7.11")),
                BalioLerroa("ES21", "2026-Q3", Decimal("7.17")),
            ],
        )

    def test_eskatutako_lurraldeak_bakarrik_itzultzen_dira(self):
        self.assertEqual({lerroa.lurraldea for lerroa in self.lortu(["ES21", "DE"])}, {"ES21"})

    def test_hileko_aldiak_bi_digiturekin_idazten_dira(self):
        self.erantzun_datuekin(
            {"T3_Periodo": "M11", "Anyo": 2026, "Valor": 105.023}, {"T3_Periodo": "M01", "Anyo": 2026, "Valor": 104}
        )
        self.assertEqual(
            self.lortu(["ES"]),
            [BalioLerroa("ES", "2026-11", Decimal("105.023")), BalioLerroa("ES", "2026-01", Decimal(104))],
        )

    def test_balio_nuluak_baztertzen_dira(self):
        self.erantzun_datuekin(
            {"T3_Periodo": "T2", "Anyo": 2026, "Valor": None}, {"T3_Periodo": "T1", "Anyo": 2026, "Valor": 5}
        )
        self.assertEqual(self.lortu(["ES"]), [BalioLerroa("ES", "2026-Q1", Decimal(5))])

    def test_eskaera_taulaz_eta_aldiz_mugatzen_da(self):
        self.lortu()
        (url,), aukerak = self.get.call_args
        self.assertTrue(url.endswith("/DATOS_TABLA/65335"))
        self.assertEqual(aukerak["params"], {"date": "20260101:", "tip": "AM"})
        self.assertIsNotNone(aukerak["timeout"])

    def test_iragazkiren_bat_falta_bada_errorea_da(self):
        self.adierazlea.iragazkiak = {"Semiintervalos de edad": 10559}
        with self.assertRaisesMessage(IturriErrorea, "ES21"):
            self.lortu()

    def test_daturik_gabeko_erantzuna_errorea_da(self):
        self.adierazlea.iragazkiak = {"Sexo": 1}
        with self.assertRaisesMessage(IturriErrorea, "ez du daturik itzuli"):
            self.lortu()

    def test_aldi_ezezaguna_errorea_da(self):
        self.erantzun_datuekin({"T3_Periodo": "S1", "Anyo": 2026, "Valor": 5})
        with self.assertRaisesMessage(IturriErrorea, "formatua"):
            self.lortu()

    def test_sareko_eta_formatuko_erroreak_iturri_errore_bihurtzen_dira(self):
        kasuak = {
            "konexiorik ez": {"side_effect": requests.ConnectionError()},
            "HTTP 404": {"return_value": sortu_erantzuna("{}", egoera=404)},
            "JSON baliogabea": {"return_value": sortu_erantzuna("<html>")},
            "beste formatu bat": {"return_value": sortu_erantzuna('{"status": "errorea"}')},
        }
        for izena, portaera in kasuak.items():
            with self.subTest(izena):
                self.get.configure_mock(**{"side_effect": None, **portaera})
                with self.assertRaises(IturriErrorea):
                    self.lortu()
