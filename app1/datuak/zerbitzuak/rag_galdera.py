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
    "ES53": "Balear Uharte|Balearr|(?:Islas )?Baleares|Balearic Islands",
    "ES61": "Andaluzia|Andalucía|Andalusia|andalu[zc]", "ES62": "Murtzia|Murcia",
    "ES70": "Kanari|(?:Islas )?Canarias|Canary Islands",
}
# Adierazleak: ordena garrantzitsua da (zehatzenak lehenik)
ADIERAZLEAK = {
    "Gazteen langabezia-tasa": r"gazteen langabezia(?:[- ]tasa)?|(?:tasa de )?(?:paro|desempleo) juvenil"
                               r"|youth unemployment(?: rate)?",
    "Langabezia-tasa": r"langabezia(?:[- ]tasa)?|(?:tasa de )?(?:paro|desempleo)\b|unemployment(?: rate)?",
    "BPG biztanleko": r"BPG biztanleko|biztanleko BPG|PIB per c[aá]pita|PIB por habitante"
                      r"|GDP per capita|per capita GDP|\brich(?:er|est)?\b|\bric[oa]s?\b|aberats|\bpoor|\bpobre|txiro",
    "BPG": r"BPG|PIB\b|GDP\b",
    "Biztanleria": r"biztanle(?!ko)|habitantes|poblaci[oó]n|population|inhabitants",
}
_ADIERAZLEA = re.compile(
    "|".join(rf"(?P<a{i}>\b(?:{erroak})\w*)" for i, erroak in enumerate(ADIERAZLEAK.values())), re.IGNORECASE
)
_INFLAZIOA = re.compile(r"infla[zct]", re.IGNORECASE)
_HAZKUNDEA = re.compile(r"\b(?:haz[ik]|aldaketa|aldatu|crec|aument|variaci|gr[eo]w|increase|change)", re.IGNORECASE)
_METATUA = re.compile(r"metatu|acumulad|cumulative|accumulated", re.IGNORECASE)
# «¿Cuánto han subido los precios entre 2020 y 2025?» ere inflazio metatua da; etxebizitzarena, ez
_PREZIOAK = re.compile(
    r"\bprezio|\bprecios?\b|\bprices?\b|\b(?:IPC|KPI|CPI)(?:a|ak|aren)?\b|encarec|garesti"
    r"|bizitzaren kostu|coste de (?:la )?vida|cost of living",
    re.IGNORECASE,
)
_NOIZTIK = re.compile(r"\bdesde\b|\bsince\b|[0-9]{4}(?:e?tik)\b|geroztik", re.IGNORECASE)
# Bistan ez dagoena: kodeak erabakitzen du, LLMari galdetu gabe
_EZ_DAGOENA = re.compile(
    r"emakume|gizon|\bmujer|\bhombre|femenin|masculin|\b(?:wo)?men\b|\b(?:fe)?male\b"
    r"|\bzor\b|\bzorra|\bdeuda|\bdebt|etxebizitz|vivienda|\bhous(?:e|ing)",
    re.IGNORECASE,
)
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
    r"lurralde_mota|\bzein (?:hilabete|urte)|\bqué (?:mes(?:es)?|años?)\b|\bwhich (?:month|year)s?\b", re.IGNORECASE
)
# Bilakaerari buruzko galderek serie osoa behar dute, ez azken datua
_SERIEA = re.compile(
    r"bilakaer|seriea?\b|histor|joera|azken\w* .*(?:urte|hilabete|hiruhile)|evoluci|tendencia|[uú]ltim[oa]s"
    r"|evol[uv]|trend|\b(?:last|past) .*(?:years|months|quarters)|over time",
    re.IGNORECASE,
)
_BATEZBESTEKOA = re.compile(r"batez ?beste|\bmedia\b|\baverage\b", re.IGNORECASE)
# «Media de la UE», «EBko batezbestekoa»: EB27 lurraldearen balioa da, ez AVG
_EB_BATEZBESTEKOA = re.compile(
    r"\bmedia\s+(?:europea|de\s+la\s+(?:UE|Unión Europea))\b|\b(?:EU|European(?: Union)?)\s+average\b"
    r"|\b(?:EBko|Europar Batasuneko|Europako)\s+batez ?beste\w*",
    re.IGNORECASE,
)
_ZEIN_URTE = re.compile(r"\bzein urte|\bqué años?\b|\bwhich years?\b", re.IGNORECASE)
_BEHERAKADA = re.compile(
    r"\bbaj(?:ó|aron|ado)|\bcay|\bperd(?:ió|ieron)|\blost\b|\bfell\b|\bdecreas|jaitsi|galdu", re.IGNORECASE
)
_AZKEN_URTEAK = re.compile(
    r"azken\s+(?P<eu>[0-9]+)\s+urte|[uú]ltimos\s+(?P<es>[0-9]+)\s+años|\b(?:last|past)\s+(?P<en>[0-9]+)\s+years",
    re.IGNORECASE,
)
_URTEA = re.compile(r"\b(?:19|20)[0-9]{2}")
_HILABETEA_DU = re.compile(r"\([0-9]{4}-[0-9]{2}\)")
_HIRUHILEKOA = re.compile(r"hiruhile|trimestr|quarter|Q[1-4]", re.IGNORECASE)
_HILEKOA = re.compile(r"\bhil(?:abete|eko|ez)|\bmes(?:es)?\b|\bmensual|\bmonth|\([0-9]{4}-[0-9]{2}\)", re.IGNORECASE)
# «EBko herrialde», «comunidad autónoma»: lurralde-mota bat da, ez lurralde jakin bat
_HERRIALDEAK = re.compile(
    r"(?:\b(?:EBko|Europar Batasuneko)\s+)?(?:zein\s+)?\bherrialde\w*"
    r"|\bpa[ií]s(?:es)?\b(?!\s+(?:Vasco|Bajos))(?:\s+de\s+la\s+(?:UE|Unión Europea))?"
    r"|\b(?:EU|European(?: Union)?)\s+(?:country|countries)"
    r"|(?<!Basque )\b(?:country|countries)(?:\s+(?:in|of)\s+the\s+(?:EU|European Union))?\b",
    re.IGNORECASE,
)
_ERKIDEGOAK = re.compile(
    r"(?<!Valentziako )(?<!Autonomia )\berkidego\w*|\bcomunidad aut[oó]noma\b(?! de)|\bcomunidades(?: aut[oó]nomas)?\b"
    r"|\b(?:qué|cada|la) comunidad\b(?! aut[oó]noma| valenciana| foral| de)|\bregiones\b"
    r"|\b(?:autonomous )?communities\b|\bautonomous community\b|\bregions\b",
    re.IGNORECASE,
)


def ez_dago(galdera):
    """Bistak ez duen zerbait eskatzen du: sexua, zor publikoa edo etxebizitza."""
    return bool(_EZ_DAGOENA.search(galdera))


def adierazlea_ezaguna(prestatua):
    """Galderako adierazlea kodeak ezagutu du: LLMak ezin du «ez dago» erantzun."""
    return any(f"'{izena}'" in prestatua for izena in ADIERAZLEAK) or "Inflazio" in prestatua


def beharrezkoak(prestatua):
    """SQLak nahitaez izan behar dituenak: kodeak galderan ezagutu dituen adierazleak, lurraldeak eta urteak."""
    izenak = [*ADIERAZLEAK, *Lurraldea.objects.values_list("izena", flat=True)]
    galdera = prestatua.splitlines()[0]
    ezagunak = [izena for izena in izenak if f"'{izena}'" in galdera]
    if "lurralde_mota = " in galdera:
        ezagunak.append("lurralde_mota")
    return ezagunak + sorted(set(_URTEA.findall(galdera)))


def prestatu(galdera):
    """LLMak jasoko duen galdera, bistako izen eta aldi zehatzekin."""
    galdera, eb_batezbestekoa = _EB_BATEZBESTEKOA.subn("EU", _hilabeteak_gehitu(galdera))
    galdera = _ADIERAZLEA.sub(lambda a: f"'{list(ADIERAZLEAK)[int(a.lastgroup[1:])]}'", galdera)
    if _HERRIALDEAK.search(galdera) and not (eb_batezbestekoa or _BATEZBESTEKOA.search(galdera)):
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
    if maiztasuna := _maiztasuna(galdera, urterik):
        yield f"Iragazkia: maiztasuna = '{maiztasuna}'"
    if len(lurraldeak) > 1 and not (_INFLAZIOA.search(galdera) or _METATUA.search(galdera)):
        izenak = ", ".join(f"'{l.izena}'" for l in lurraldeak)
        yield f"Lurraldeak: lurraldea IN ({izenak}); errenkada bana, kenketarik eta AVGrik gabe"
    if urtea := _urte_bakarra(galdera, urteak):
        yield f"Aldia: aldia = '{urtea}'"
    adierazleak = sum(f"'{izena}'" in galdera for izena in ADIERAZLEAK) + bool(_INFLAZIOA.search(galdera))
    if adierazleak > 1:
        yield "Adierazle bat baino gehiago: kontsulta bakar batean, OR erabiliz"
    if azkenak := _AZKEN_URTEAK.search(galdera):
        yield f"Aldia: maiztasuna = 'urtekoa', ORDER BY aldia DESC LIMIT {azkenak[azkenak.lastgroup]}"
    if _BATEZBESTEKOA.search(galdera):
        yield "Batezbestekoa: AVG(balioa) AS balioa, aldia gabe, GROUP BY"
    mailakoa = "tasa'" not in galdera and not _INFLAZIOA.search(galdera)  # tasek ez dute aldaketaren zutaberik
    if mailakoa and _ZEIN.search(galdera) and _BEHERAKADA.search(galdera):
        yield "Beherakada: iragazi urte_arteko_aldaketa_pct < 0, ORDER BY aldia"
    if len(lurraldeak) > 1 and not (urterik or _SERIEA.search(galdera) or _HAZKUNDEA.search(galdera)):
        yield f"Aldia: azken urtea, {_azken_urtea(galdera)}; errenkada bat lurralde bakoitzeko"
    if "lurralde_mota" in galdera and not urteak:
        yield f"Aldia: adierazle horren azken urtea, {_azken_urtea(galdera)}"
    if len(lurraldeak) == 1 and not (
        urterik or _SERIEA.search(galdera) or _HAZKUNDEA.search(galdera) or _BAKARRA.search(galdera)
    ):
        yield "Aldia: azken datua bakarrik, ORDER BY aldia DESC LIMIT 1"
    if _ZEIN.search(galdera) and _BAKARRA.search(galdera) and not _ZENBAT.search(galdera):
        yield "Sailkapena: errenkada bakarra, ORDER BY balioa eta LIMIT 1"
    tartea = len(urteak) > 1 or (urteak and _NOIZTIK.search(galdera))
    if _METATUA.search(galdera) or (tartea and _PREZIOAK.search(galdera) and not _ETXEBIZITZA.search(galdera)):
        if all(_prezio_indizea(l, lurraldeak) == "KPI" for l in lurraldeak):
            yield "Inflazio metatua: 'KPI indizea' erabili, ez inflazio-tasa"
            if urteak and not _HILABETEA_DU.search(galdera):
                # Urteak bakarrik: lehenengoaren urtarriletik azkenaren abendura (edo azken datura)
                amaiera = f" AND aldia <= '{max(urteak)}-12'" if len(urteak) > 1 else ""
                yield (f"Aldiak: a.aldia = '{min(urteak)}-01', b.aldia = (SELECT MAX(aldia) FROM rag_datuak "
                       f"WHERE adierazlea = 'KPI indizea'{amaiera})")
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


def _azken_urtea(galdera):
    """Adierazle bakoitzak bere azken urtea du (BPG, 2024; langabezia, 2025): izena idatzita, LLMak ez ahazteko."""
    izenak = [izena for izena in ADIERAZLEAK if f"'{izena}'" in galdera]
    iragazkia = f"adierazlea = '{izenak[0]}'" if len(izenak) == 1 else "..."
    return f"aldia = (SELECT MAX(aldia) FROM rag_datuak WHERE {iragazkia} AND maiztasuna = 'urtekoa')"


def _urte_bakarra(galdera, urteak):
    """Urte oso bat bakarrik aipatzen bada, hori; hilabeteak, hiruhilekoak eta «2015etik» ez dira sartzen."""
    zatiak = (_HILEKOA, _HIRUHILEKOA, _NOIZTIK, _SERIEA, _METATUA, _ZEIN_URTE)
    return next(iter(urteak)) if len(urteak) == 1 and not any(z.search(galdera) for z in zatiak) else None


def _maiztasuna(galdera, urterik):
    """Langabeziak eta inflazioak bina maiztasun dituzte bistan: kodeak aukeratzen du, nahas ez daitezen."""
    inflazioa = _INFLAZIOA.search(galdera) and not _METATUA.search(galdera)
    if inflazioa and _HILEKOA.search(galdera):
        return "hilekoa"
    if "'Langabezia-tasa'" in galdera and _HIRUHILEKOA.search(galdera):
        return "hiruhilekoa"
    if (inflazioa or "'Langabezia-tasa'" in galdera) and (
        urterik or _SERIEA.search(galdera) or _BATEZBESTEKOA.search(galdera)
    ):
        return "urtekoa"
    return None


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
