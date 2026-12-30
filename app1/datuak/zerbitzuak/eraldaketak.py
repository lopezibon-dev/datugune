"""Serie baten eraldaketak (NA-07, NA-09). Kontsultatzean kalkulatzen dira; ez dira gordetzen.

Arau bera guztientzat: lurralde bat, bi aldi, lerro bat. Seriea: {aldia: balioa}.
"""
from django.db import models

from datuak.models import Adierazlea

from .aldiak import URTEKO_ALDIAK, aurreko_aldia

Mota = Adierazlea.Mota


class Eraldaketa(models.TextChoices):
    URTE_ARTEKOA = "urte_artekoa", "Urte arteko aldakuntza"
    AURREKOAREKIKO = "aurrekoarekiko", "Aurreko aldiarekiko aldakuntza"
    OINARRIA_100 = "oinarria100", "100 oinarria"
    METATUA = "metatua", "Inflazio metatua"


# Adierazlea.mota -> onartzen dituen eraldaketak
BAIMENDUAK = {
    Mota.MAILA: [Eraldaketa.URTE_ARTEKOA, Eraldaketa.AURREKOAREKIKO, Eraldaketa.OINARRIA_100],
    Mota.INDIZEA: [
        Eraldaketa.URTE_ARTEKOA,
        Eraldaketa.AURREKOAREKIKO,
        Eraldaketa.OINARRIA_100,
        Eraldaketa.METATUA,
    ],
    Mota.TASA: [Eraldaketa.URTE_ARTEKOA, Eraldaketa.AURREKOAREKIKO],
}


def unitatea(adierazlea, eraldaketa=None):
    """Emaitzaren unitatea: eraldaketak adierazlearen unitatea aldatzen du."""
    if eraldaketa is None:
        return adierazlea.unitatea
    if eraldaketa == Eraldaketa.OINARRIA_100:
        return "indizea (hasiera = 100)"
    return "puntu" if adierazlea.mota == Mota.TASA else "%"


def eraldatu(seriea, adierazlea, eraldaketa=None, hasiera_aldia=None, amaiera_aldia=None):
    """Tarteko balioak, eraldatuta eta aldiaren arabera ordenatuta.

    Serie osoa jasotzen du, tartearen aurreko aldiak ere behar direlako (adib. urte arteko aldakuntzarako).
    Kalkulatu ezin diren aldiak (konparatzeko baliorik gabe) ez dira itzultzen.
    """
    tartea = [
        aldia
        for aldia in sorted(seriea)
        if (not hasiera_aldia or aldia >= hasiera_aldia) and (not amaiera_aldia or aldia <= amaiera_aldia)
    ]
    if eraldaketa is None:
        return {aldia: seriea[aldia] for aldia in tartea}

    emaitza = {}
    for aldia in tartea:
        oinarria = seriea.get(_oinarri_aldia(aldia, tartea[0], adierazlea.maiztasuna, eraldaketa))
        balioa = _kalkulatu(seriea[aldia], oinarria, adierazlea.mota, eraldaketa)
        if balioa is not None:
            emaitza[aldia] = round(balioa, 2)
    return emaitza


def _oinarri_aldia(aldia, lehen_aldia, maiztasuna, eraldaketa):
    """Balioa zein aldirekin konparatzen den."""
    if eraldaketa == Eraldaketa.URTE_ARTEKOA:
        return aurreko_aldia(aldia, maiztasuna, URTEKO_ALDIAK[maiztasuna])
    if eraldaketa == Eraldaketa.AURREKOAREKIKO:
        return aurreko_aldia(aldia, maiztasuna)
    return lehen_aldia


def _kalkulatu(balioa, oinarria, mota, eraldaketa):
    if oinarria is None:
        return None
    if mota == Mota.TASA:  # dagoeneko ehunekoa da: kendu, ez zatitu
        return balioa - oinarria
    if not oinarria:
        return None
    if eraldaketa == Eraldaketa.OINARRIA_100:
        return balioa / oinarria * 100
    return (balioa / oinarria - 1) * 100
