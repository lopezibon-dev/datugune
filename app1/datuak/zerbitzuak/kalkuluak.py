"""Adierazle kalkulatuen funtzioak (NA-06). Bakoitzak jatorriak jaso eta serie berria itzultzen du.

Seriea: {(lurraldea_id, aldia): balioa}. Jatorriak kodearen bidez datoz: {"bpg": seriea, ...}.
"""
from decimal import Decimal

MILIOIA = Decimal(1_000_000)
HIRUHILEKOAK = ("Q1", "Q2", "Q3", "Q4")


def bpg_biztanleko(jatorriak):
    """BPG (milioi euro) / biztanleria, eurotan. Bi datuak dituzten lurralde eta aldiak bakarrik."""
    biztanleria = jatorriak["biztanleria"]
    return {
        gakoa: bpg * MILIOIA / biztanleria[gakoa]
        for gakoa, bpg in jatorriak["bpg"].items()
        if biztanleria.get(gakoa)
    }


def urteko_batez_bestekoa(jatorriak):
    """Hiruhileko serie bakar baten urteko batez bestekoa, lau hiruhilekoak dituzten urteekin bakarrik."""
    (hiruhilekoa,) = jatorriak.values()
    emaitza = {}
    for lurraldea_id, urtea in {(lurraldea_id, aldia[:4]) for lurraldea_id, aldia in hiruhilekoa}:
        balioak = [hiruhilekoa.get((lurraldea_id, f"{urtea}-{hiruhilekoa_kodea}")) for hiruhilekoa_kodea in HIRUHILEKOAK]
        if None not in balioak:
            emaitza[lurraldea_id, urtea] = sum(balioak) / len(balioak)
    return emaitza


# Adierazlea.kalkulua eremuaren balioa -> funtzioa
KALKULUAK = {
    "bpg_biztanleko": bpg_biztanleko,
    "urteko_batez_bestekoa": urteko_batez_bestekoa,
}
