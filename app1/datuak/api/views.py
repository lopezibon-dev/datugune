"""REST APIaren ikuspegiak: eskaera egiaztatu, zerbitzuari deitu eta JSONa itzuli.

Guztiek tokena eskatzen dute (settings.py: REST_FRAMEWORK).
"""
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import BaseThrottle

from datuak.models import Lurraldea
from datuak.zerbitzuak import kontsultak
from datuak.zerbitzuak.rag import RagErrorea
from datuak.zerbitzuak.txata import galdera_erantzun, muga_gainditu_du

from .serializers import BalioakEskaeraSerializer, LurraldeaSerializer, TxatEskaeraSerializer


class EgunekoMuga(BaseThrottle):
    """Ikasle bakoitzaren eguneko galdera-muga. Gaindituta, DRFk 429 itzultzen du, LLMari deitu gabe."""

    def allow_request(self, request, view):
        return not muga_gainditu_du(request.user)


@api_view(["GET"])
def katalogoa(request):
    return Response(kontsultak.katalogoa())


@api_view(["GET"])
def lurraldeak(request):
    return Response(LurraldeaSerializer(Lurraldea.objects.all(), many=True).data)


@api_view(["GET"])
def balioak(request):
    eskaera = BalioakEskaeraSerializer(data=request.query_params)
    eskaera.is_valid(raise_exception=True)
    return Response(kontsultak.balioak(**eskaera.validated_data))


@api_view(["GET"])
def hasiera(request):
    return Response(kontsultak.hasierako_txartelak())


@api_view(["GET"])
def lurralde_fitxa(request, kodea):
    return Response(kontsultak.lurralde_fitxa(get_object_or_404(Lurraldea, kodea=kodea)))


@api_view(["POST"])
@throttle_classes([EgunekoMuga])
def txat(request):
    eskaera = TxatEskaeraSerializer(data=request.data)
    eskaera.is_valid(raise_exception=True)
    try:
        erantzuna, _ = galdera_erantzun(request.user, eskaera.validated_data["galdera"])
    except RagErrorea:
        return Response(
            {"detail": "Txatbotak ezin izan du galdera erantzun. Saiatu geroago edo idatzi beste modu batera."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return Response({"erantzuna": erantzuna})
