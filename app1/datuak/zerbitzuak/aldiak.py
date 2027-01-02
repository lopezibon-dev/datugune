"""Aldiekin lan egiteko funtzioak. Aldia testua da: 2026, 2026-Q4 edo 2026-11."""
import re

from datuak.models import Adierazlea

Maiztasuna = Adierazlea.Maiztasuna

FORMATUAK = {
    Maiztasuna.URTEKOA: re.compile(r"[0-9]{4}"),
    Maiztasuna.HIRUHILEKOA: re.compile(r"[0-9]{4}-Q[1-4]"),
    Maiztasuna.HILEKOA: re.compile(r"[0-9]{4}-(0[1-9]|1[0-2])"),
}

# Urte batek zenbat aldi dituen
URTEKO_ALDIAK = {Maiztasuna.URTEKOA: 1, Maiztasuna.HIRUHILEKOA: 4, Maiztasuna.HILEKOA: 12}


def formatu_egokia_du(aldia, maiztasuna):
    return FORMATUAK[maiztasuna].fullmatch(aldia) is not None


def aurreko_aldia(aldia, maiztasuna, atzera=1):
    """Aldi bat, `atzera` aldi lehenago: ("2025-01", hilekoa, 1) -> "2024-12"."""
    if maiztasuna == Maiztasuna.URTEKOA:
        return f"{int(aldia) - atzera:04d}"
    urteko_aldiak = URTEKO_ALDIAK[maiztasuna]
    urtea, zatia = aldia.split("-")
    urtea, posizioa = divmod(int(urtea) * urteko_aldiak + int(zatia.lstrip("Q")) - 1 - atzera, urteko_aldiak)
    if maiztasuna == Maiztasuna.HIRUHILEKOA:
        return f"{urtea:04d}-Q{posizioa + 1}"
    return f"{urtea:04d}-{posizioa + 1:02d}"


HILABETEAK = [
    "urtarrila", "otsaila", "martxoa", "apirila", "maiatza", "ekaina",
    "uztaila", "abuztua", "iraila", "urria", "azaroa", "abendua",
]


def aldia_testuz(aldia):
    """Aldia euskaraz: "2024-10" -> "2024ko urria"; "2024-Q4" -> "2024ko 4. hiruhilekoa"; "2024" -> "2024"."""
    urtea, _, zatia = aldia.partition("-")
    if not zatia:
        return urtea
    # Hamarreko bakoitiak «hamar»-ez amaitzen dira (2010eko, 2030eko); 1 eta 5: bateko, bosteko
    zenbakia = int(urtea) % 100
    atzizkia = "eko" if zenbakia % 10 in (1, 5) or zenbakia % 20 == 10 else "ko"
    if zatia.startswith("Q"):
        return f"{urtea}{atzizkia} {zatia[1]}. hiruhilekoa"
    return f"{urtea}{atzizkia} {HILABETEAK[int(zatia) - 1]}"
