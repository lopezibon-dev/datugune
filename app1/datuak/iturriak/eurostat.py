"""Eurostat-eko adaptatzailea: JSON-stat erantzuna formatu komunera bihurtzen du."""
from decimal import Decimal

import requests

from .datu_iturria import BalioLerroa, DatuIturria, IturriErrorea

OINARRIZKO_URLA = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
ITXAROTE_DENBORA = 60  # segundo

LURRALDE_DIMENTSIOA = "geo"
ALDI_DIMENTSIOA = "time"


class EurostatIturria(DatuIturria):
    """Eurostat-eko APIa (JSON-stat, gakorik gabe)."""

    def lortu_balioak(self, adierazlea, lurraldeak, hasiera_urtea):
        datuak = self._deskargatu(adierazlea, lurraldeak, hasiera_urtea)
        try:
            lerroak = self._lautu(datuak)
        except (KeyError, TypeError, ValueError, ArithmeticError) as errorea:
            raise IturriErrorea(f"{adierazlea.kodea}: erantzunak ez du espero zen formatua.") from errorea
        # Iragazki edo lurralde oker batekin, Eurostat-ek 200 erantzuten du, baina baliorik gabe
        if not lerroak:
            raise IturriErrorea(f"{adierazlea.kodea}: Eurostat-ek ez du daturik itzuli (iragazkiak egiaztatu).")
        return lerroak

    def _deskargatu(self, adierazlea, lurraldeak, hasiera_urtea):
        """APIari eskaera egiten dio, lurraldez eta aldiz iragazita, eta JSONa itzultzen du."""
        parametroak = {
            **adierazlea.iragazkiak,
            LURRALDE_DIMENTSIOA: lurraldeak,
            "sinceTimePeriod": hasiera_urtea,
        }
        try:
            erantzuna = requests.get(
                f"{OINARRIZKO_URLA}/{adierazlea.dataset_kodea}", params=parametroak, timeout=ITXAROTE_DENBORA
            )
            erantzuna.raise_for_status()
            return erantzuna.json(parse_float=Decimal)
        except requests.RequestException as errorea:
            raise IturriErrorea(f"{adierazlea.kodea}: Eurostat-eko deskargak huts egin du.") from errorea

    def _lautu(self, datuak):
        """JSON-stat (n dimentsioko taula) BalioLerroa zerrenda bihurtzen du.

        Balioak posizio bakar batekin datoz ("value": {"7": 12.5}), taula lerro bakar batean
        jarrita balego bezala. Azken dimentsioa da azkarren aldatzen dena.
        """
        tamainak = dict(zip(datuak["id"], datuak["size"], strict=True))
        self._egiaztatu_serie_bakarra(tamainak)
        lurraldeak = self._kodeak(datuak, LURRALDE_DIMENTSIOA)
        aldiak = self._kodeak(datuak, ALDI_DIMENTSIOA)

        lerroak = []
        for posizioa, balioa in datuak["value"].items():
            if balioa is None:
                continue
            indizeak = self._indizeak(int(posizioa), tamainak)
            lerroak.append(
                BalioLerroa(
                    lurraldea=lurraldeak[indizeak[LURRALDE_DIMENTSIOA]],
                    aldia=aldiak[indizeak[ALDI_DIMENTSIOA]],
                    balioa=Decimal(balioa),
                )
            )
        return lerroak

    @staticmethod
    def _egiaztatu_serie_bakarra(tamainak):
        """Lurraldeak eta aldiak bakarrik izan ditzakete balio bat baino gehiago; bestela, serieak nahasiko lirateke."""
        irekiak = [
            dimentsioa
            for dimentsioa, tamaina in tamainak.items()
            if tamaina > 1 and dimentsioa not in (LURRALDE_DIMENTSIOA, ALDI_DIMENTSIOA)
        ]
        if irekiak:
            raise IturriErrorea(f"Iragazkiak falta dira dimentsio hauetan: {', '.join(irekiak)}.")

    @staticmethod
    def _kodeak(datuak, dimentsioa):
        """Dimentsio baten kodeak, indizearen arabera: {0: "ES", 1: "ES21"}."""
        indizea = datuak["dimension"][dimentsioa]["category"]["index"]
        return {posizioa: kodea for kodea, posizioa in indizea.items()}

    @staticmethod
    def _indizeak(posizioa, tamainak):
        """Posizio bakarra dimentsio bakoitzaren indize bihurtzen du, azken dimentsiotik hasita."""
        indizeak = {}
        for dimentsioa, tamaina in reversed(tamainak.items()):
            posizioa, indizeak[dimentsioa] = divmod(posizioa, tamaina)
        return indizeak
