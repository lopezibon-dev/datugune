"""Txata: eguneko muga, galdera erantzun eta TxatKontsulta-n erregistratu (EK-10, EK-19, EK-20)."""
import logging
import time

from django.utils import timezone

from datuak.models import Ezarpenak, TxatKontsulta

from . import rag

logger = logging.getLogger(__name__)

GALDERAREN_LUZERA = 300


def muga_gainditu_du(erabiltzailea):
    """Gaurko galderak TxatKontsulta-n zenbatzen dira. Administratzaileak ez du mugarik (Proba-txat)."""
    if erabiltzailea.is_staff:
        return False
    gaur = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return erabiltzailea.txat_kontsultak.filter(data__gte=gaur).count() >= Ezarpenak.lortu().txat_eguneko_muga


def azken_kontsultak(kopurua=10):
    """Azken galderak, berrienetik hasita (Meta.ordering), Kontrol-panelerako."""
    return TxatKontsulta.objects.select_related("erabiltzailea")[:kopurua]


def galdera_erantzun(erabiltzailea, galdera, llm=None):
    """Galdera erantzun eta erregistratu. (erantzuna, TxatKontsulta) itzultzen du.

    Hutsegiteak ere erregistratzen dira; xehetasunak zerbitzariko erregistrora bakarrik doaz.
    """
    hasiera = time.perf_counter()
    kontsulta = TxatKontsulta(erabiltzailea=erabiltzailea, galdera=galdera)
    try:
        emaitza = rag.galdetu(galdera, llm)
        kontsulta.sql_kodea = emaitza.sql
        kontsulta.emaitza = "\n".join(
            " | ".join(str(balioa) for balioa in errenkada.values()) for errenkada in emaitza.errenkadak
        )
        return emaitza.erantzuna, kontsulta
    except rag.RagErrorea as errorea:
        kontsulta.sql_kodea = errorea.sql
        logger.exception("Txatbotak ezin izan du galdera erantzun.")
        raise
    finally:
        kontsulta.erantzun_denbora = round(time.perf_counter() - hasiera, 2)
        kontsulta.save()
