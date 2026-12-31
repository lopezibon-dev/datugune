"""Kontrol-panela (EK-14, EK-15 eta EK-19): administratzaileak bakarrik, zerbitzu-geruzari deituta."""
from django.conf import settings
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from .forms import ProbaTxatForm
from .models import Inportazioa
from .zerbitzuak.inportazioa import azken_inportazioak, daturik_dago, inportatu_guztiak, karga_osoaren_zain
from .zerbitzuak.rag import RagErrorea
from .zerbitzuak.txat import azken_kontsultak, galdera_erantzun


@require_http_methods(["GET", "POST"])
@staff_member_required
def kontrol_panela(request):
    """GET: panela. POST: Proba-txaten galdera, eta panela erantzunarekin."""
    formularioa = ProbaTxatForm(request.POST or None)
    proba = _galdetu(request.user, formularioa.cleaned_data["galdera"]) if formularioa.is_valid() else None
    testuingurua = {
        "inportazioak": azken_inportazioak(),
        "karga_osoaren_zain": karga_osoaren_zain(),
        "daturik_dago": daturik_dago(),
        "formularioa": formularioa,
        "proba": proba,
        "txat_simulatua": settings.RAG_MODO != "groq",
        "kontsultak": azken_kontsultak(),
    }
    return render(request, "datuak/kontrol_panela.html", testuingurua)


def _galdetu(erabiltzailea, galdera):
    """Proba-txaten emaitza, txantiloirako. Hutsegitean ere, sortutako SQLa erakusten da (sortu bada)."""
    try:
        erantzuna, kontsulta = galdera_erantzun(erabiltzailea, galdera)
    except RagErrorea as errorea:
        return {"errorea": True, "sql": errorea.sql}
    return {
        "erantzuna": erantzuna,
        "sql": kontsulta.sql_kodea,
        "emaitza": kontsulta.emaitza,
        "denbora": kontsulta.erantzun_denbora,
    }


@require_POST
@staff_member_required
def inportatu(request):
    """«Eguneratu orain» eta «Kargatu datu guztiak». Amaitzean, panelera itzultzen da, emaitzaren mezuekin."""
    osoa = request.POST.get("modua") == Inportazioa.Modua.OSOA
    inportazioak = inportatu_guztiak(Inportazioa.Modua.OSOA if osoa else Inportazioa.Modua.INKREMENTALA)
    for inportazioa in inportazioak:
        if inportazioa.egoera == Inportazioa.Egoera.ONDO:
            messages.success(request, f"{inportazioa.iturria}: ondo ({inportazioa.errenkada_kopurua} errenkada).")
        else:
            messages.error(
                request, f"{inportazioa.iturria}: inportazioak huts egin du. Xehetasuna, zerbitzariko erregistroan."
            )
    if not inportazioak:
        messages.warning(request, "Ez da ezer inportatu: kargatu katalogoa eta egin karga osoa.")
    return redirect("kontrol-panela")
