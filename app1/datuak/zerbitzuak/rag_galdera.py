"""Galdera prestatu LLMari bidali aurretik: izenak eta aldiak kodeak ezagutzen ditu, ez LLMak.

Groq-ekin egindako probetan, LLMak huts egiten zuen hilabeteak, izenak eta KPI/KPIH aukeratzean. Horregatik,
galderako hitzak bistako balioekin ordezten dira, euskaraz, gaztelaniaz eta ingelesez:
«paro juvenil de Cataluña en 2024» -> «'Gazteen langabezia-tasa' de 'Katalunia' en 2024».
"""
import re

from datuak.models import Lurraldea

# Hilabeteen erroak: euskaraz (deklinatuta), gaztelaniaz eta ingelesez
HILABETEAK = [
    "urtarril|enero|january", "otsail|febrero|february", "martxo|marzo|march", "apiril|abril|april",
    "maiatz|mayo|may", "ekain|junio|june", "uztail|julio|july", "abuztu|agosto|august",
    "irail|septiembre|september", "urri|octubre|october", "azaro|noviembre|november", "abendu|diciembre|december",
]
_HILABETEA = "|".join(f"(?P<h{i}>{erroak})" for i, erroak in enumerate(HILABETEAK, 1))
_HILABETE_PATROIAK = [
    re.compile(rf"\b(?P<urtea>[0-9]{{4}})e?ko\s+(?:{_HILABETEA})\w*", re.IGNORECASE),  # 2022ko urrian
    re.compile(rf"\b(?:{_HILABETEA})\s+(?:del?\s+)?(?P<urtea>[0-9]{{4}})\b", re.IGNORECASE),  # octubre de 2022
]

# Lurraldeen izenen erroak, kodearen arabera (izena eta herritarrena). Hemen ez dagoena katalogoko izenarekin bilatzen da
LURRALDEAK = {
    "EU27_2020": "Europar Batasun|EB(?:27|ko|n|k|ren|rekin)?\\b|Unión Europea|UE\\b|European Union|EU\\b",
    "DE": "Alem[aá]n|German",
    "AT": "Austria|austr[ií]ac",
    "BE": "Belgika|Bélgica|Belgium|belga|Belgian",
    "BG": "Bulgaria",
    "DK": "Danimarka|Dinamarca|Denmark|dan[eé]s|Danish", "RO": "Errumani|Ruman[ií]a|Romania",
    "SK": "Eslovaki|Eslovaquia|Slovakia", "SI": "Esloveni|Slovenia", "ES": "Espaini|España|Spain|español|Spanish",
    "EE": "Estonia",
    "FI": "Finlandi|Finland|finland[eé]s|Finnish",
    "FR": "Frantzia|Francia|France|franc[eé]s|French",
    "EL": "Grezia|Grecia|Greece|grieg|Greek",
    "NL": "Herbeher|Países Bajos|Holanda|Netherlands|holand[eé]s|neerland[eé]s|Dutch",
    "HU": "Hungari|Hungría|Hungary",
    "IE": "Irlanda|Ireland|irland[eé]s|Irish",
    "IT": "Italia|Italy", "HR": "Kroazia|Croacia|Croatia", "LV": "Letonia|Latvia", "LT": "Lituania|Lithuania",
    "LU": "Luxenburgo|Luxemburgo|Luxembourg", "MT": "Malta", "PL": "Polonia|Poland|polac|Polish", "PT": "Portug",
    "SE": "Suedia|Suecia|Sweden|suec[oa]|Swedish",
    "CZ": "Txeki|Chequia|República Checa|Czech",
    "CY": "Zipre|Chipre|Cyprus",
    "ES11": "Galizia|Galicia|galleg", "ES12": "Asturias", "ES13": "Kantabria|Cantabria",
    "ES21": "Euskadi|Euskal Autonomia|País Vasco|Basque Country|vasc[oa]|Basque", "ES22": "Nafarroa|Navarr",
    "ES23": "Errioxa|La Rioja|Rioja", "ES24": "Aragoi|Aragón|Aragon", "ES30": "Madril|Madrid|madrileñ",
    "ES41": "Gaztela eta Leon|Castilla y León|Castile and Le[oó]n",
    "ES42": "Gaztela-Mantxa|Castilla-La Mancha|Castilla La Mancha|Castile-La Mancha",
    "ES43": "Extremadura", "ES51": "Katalunia|Cataluña|Catalonia|catal[aá]n",
    "ES52": "Valentziako Erkidego|Valentzia|Comunidad Valenciana|Comunitat Valenciana|Valencia",
    "ES53": "Balear Uharte|Balearrak|(?:Islas )?Baleares|Balearic Islands",
    "ES61": "Andaluzia|Andalucía|Andalusia|andalu[zc]", "ES62": "Murtzia|Murcia",
    "ES70": "Kanari|(?:Islas )?Canarias|Canary Islands",
}
# Adierazleak: ordena garrantzitsua da (zehatzenak lehenik)
ADIERAZLEAK = {
    "Gazteen langabezia-tasa": r"gazteen langabezia(?:[- ]tasa)?|(?:tasa de )?(?:paro|desempleo) juvenil"
                               r"|youth unemployment(?: rate)?",
    "Langabezia-tasa": r"langabezia(?:[- ]tasa)?|(?:tasa de )?(?:paro|desempleo)\b|unemployment(?: rate)?",
    "BPG biztanleko": r"BPG biztanleko|biztanleko BPG|PIB per c[aá]pita|PIB por habitante"
                      r"|GDP per capita|per capita GDP",
    "BPG": r"BPG|PIB\b|GDP\b",
    "Biztanleria": r"biztanleria|poblaci[oó]n|population",
}
_ADIERAZLEA = re.compile(
    "|".join(rf"(?P<a{i}>\b(?:{erroak})\w*)" for i, erroak in enumerate(ADIERAZLEAK.values())), re.IGNORECASE
)
_INFLAZIOA = re.compile(r"infla[zct]", re.IGNORECASE)
_HAZKUNDEA = re.compile(r"\b(?:haz[ik]|aldaketa|aldatu|crec|aument|variaci|gr[eo]w|increase|change)", re.IGNORECASE)
_METATUA = re.compile(r"metatu|acumulad|cumulative|accumulated", re.IGNORECASE)
# «¿Cuánto han subido los precios entre 2020 y 2025?» ere inflazio metatua da; etxebizitzarena, ez
_PREZIOAK = re.compile(r"\bprezio|\bprecios?\b|\bprices?\b", re.IGNORECASE)
_ETXEBIZITZA = re.compile(r"etxebizitz|vivienda|hous(?:e|ing)", re.IGNORECASE)
# «Zein hilabetetan / erkidegotan ... handiena?»: errenkada bakarra; «zein hiru ... handienak»: ez
_BAKARRA = re.compile(
    r"\b(?:handiena|altuena|txikiena|baxuena|mayor|menor|más alt[ao]|más baj[ao]|highest|lowest|largest|smallest)\b",
    re.IGNORECASE,
)
_ZENBAT = re.compile(
    r"\b(?:bi|hiru|lau|bost|hamar|dos|tres|cuatro|cinco|diez|two|three|four|five|ten|10|[2-9])\b",
    re.IGNORECASE,
)
_ZEIN = re.compile(
    r"lurralde_mota|\bzein (?:hilabete|urte)|\bqué (?:mes|año)\b|\bwhich (?:month|year)\b", re.IGNORECASE
)
# Bilakaerari buruzko galderek serie osoa behar dute, ez azken datua
_SERIEA = re.compile(
    r"bilakaer|seriea?\b|histor|joera|azken\w* .*(?:urte|hilabete|hiruhile)|evoluci|tendencia|[uú]ltim[oa]s"
    r"|evol[uv]|trend|\b(?:last|past) .*(?:years|months|quarters)|over time",
    re.IGNORECASE,
)
_BATEZBESTEKOA = re.compile(r"batez ?beste|\bmedia\b|\baverage\b", re.IGNORECASE)
_URTEA = re.compile(r"\b(?:19|20)[0-9]{2}")
_HIRUHILEKOA = re.compile(r"hiruhile|trimestr|quarter|Q[1-4]", re.IGNORECASE)
# «EBko herrialde», «comunidad autónoma»: lurralde-mota bat da, ez lurralde jakin bat
_HERRIALDEAK = re.compile(
    r"(?:\b(?:EBko|Europar Batasuneko)\s+)?(?:zein\s+)?\bherrialde\w*"
    r"|\bpa[ií]s(?:es)?\b(?!\s+(?:Vasco|Bajos))(?:\s+de\s+la\s+(?:UE|Unión Europea))?"
    r"|\b(?:EU|European(?: Union)?)\s+(?:country|countries)"
    r"|(?<!Basque )\b(?:country|countries)(?:\s+(?:in|of)\s+the\s+(?:EU|European Union))?\b",
    re.IGNORECASE,
)
_ERKIDEGOAK = re.compile(
    r"(?<!Valentziako )(?<!Autonomia )\berkidego\w*|\bcomunidad(?:es)? aut[oó]nomas?\b(?! de)"
    r"|\bautonomous communit(?:y|ies)\b",
    re.IGNORECASE,
)


def prestatu(galdera):
    """LLMak jasoko duen galdera, bistako izen eta aldi zehatzekin."""
    galdera = _hilabeteak_gehitu(galdera)
    galdera = _ADIERAZLEA.sub(lambda a: f"'{list(ADIERAZLEAK)[int(a.lastgroup[1:])]}'", galdera)
    if _HERRIALDEAK.search(galdera) and not _BATEZBESTEKOA.search(galdera):
        # «Zein herrialdek du EBn...?»: EB multzoa da hor, ez EB27 lurraldea
        galdera = re.sub(rf"\b(?:{LURRALDEAK['EU27_2020']})\w*", "", _HERRIALDEAK.sub("herrialde", galdera))
    galdera = _HERRIALDEAK.sub("lurralde_mota = 'herrialdea'", galdera)
    galdera = _ERKIDEGOAK.sub("lurralde_mota = 'erkidegoa'", galdera)
    galdera, lurraldeak = _lurraldeak_ordeztu(galdera)
    return "\n".join([galdera, *_oharrak(galdera, lurraldeak)])


def _oharrak(galdera, lurraldeak):
    """LLMak asmatu behar ez dituen erabakiak: maiztasuna, aldaketaren zutabea eta KPI edo KPIH."""
    urteak = set(_URTEA.findall(galdera))
    urterik = urteak or _ZEIN.search(galdera)
    if "'Langabezia-tasa'" in galdera and urterik and not _HIRUHILEKOA.search(galdera):
        yield "Iragazkia: maiztasuna = 'urtekoa'"
    if "lurralde_mota" in galdera and not urteak:
        yield "Aldia: adierazle horren azken urtea, aldia = (SELECT MAX(aldia) ... AND maiztasuna = 'urtekoa')"
    if len(lurraldeak) == 1 and not (
        urterik or _SERIEA.search(galdera) or _HAZKUNDEA.search(galdera) or _BAKARRA.search(galdera)
    ):
        yield "Aldia: azken datua bakarrik, ORDER BY aldia DESC LIMIT 1"
    if _ZEIN.search(galdera) and _BAKARRA.search(galdera) and not _ZENBAT.search(galdera):
        yield "Sailkapena: errenkada bakarra, ORDER BY balioa eta LIMIT 1"
    if _METATUA.search(galdera) or (len(urteak) > 1 and _PREZIOAK.search(galdera) and not _ETXEBIZITZA.search(galdera)):
        if all(_prezio_indizea(l, lurraldeak) == "KPI" for l in lurraldeak):
            yield "Inflazio metatua: 'KPI indizea' erabili, ez inflazio-tasa"
        else:
            yield "Inflazio metatuaren daturik ez dago lurralde horietarako: itzuli EZ_DAGO"
    elif _INFLAZIOA.search(galdera):
        if lurraldeak:
            bikoteak = ", ".join(
                f"('Inflazio-tasa ({_prezio_indizea(l, lurraldeak)})', '{l.izena}')" for l in lurraldeak
            )
            yield f"Inflazio-tasaren iragazkia: (adierazlea, lurraldea) IN ({bikoteak})"
        else:
            indizea = "KPIH" if "'herrialdea'" in galdera else "KPI"
            yield f"Inflazio-tasaren iragazkia: adierazlea = 'Inflazio-tasa ({indizea})'"
    elif _HAZKUNDEA.search(galdera) and len(urteak) > 1 and "tasa'" not in galdera:
        yield "Aldaketa bi aldiren artean: inflazio metatuaren adibidea bezala, adierazle honekin (aldaketa_pct)"
    elif _HAZKUNDEA.search(galdera) and len(urteak) == 1:
        yield "Aldaketa: irakurri urte_arteko_aldaketa_pct zutabea, ez kalkulatu"


def _hilabeteak_gehitu(galdera):
    def aldia_gehitu(aurkitua):
        hilabetea = next(int(izena[1:]) for izena, t in aurkitua.groupdict().items() if izena != "urtea" and t)
        return f"{aurkitua[0]} ({aurkitua['urtea']}-{hilabetea:02d})"

    for patroia in _HILABETE_PATROIAK:
        galdera = patroia.sub(aldia_gehitu, galdera)
    return galdera


def _lurraldeak_ordeztu(galdera):
    """(galdera, aipatutako lurraldeak): lurralde bakoitza bistako izenarekin."""
    aipatuak = []
    for lurraldea in Lurraldea.objects.all():
        erroak = LURRALDEAK.get(lurraldea.kodea, re.escape(lurraldea.izena))
        # Komatxo artekoa ordeztuta dago jada
        galdera, kopurua = re.subn(
            rf"(?<!')\b(?:{erroak})\w*(?:'s\b)?",
            lambda _, izena=lurraldea.izena: f"'{izena}'",
            galdera,
            flags=re.IGNORECASE,
        )
        if kopurua:
            aipatuak.append(lurraldea)
    return galdera, aipatuak


def _prezio_indizea(lurraldea, aipatuak):
    """KPI erkidegoetarako eta Espainiarako; KPIH gainerakoetarako, eta Espainiarako haiekin alderatzean."""
    if lurraldea.maila == Lurraldea.Maila.ERKIDEGOA:
        return "KPI"
    if lurraldea.kodea == "ES":
        erkidegorik = any(l.maila == Lurraldea.Maila.ERKIDEGOA for l in aipatuak)
        return "KPI" if erkidegorik or len(aipatuak) == 1 else "KPIH"
    return "KPIH"
