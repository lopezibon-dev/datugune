"""Eurostat-eko adaptatzailearen testak, sarerik gabe.

json/eurostat_biztanleria.json benetako erantzun bat da (demo_r_d2jan, 2012-2014);
Alemaniako 2013ko balioa falta da jatorrian ere.
"""
import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import requests
from django.test import SimpleTestCase

from datuak.iturriak.eurostat import EurostatIturria
from datuak.iturriak.datu_iturria import BalioLerroa, DatuIturria, IturriErrorea
from datuak.models import Adierazlea

ERANTZUNA = (Path(__file__).parent / "json" / "eurostat_biztanleria.json").read_text(encoding="utf-8")


def sortu_erantzuna(gorputza, egoera=200):
    """requests-en erantzun bat, APIari deitu gabe."""
    erantzuna = requests.Response()
    erantzuna.status_code = egoera
    erantzuna._content = gorputza.encode("utf-8")
    return erantzuna


class EurostatIturriaTest(SimpleTestCase):
    def setUp(self):
        self.adierazlea = Adierazlea(
            kodea="biztanleria", dataset_kodea="demo_r_d2jan", iragazkiak={"sex": "T", "age": "TOTAL"}
        )
        partxea = patch("datuak.iturriak.eurostat.requests.get", return_value=sortu_erantzuna(ERANTZUNA))
        self.get = partxea.start()
        self.addCleanup(partxea.stop)

    def lortu(self):
        return EurostatIturria().lortu_balioak(self.adierazlea, ["EU27_2020", "DE", "ES21"], 2012)

    def erantzun(self, **aldaketak):
        """Benetako erantzuna, zati batzuk aldatuta."""
        self.get.return_value = sortu_erantzuna(json.dumps({**json.loads(ERANTZUNA), **aldaketak}))

    def test_kontratua_betetzen_du(self):
        self.assertIsInstance(EurostatIturria(), DatuIturria)

    def test_json_stat_lerro_lauetara_bihurtzen_da(self):
        self.assertCountEqual(
            self.lortu(),
            [
                BalioLerroa("EU27_2020", "2012", Decimal(440552661)),
                BalioLerroa("EU27_2020", "2013", Decimal(441739930)),
                BalioLerroa("EU27_2020", "2014", Decimal(442268078)),
                BalioLerroa("DE", "2012", Decimal(80327900)),
                BalioLerroa("DE", "2014", Decimal(80767463)),
                BalioLerroa("ES21", "2012", Decimal(2184696)),
                BalioLerroa("ES21", "2013", Decimal(2179274)),
                BalioLerroa("ES21", "2014", Decimal(2172247)),
            ],
        )

    def test_dimentsioen_ordena_erantzunetik_irakurtzen_da(self):
        self.erantzun(id=["freq", "unit", "sex", "age", "time", "geo"], value={"1": 7})
        self.assertEqual(self.lortu(), [BalioLerroa("DE", "2012", Decimal(7))])

    def test_hamartarrak_zehatz_gordetzen_dira(self):
        self.erantzun(value={"0": 11.4})
        self.assertEqual(self.lortu()[0].balioa, Decimal("11.4"))

    def test_balio_nuluak_baztertzen_dira(self):
        self.erantzun(value={"0": None, "1": 5})
        self.assertEqual(self.lortu(), [BalioLerroa("EU27_2020", "2013", Decimal(5))])

    def test_eskaera_lurraldez_aldiz_eta_iragazkiz_mugatzen_da(self):
        self.lortu()
        (url,), aukerak = self.get.call_args
        self.assertTrue(url.endswith("/data/demo_r_d2jan"))
        self.assertEqual(
            aukerak["params"],
            {"sex": "T", "age": "TOTAL", "geo": ["EU27_2020", "DE", "ES21"], "sinceTimePeriod": 2012},
        )
        self.assertIsNotNone(aukerak["timeout"])

    def test_daturik_gabeko_erantzuna_errorea_da(self):
        self.erantzun(value={})
        with self.assertRaisesMessage(IturriErrorea, "ez du daturik itzuli"):
            self.lortu()

    def test_iragazkiren_bat_falta_bada_errorea_da(self):
        self.erantzun(size=[1, 1, 2, 1, 3, 3])
        with self.assertRaisesMessage(IturriErrorea, "sex"):
            self.lortu()

    def test_sareko_eta_formatuko_erroreak_iturri_errore_bihurtzen_dira(self):
        kasuak = {
            "konexiorik ez": {"side_effect": requests.ConnectionError()},
            "HTTP 404": {"return_value": sortu_erantzuna("{}", egoera=404)},
            "JSON baliogabea": {"return_value": sortu_erantzuna("<html>")},
            "beste formatu bat": {"return_value": sortu_erantzuna('{"error": []}')},
        }
        for izena, portaera in kasuak.items():
            with self.subTest(izena):
                self.get.configure_mock(**{"side_effect": None, **portaera})
                with self.assertRaises(IturriErrorea):
                    self.lortu()
