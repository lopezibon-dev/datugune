"""Ikasleen kontsultak: esploratzailea, katalogoa, hasierako txartelak eta lurralde-fitxa.

Hiztegi eta zerrenda soilak itzultzen dituzte, JSONera zuzenean pasatzeko modukoak.
"""
from django.db.models import Max, Min

from datuak.models import Adierazlea, Balioa, Inportazioa, Kontzeptua

from .eraldaketak import BAIMENDUAK, Eraldaketa, eraldatu, unitatea

EUSKADI, ESPAINIA, EB27 = "ES21", "ES", "EU27_2020"

# Hasierako txartelak: lurralde bakoitzak zein adierazle erabiltzen duen
HASIERAKO_TXARTELAK = [
    {
        "kodea": "langabezia",
        "izena": "Langabezia-tasa",
        "eraldaketa": None,
        "adierazleak": {EUSKADI: "langabezia_tasa", ESPAINIA: "langabezia_tasa", EB27: "langabezia_tasa"},
    },
    {
        "kodea": "inflazioa",
        "izena": "Urteko inflazioa",
        "eraldaketa": Eraldaketa.URTE_ARTEKOA,
        "adierazleak": {EUSKADI: "kpi", ESPAINIA: "kpi", EB27: "kpih"},
    },
    {
        "kodea": "gazteen_langabezia",
        "izena": "Gazteen langabezia-tasa (<25)",
        "eraldaketa": None,
        "adierazleak": {
            EUSKADI: "gazteen_langabezia_tasa",
            ESPAINIA: "gazteen_langabezia_tasa",
            EB27: "gazteen_langabezia_tasa",
        },
    },
    {
        "kodea": "etxebizitza",
        "izena": "Etxebizitzaren prezioa (urteko aldakuntza)",
        "eraldaketa": Eraldaketa.URTE_ARTEKOA,
        "adierazleak": {
            EUSKADI: "etxebizitza_prezioak_ine",
            ESPAINIA: "etxebizitza_prezioak_ine",
            EB27: "etxebizitza_prezioak_eurostat",
        },
    },
]


def balioak(adierazlea, lurraldeak, eraldaketa=None, hasiera_aldia=None, amaiera_aldia=None):
    """Adierazle baten errenkadak, lurralde baterako edo gehiagotarako (EK-04, EK-06)."""
    serieak = _serieak(adierazlea, lurraldeak)
    return {
        "adierazlea": adierazlea.kodea,
        "eraldaketa": eraldaketa,
        "unitatea": unitatea(adierazlea, eraldaketa),
        "datuak": [
            {"lurraldea": lurraldea, "aldia": aldia, "balioa": float(balioa)}
            for lurraldea in lurraldeak
            for aldia, balioa in eraldatu(
                serieak.get(lurraldea, {}), adierazlea, eraldaketa, hasiera_aldia, amaiera_aldia
            ).items()
        ],
    }


def katalogoa():
    """Kontzeptuak, bakoitza bere adierazleekin (EK-09 eta esploratzailearen aukerak)."""
    lurraldeak = {}
    for adierazlea_id, kodea in (
        Balioa.objects.order_by("lurraldea__kodea").values_list("adierazlea_id", "lurraldea__kodea").distinct()
    ):
        lurraldeak.setdefault(adierazlea_id, []).append(kodea)
    eguneratzeak = dict(
        Inportazioa.objects.filter(egoera=Inportazioa.Egoera.ONDO)
        .order_by()
        .values_list("iturria_id")
        .annotate(Max("data"))
    )
    adierazleak = {}
    for adierazlea in Adierazlea.objects.select_related("iturria").annotate(
        lehen_aldia=Min("balioak__aldia"), azken_aldia=Max("balioak__aldia")
    ):
        adierazleak.setdefault(adierazlea.kontzeptua_id, []).append(
            {
                "kodea": adierazlea.kodea,
                "izena": adierazlea.izena,
                "iturria": {
                    "izena": adierazlea.iturria.izena,
                    "url": adierazlea.iturria.url,
                    "lizentzia": adierazlea.iturria.lizentzia,
                    "aipamena": adierazlea.iturria.aipamena,
                },
                "unitatea": adierazlea.unitatea,
                "maiztasuna": adierazlea.maiztasuna,
                "kalkulatua": bool(adierazlea.kalkulua),
                "eraldaketak": BAIMENDUAK[adierazlea.mota],
                "lurraldeak": lurraldeak.get(adierazlea.pk, []),
                "lehen_aldia": adierazlea.lehen_aldia,
                "azken_aldia": adierazlea.azken_aldia,
                "azken_eguneratzea": eguneratzeak.get(adierazlea.iturria_id),
            }
        )
    return {
        "kontzeptuak": [
            {
                "kodea": kontzeptua.kodea,
                "izena": kontzeptua.izena,
                "deskribapena": kontzeptua.deskribapena,
                "adierazleak": adierazleak[kontzeptua.pk],
            }
            for kontzeptua in Kontzeptua.objects.filter(pk__in=adierazleak)
        ]
    }


def hasierako_txartelak():
    """Euskadiko, Espainiako eta EBko azken datuak, txartelka (EK-03)."""
    adierazleak = {adierazlea.kodea: adierazlea for adierazlea in Adierazlea.objects.all()}
    return {"txartelak": [_txartela(txartela, adierazleak) for txartela in HASIERAKO_TXARTELAK]}


def lurralde_fitxa(lurraldea):
    """Lurralde baten adierazle guztien azken balioa, kontzeptuka (EK-08, NA-14)."""
    # Aldiaren arabera ordenatuta, hiztegian azkena geratzen da
    azkenak = {
        adierazlea_id: (aldia, balioa)
        for adierazlea_id, aldia, balioa in lurraldea.balioak.order_by("aldia").values_list(
            "adierazlea_id", "aldia", "balioa"
        )
    }
    kontzeptuak = {}
    adierazleak = Adierazlea.objects.filter(pk__in=azkenak).select_related("kontzeptua", "iturria")
    for adierazlea in sorted(adierazleak, key=lambda a: (a.kontzeptua.izena, _aldaera_da(a), a.izena)):
        kontzeptua = kontzeptuak.setdefault(
            adierazlea.kontzeptua_id,
            {"kodea": adierazlea.kontzeptua.kodea, "izena": adierazlea.kontzeptua.izena, "adierazleak": []},
        )
        aldia, balioa = azkenak[adierazlea.pk]
        kontzeptua["adierazleak"].append(
            {
                "kodea": adierazlea.kodea,
                "izena": adierazlea.izena,
                "aldaera": _aldaera_da(adierazlea),
                "aldia": aldia,
                "balioa": float(balioa),
                "unitatea": adierazlea.unitatea,
                "iturria": adierazlea.iturria.izena,
                "kalkulatua": bool(adierazlea.kalkulua),
            }
        )
    return {
        "lurraldea": {"kodea": lurraldea.kodea, "izena": lurraldea.izena, "maila": lurraldea.maila},
        "kontzeptuak": list(kontzeptuak.values()),
    }


def _aldaera_da(adierazlea):
    """Adinaren edo sexuaren araberako aldaera da, ez guztizkoa."""
    return adierazlea.adina != "Guztira" or adierazlea.sexua != Adierazlea.Sexua.GUZTIRA


def _serieak(adierazlea, lurraldeak):
    """{lurralde-kodea: {aldia: balioa}}, serie osoekin."""
    serieak = {}
    for lurraldea, aldia, balioa in adierazlea.balioak.filter(lurraldea__kodea__in=lurraldeak).values_list(
        "lurraldea__kodea", "aldia", "balioa"
    ):
        serieak.setdefault(lurraldea, {})[aldia] = balioa
    return serieak


def _txartela(txartela, adierazleak):
    """Txartel bat. Daturik gabeko lurraldeak ez dira agertzen."""
    eraldaketa = txartela["eraldaketa"]
    unitate_testua, errenkadak = "", []
    for lurraldea, kodea in txartela["adierazleak"].items():
        adierazlea = adierazleak.get(kodea)
        if adierazlea is None:  # administratzaileak katalogotik kendu du
            continue
        unitate_testua = unitatea(adierazlea, eraldaketa)
        seriea = eraldatu(_serieak(adierazlea, [lurraldea]).get(lurraldea, {}), adierazlea, eraldaketa)
        if seriea:
            aldia, balioa = list(seriea.items())[-1]
            errenkadak.append(
                {"lurraldea": lurraldea, "adierazlea": kodea, "aldia": aldia, "balioa": float(balioa)}
            )
    return {
        "kodea": txartela["kodea"],
        "izena": txartela["izena"],
        "unitatea": unitate_testua,
        "balioak": errenkadak,
    }
