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
