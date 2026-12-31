"""Inportazio-zerbitzua: iturrietatik deskargatu, gorde eta kalkulatuak eguneratu (EK-18, NA-10).

Komandoak, cron-ak eta Kontrol-panelak kode hau bera erabiltzen dute.
"""
import logging

from django.db import transaction
from django.utils import timezone

from datuak.iturriak.eurostat import EurostatIturria
from datuak.iturriak.ine import IneIturria
from datuak.models import Adierazlea, Balioa, Inportazioa, Iturria, Lurraldea

from .kalkuluak import KALKULUAK

logger = logging.getLogger(__name__)

# Uneko urteaz gain, zenbat urte atzera eskatzen diren
ATZERAKO_URTEAK = {Inportazioa.Modua.INKREMENTALA: 3, Inportazioa.Modua.OSOA: 20}

# Iturria.kodea -> adaptatzailea
ADAPTATZAILEAK = {"eurostat": EurostatIturria(), "ine": IneIturria()}

SORTA_TAMAINA = 1000  # INSERT bakoitzeko errenkadak


def karga_osoaren_zain():
    """Baliorik gabeko adierazle deskargatuak: karga osoa behar dute, inkrementalak ez ditu ukitzen."""
    return Adierazlea.objects.filter(kalkulua__isnull=True, balioak__isnull=True)


def daturik_dago():
    """Balioa hutsik badago, inkrementalak ez du zer eguneraturik: karga osoa behar da."""
    return Balioa.objects.exists()


def azken_inportazioak():
    """Iturri bakoitzaren azken inportazioa: [(iturria, Inportazioa edo None)]."""
    return [(iturria, iturria.inportazioak.first()) for iturria in Iturria.objects.all()]


def inportatu_guztiak(modua, adaptatzaileak=None):
    """Iturri guztiak inportatzen ditu, bakoitza bere transakzioan. Inportazioa zerrenda itzultzen du.

    Zerrenda hutsik badago, ez zegoen zer inportatu (adib. inkrementala, Balioa hutsik dagoela).
    """
    adaptatzaileak = ADAPTATZAILEAK if adaptatzaileak is None else adaptatzaileak
    inportazioak = [
        inportatu(iturria, adaptatzaileak.get(iturria.kodea), modua) for iturria in Iturria.objects.all()
    ]
    return [inportazioa for inportazioa in inportazioak if inportazioa]


def inportatu(iturria, adaptatzailea, modua):
    """Iturri bat inportatu eta Inportazioa-n erregistratzen du. None, adierazlerik ez badago.

    Huts egiten badu, aldaketak atzera botatzen dira eta errorea erregistratzen da: ez du salbuespenik altxatzen,
    gainerako iturriek aurrera jarraitzeko.
    """
    adierazleak = _deskargatzekoak(iturria, modua)
    if not adierazleak:
        return None
    try:
        # Deskarga transakziotik kanpo: datu-basea ez dago sarearen zain
        deskargak = _deskargatu(adierazleak, adaptatzailea, modua)
        with transaction.atomic():
            kopurua = sum(_gorde(adierazlea, balioak) for adierazlea, balioak in deskargak)
            kopurua += _eguneratu_kalkulatuak(iturria)
    except Exception:  # edozein errore: xehetasuna zerbitzariko erregistroan bakarrik geratzen da
        logger.exception("%s: inportazioak huts egin du.", iturria.kodea)
        return Inportazioa.objects.create(iturria=iturria, modua=modua, egoera=Inportazioa.Egoera.ERROREA)
    return Inportazioa.objects.create(
        iturria=iturria, modua=modua, egoera=Inportazioa.Egoera.ONDO, errenkada_kopurua=kopurua
    )


def _deskargatzekoak(iturria, modua):
    """Iturriaren adierazle deskargatuak; modu inkrementalean, baliorik badutenak bakarrik."""
    adierazleak = iturria.adierazleak.filter(kalkulua__isnull=True)
    if modua == Inportazioa.Modua.INKREMENTALA:
        adierazleak = adierazleak.exclude(pk__in=karga_osoaren_zain())
    return list(adierazleak)


def _deskargatu(adierazleak, adaptatzailea, modua):
    """[(adierazlea, {(lurraldea_id, aldia): balioa})], adaptatzailearen formatu komunetik."""
    lurraldeak = dict(Lurraldea.objects.values_list("kodea", "pk"))
    hasiera_urtea = timezone.localdate().year - ATZERAKO_URTEAK[modua]
    deskargak = []
    for adierazlea in adierazleak:
        lerroak = adaptatzailea.lortu_balioak(adierazlea, list(lurraldeak), hasiera_urtea)
        balioak = {(lurraldeak[lerroa.lurraldea], lerroa.aldia): lerroa.balioa for lerroa in lerroak}
        deskargak.append((adierazlea, balioak))
    return deskargak


def _gorde(adierazlea, balioak):
    """Upsert-a (INSERT … ON DUPLICATE KEY UPDATE): badago, eguneratu; ez badago, txertatu."""
    Balioa.objects.bulk_create(
        [
            Balioa(adierazlea=adierazlea, lurraldea_id=lurraldea_id, aldia=aldia, balioa=balioa)
            for (lurraldea_id, aldia), balioa in balioak.items()
        ],
        batch_size=SORTA_TAMAINA,
        update_conflicts=True,
        update_fields=["balioa"],
    )
    return len(balioak)


def _eguneratu_kalkulatuak(iturria):
    """Bigarren fasea: iturriaren kalkulatuak, Balioa-n gordetako jatorri osoekin."""
    kopurua = 0
    for kalkulatua in iturria.adierazleak.filter(kalkulua__isnull=False).prefetch_related("jatorriak__jatorria"):
        jatorriak = {lotura.jatorria.kodea: _seriea(lotura.jatorria) for lotura in kalkulatua.jatorriak.all()}
        balioak = KALKULUAK[kalkulatua.kalkulua](jatorriak)
        kopurua += _gorde(kalkulatua, {gakoa: round(balioa, 4) for gakoa, balioa in balioak.items()})
    return kopurua


def _seriea(adierazlea):
    """Gordetako balio guztiak: {(lurraldea_id, aldia): balioa}."""
    return {
        (lurraldea_id, aldia): balioa
        for lurraldea_id, aldia, balioa in adierazlea.balioak.values_list("lurraldea_id", "aldia", "balioa")
    }
