"""Datu-iturrien kontratua eta formatu komuna (ikus docs/arkitektura.md)."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal


class IturriErrorea(Exception):
    """Iturriak ez du erantzun, edo haren erantzunak ez du balio."""


@dataclass(frozen=True)
class BalioLerroa:
    """Formatu komuna: lurralde eta aldi bateko balioa, iturri guztientzat berdina."""

    lurraldea: str  # Lurraldea.kodea (NUTS), adib. "ES21"
    aldia: str  # "2026", "2026-Q4" edo "2026-11"
    balioa: Decimal


class DatuIturria(ABC):
    """Iturri guztiek bete behar duten kontratua: adaptatzaile bat iturri bakoitzeko."""

    @abstractmethod
    def lortu_balioak(self, adierazlea, lurraldeak, hasiera_urtea):
        """Adierazle baten balioak deskargatu eta formatu komunera bihurtzen ditu.

        adierazlea: Adierazlea; dataset_kodea eta iragazkiak bertatik irakurtzen dira.
        lurraldeak: eskatzen diren lurraldeen kodeak (NUTS).
        hasiera_urtea: lehen urtea (adib. 2006); hortik aurrerako aldi guztiak eskatzen dira.

        BalioLerroa zerrenda bat itzultzen du. Iturriak ez dituen balioak ez dira agertzen.
        IturriErrorea altxatzen du deskargak huts egiten badu edo daturik ez badago.
        """
