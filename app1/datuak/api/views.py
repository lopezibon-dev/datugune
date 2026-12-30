"""REST APIaren ikuspegiak: eskaera egiaztatu, zerbitzuari deitu eta JSONa itzuli.

Guztiek tokena eskatzen dute (settings.py: REST_FRAMEWORK).
"""
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from datuak.models import Lurraldea
from datuak.zerbitzuak import kontsultak

from .serializers import BalioakEskaeraSerializer, LurraldeaSerializer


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
