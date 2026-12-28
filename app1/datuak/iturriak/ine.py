"""INEko adaptatzailea: taula bateko serieak formatu komunera bihurtzen ditu."""
from decimal import Decimal

import requests

from .datu_iturria import BalioLerroa, DatuIturria, IturriErrorea

OINARRIZKO_URLA = "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA"
ITXAROTE_DENBORA = 60  # segundo

ESPAINIA_ID = 16473  # "Nacional" balioaren Id-a, taula guztietan berdina
ERKIDEGO_ALDAGAIA = "Comunidades y Ciudades Autónomas"

# INEren erkidego-kodea -> NUTS kodea (Ceuta eta Melilla ez daude katalogoan)
NUTS_KODEAK = {
    "01": "ES61",  # Andaluzia
    "02": "ES24",  # Aragoi
    "03": "ES12",  # Asturias
    "04": "ES53",  # Balear Uharteak
    "05": "ES70",  # Kanariak
    "06": "ES13",  # Kantabria
    "07": "ES41",  # Gaztela eta Leon
    "08": "ES42",  # Gaztela-Mantxa
    "09": "ES51",  # Katalunia
    "10": "ES52",  # Valentziako Erkidegoa
    "11": "ES43",  # Extremadura
    "12": "ES11",  # Galizia
    "13": "ES30",  # Madril
    "14": "ES62",  # Murtzia
    "15": "ES22",  # Nafarroa
    "16": "ES21",  # Euskadi
    "17": "ES23",  # Errioxa
}


class IneIturria(DatuIturria):
    """INEren APIa (JSON, gakorik gabe)."""

    def lortu_balioak(self, adierazlea, lurraldeak, hasiera_urtea):
        datuak = self._deskargatu(adierazlea, hasiera_urtea)
        try:
            lerroak = self._lautu(datuak, adierazlea.iragazkiak, lurraldeak)
        except (AttributeError, KeyError, TypeError, ValueError, ArithmeticError) as errorea:
            raise IturriErrorea(f"{adierazlea.kodea}: erantzunak ez du espero zen formatua.") from errorea
        if not lerroak:
            raise IturriErrorea(f"{adierazlea.kodea}: INEk ez du daturik itzuli (iragazkiak egiaztatu).")
        return lerroak

    def _deskargatu(self, adierazlea, hasiera_urtea):
        """Taula osoa eskatzen du, aldiz iragazita; serieak eta lurraldeak gero aukeratzen dira."""
        parametroak = {"date": f"{hasiera_urtea}0101:", "tip": "AM"}  # AM: metadatuekin
        try:
            erantzuna = requests.get(
                f"{OINARRIZKO_URLA}/{adierazlea.dataset_kodea}", params=parametroak, timeout=ITXAROTE_DENBORA
            )
            erantzuna.raise_for_status()
            return erantzuna.json(parse_float=Decimal)
        except requests.RequestException as errorea:
            raise IturriErrorea(f"{adierazlea.kodea}: INEko deskargak huts egin du.") from errorea

    def _lautu(self, serieak, iragazkiak, lurraldeak):
        """Iragazkiak eta lurraldeak betetzen dituzten serieak BalioLerroa zerrenda bihurtzen ditu."""
        lerroak = []
        ikusitakoak = set()
        for seriea in serieak:
            lurraldea = self._lurraldea(seriea["MetaData"])
            if lurraldea not in lurraldeak or not self._betetzen_ditu(seriea["MetaData"], iragazkiak):
                continue
            # Lurralde bakoitzeko serie bakarra; bestela, serieak nahasiko lirateke
            if lurraldea in ikusitakoak:
                raise IturriErrorea(f"Iragazkiak falta dira: serie bat baino gehiago dago {lurraldea} lurraldean.")
            ikusitakoak.add(lurraldea)
            for datua in seriea["Data"]:
                if datua["Valor"] is None:
                    continue
                lerroak.append(
                    BalioLerroa(lurraldea=lurraldea, aldia=self._aldia(datua), balioa=Decimal(datua["Valor"]))
                )
        return lerroak

    @staticmethod
    def _betetzen_ditu(metadatuak, iragazkiak):
        """Iragazkien Id guztiak seriearen metadatuetan daude. Aldagaien izenak irakurtzeko bakarrik dira."""
        return set(iragazkiak.values()) <= {metadatua["Id"] for metadatua in metadatuak}

    @staticmethod
    def _lurraldea(metadatuak):
        """Seriearen NUTS kodea, edo None katalogoan ez dagoen lurralde bat bada."""
        for metadatua in metadatuak:
            if metadatua["Id"] == ESPAINIA_ID:
                return "ES"
            if metadatua["T3_Variable"] == ERKIDEGO_ALDAGAIA:
                return NUTS_KODEAK.get(metadatua["Codigo"])
        return None

    @staticmethod
    def _aldia(datua):
        """INEren aldia formatu komunean: M11 -> "2026-11", T3 -> "2026-Q3"."""
        mota, zenbakia = datua["T3_Periodo"][0], int(datua["T3_Periodo"][1:])
        if mota == "M":
            return f"{datua['Anyo']}-{zenbakia:02d}"
        if mota == "T":
            return f"{datua['Anyo']}-Q{zenbakia}"
        raise ValueError(f"Aldi ezezaguna: {datua['T3_Periodo']}")
