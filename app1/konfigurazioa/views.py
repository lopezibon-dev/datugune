"""Oinarrizko bistak."""
import logging

from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@require_GET
def osasuna(request):
    """Zerbitzuaren egoera: app1 martxan dago eta datu-basera konekta daiteke."""
    try:
        with connection.cursor() as kurtsorea:
            kurtsorea.execute("SELECT 1")
        datu_basea_ondo = True
    except Exception:
        # Errorea zerbitzarian erregistratzen da; bezeroari ez zaio xehetasunik ematen
        logger.exception("Osasun-egiaztapena: ezin da datu-basera konektatu")
        datu_basea_ondo = False

    return JsonResponse(
        {
            "egoera": "ondo" if datu_basea_ondo else "errorea",
            "datu_basea": "ondo" if datu_basea_ondo else "errorea",
        },
        status=200 if datu_basea_ondo else 503,
    )
