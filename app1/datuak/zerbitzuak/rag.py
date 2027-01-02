"""RAG Text-to-SQL: galdera -> SQLa (LLM) -> errenkadak (MySQL) -> erantzuna (kodea).

LLMak rag_datuak bista bakarrik ikusten du, eta SQLa irakurtzeko soilik den erabiltzaileak exekutatzen du.
"""
import re
from dataclasses import dataclass, field
from functools import cache

from django.conf import settings
from llama_index.core import MockEmbedding, SQLDatabase
from llama_index.core.llms import CompletionResponse, MockLLM
from llama_index.core.query_engine import NLSQLTableQueryEngine
from llama_index.llms.groq import Groq
from sqlalchemy import create_engine

from .aldiak import aldia_testuz
from .rag_galdera import ADIERAZLEAK, adierazlea_ezaguna, beharrezkoak, ez_dago, prestatu
from .rag_testuak import BISTA, EZ_DAGO, SQL_PROMPTA, SQL_PROMPTA_BADA, TESTUINGURUA

# Gehiago badira, erabiltzailea Esploratzailera bidaltzen da
GEHIENEZKO_ERRENKADAK = 300
GEHIENEZKO_SEGUNDOAK = 5
# Honaino, errenkada guztiak idazten dira; hortik gora, serieen laburpena
KODEAREN_ERRENKADAK = 12

DATURIK_EZ = "Ez dago daturik galdera horretarako. Begiratu adierazleen katalogoa, zer datu dauden ikusteko."
ERRENKADA_GEHIEGI = "Emaitzak datu gehiegi ditu hemen laburtzeko. Erabili Esploratzailea serie osoa ikusteko."


class RagErrorea(Exception):
    """Ezin izan da galdera erantzun. `sql` sortutako kontsulta da, sortu bada."""

    def __init__(self, mezua, sql=""):
        super().__init__(mezua)
        self.sql = sql


@dataclass
class RagErantzuna:
    erantzuna: str
    sql: str
    errenkadak: list = field(default_factory=list)


class LlmSimulatua(MockLLM):
    """Groq-en ordezkoa testetarako eta garapenerako: beti SQL bera itzultzen du."""

    sql: str = (
        f"SELECT adierazlea, lurraldea, aldia, balioa, unitatea, iturria FROM {BISTA} "
        "WHERE adierazlea = 'Langabezia-tasa' AND lurraldea = 'Euskadi' AND maiztasuna = 'urtekoa' "
        "ORDER BY aldia DESC LIMIT 1"
    )

    def __init__(self, sql=None):
        super().__init__()
        if sql is not None:
            self.sql = sql

    def complete(self, prompt, formatted=False, **kwargs):
        return CompletionResponse(text=self.sql)


def sortu_llm():
    if settings.RAG_MODO != "groq":
        return LlmSimulatua()
    return Groq(
        model="openai/gpt-oss-120b",
        api_key=settings.GROQ_API_KEY,
        temperature=0,
        timeout=30,
        max_retries=1,
        additional_kwargs={"reasoning_effort": "low"},
    )


def galdetu(galdera, llm=None):
    """Galdera bati erantzuten dio. Edozein hutsegite RagErrorea bihurtzen da."""
    sql = ""
    try:
        prestatua = prestatu(galdera)
        if ez_dago(galdera) or EZ_DAGO in prestatua:
            return RagErantzuna(DATURIK_EZ, "")
        llm = llm or sortu_llm()
        sql = _sortu_sql(prestatua, llm)
        try:
            errenkadak = _egiaztatu_eta_exekutatu(sql, prestatua)
        except Exception as errorea:
            # Aukera bakarra zuzentzeko: eskaera bat gehiago, huts egindakoetan bakarrik
            sql = _sortu_sql(f"{prestatua}\nAurreko SQLa: {sql}\nErrorea: {_labur(errorea)}\nZuzendu SQLa.", llm)
            errenkadak = _egiaztatu_eta_exekutatu(sql, prestatua)
        if errenkadak is None:
            return RagErantzuna(DATURIK_EZ, "")
        return RagErantzuna(_idatzi(errenkadak, sql), sql, errenkadak)
    except Exception as errorea:
        raise RagErrorea("Ezin izan da galdera erantzun.", sql) from errorea


@cache
def _datu_basea(url):
    motorra = create_engine(
        url,
        pool_pre_ping=True,
        connect_args={
            "multi_statements": False,
            # Bigarren babesa: irakurketa soilik, eta kontsulta luzeegiak eten
            "init_command": "SET SESSION transaction_read_only = 1, "
            f"SESSION max_execution_time = {GEHIENEZKO_SEGUNDOAK * 1000}",
        },
    )
    return SQLDatabase(motorra, include_tables=[BISTA], view_support=True)


def _sortu_sql(prestatua, llm):
    """LLMaren dei bakarra: SQLa idatzi, exekutatu gabe. Izenak eta aldiak lehenago prestatzen dira (rag_galdera)."""
    motorra = NLSQLTableQueryEngine(
        sql_database=_datu_basea(settings.RAG_DB_URL),
        tables=[BISTA],
        llm=llm,
        embed_model=MockEmbedding(embed_dim=1),
        context_query_kwargs={BISTA: TESTUINGURUA},
        text_to_sql_prompt=SQL_PROMPTA_BADA if adierazlea_ezaguna(prestatua) else SQL_PROMPTA,
        synthesize_response=False,
        sql_only=True,
    )
    return motorra.query(prestatua).metadata["sql_query"]


def _labur(errorea):
    return str(getattr(errorea, "orig", None) or errorea)[:200]


def _egiaztatu_eta_exekutatu(sql, prestatua):
    """Errenkadak; None, LLMak daturik ez dagoela badio."""
    if sql.strip("`'\"; ") == EZ_DAGO:
        return None
    if ";" in sql.strip().rstrip(";"):
        raise ValueError("Kontsulta bakarra behar da.")
    if "Inflazio-tasa" in sql and re.search(r"balioa\s*/", sql):
        raise ValueError("Inflazio-tasak ezin dira zatitu: 'KPI indizea' behar da.")
    if settings.RAG_MODO == "groq":  # LLM simulatuak SQL bera itzultzen du beti: ez dator bat galderarekin
        _egiaztatu_izenak(sql, prestatua)
    return _exekutatu(sql)


def _egiaztatu_izenak(sql, prestatua):
    """SQLak kodeak ezagututako izenak, urteak eta maiztasuna izan behar ditu; bestela, beste datu bat emango luke."""
    falta = [hitza for hitza in beharrezkoak(prestatua) if hitza not in sql]
    if falta:
        raise ValueError(f"SQLan falta da: {', '.join(falta)}")
    maiztasuna = re.search(r"Iragazkia: (maiztasuna = '\w+')", prestatua)
    if maiztasuna and maiztasuna[1] not in sql and not re.search(r"aldia\s*(?:=|IN|LIKE)\s*\(?'", sql):
        raise ValueError(f"SQLan falta da: {maiztasuna[1]}")


def _exekutatu(sql):
    """Errenkadak, hiztegi gisa. Muga gaindituta ere, bat gehiago bakarrik irakurtzen da."""
    if not sql.lower().startswith(("select", "with")):
        raise ValueError("SELECT kontsultak bakarrik onartzen dira.")
    with _datu_basea(settings.RAG_DB_URL).engine.connect() as konexioa:
        # exec_driver_sql-ek ez ditu «:» ikurrak parametrotzat hartzen
        emaitza = konexioa.execution_options(no_parameters=True).exec_driver_sql(sql)
        return [dict(errenkada) for errenkada in emaitza.mappings().fetchmany(GEHIENEZKO_ERRENKADAK + 1)]


def _idatzi(errenkadak, sql):
    """Erantzuna kodeak idazten du beti: errenkadak banan-banan, edo serie luzeen laburpena."""
    if not any(_zenbakiak(errenkada) for errenkada in errenkadak):
        return DATURIK_EZ
    if len(errenkadak) > GEHIENEZKO_ERRENKADAK:
        return ERRENKADA_GEHIEGI
    errenkadak = [_aldaketari_izena_jarri(errenkada, sql) for errenkada in errenkadak]
    # Aldi bakarreko zerrendak (herrialdeak...) osorik: izenak dira erantzuna
    if len(errenkadak) <= KODEAREN_ERRENKADAK or len({errenkada.get("aldia") for errenkada in errenkadak}) == 1:
        erantzuna = _errenkadak_testuz(errenkadak)
    else:
        erantzuna = _serieak_testuz(errenkadak)
    iturriak = sorted({errenkada["iturria"] for errenkada in errenkadak if errenkada.get("iturria")})
    return f"{erantzuna} Iturria: {', '.join(iturriak)}." if iturriak else erantzuna


def _aldaketari_izena_jarri(errenkada, sql):
    """Bi aldiren arteko aldaketaren zutabeari LLMak nahi duen izena jartzen dio: hemen, beti berdina."""
    if sum(map(_aldia_da, errenkada)) < 2:
        return errenkada
    adierazlea = next((izena for izena in ADIERAZLEAK if f"'{izena}'" in sql), "")
    izena = "inflazio metatua_pct" if "'KPI indizea'" in sql else f"{adierazlea} aldaketa_pct".strip()
    return {
        izena if z.endswith("_pct") and z != "urte_arteko_aldaketa_pct" else z: balioa
        for z, balioa in errenkada.items()
    }


TESTU_ZUTABEAK = {"adierazlea", "unitatea", "maiztasuna", "lurraldea", "lurralde_mota", "iturria"}


def _aldia_da(zutabea):
    return "aldia" in zutabea


def _zenbakiak(errenkada):
    """Zenbakizko zutabeak: testuzkoak eta aldiak ez direnak, hutsik daudenak kenduta."""
    return {z: b for z, b in errenkada.items() if b is not None and z not in TESTU_ZUTABEAK and not _aldia_da(z)}


def _zenbakia_testuz(balioa, unitatea=""):
    """1234567.5 -> «1.234.567,5»; ehunekoetan ikurra aurretik doa: «% 2,93»."""
    if balioa is None:
        return "daturik ez"
    if isinstance(balioa, str):
        return balioa
    testua = f"{balioa:,.2f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,"))
    return f"% {testua}" if unitatea == "%" else f"{testua} {unitatea}".rstrip()


def _balioa_testuz(errenkada, zutabea):
    unitatea = "%" if zutabea.endswith("_pct") else errenkada.get("unitatea") or ""
    return _zenbakia_testuz(errenkada[zutabea], unitatea)


def _errenkadak_testuz(errenkadak):
    """«Inflazio-tasa (KPIH), 2023: Alemania: % 3,74; Espainia: % 3,27.» Berdina dena behin bakarrik idazten da."""
    osagaiak = [
        (
            errenkada.get("adierazlea"),
            errenkada.get("lurraldea"),
            " – ".join(aldia_testuz(str(b)) for z, b in errenkada.items() if _aldia_da(z) and b),
        )
        for errenkada in errenkadak
    ]
    berdinak = [len(set(zutabea)) == 1 for zutabea in zip(*osagaiak)]
    burua = ", ".join(o for o, berdina in zip(osagaiak[0], berdinak) if berdina and o)
    lerroak = []
    for errenkada, izenak in zip(errenkadak, osagaiak):
        bereak = ", ".join(o for o, berdina in zip(izenak, berdinak) if not berdina and o)
        lerroak.append(": ".join(t for t in (bereak, _balioak_testuz(errenkada)) if t))
    return ": ".join(t for t in (burua, "; ".join(lerroak)) if t) + "."


def _serieak_testuz(errenkadak):
    """Serie luzeak: lehena, azkena, txikiena eta handiena, adierazle eta lurralde bakoitzeko. LLMrik gabe."""
    serieak = {}
    for errenkada in errenkadak:
        serieak.setdefault((errenkada.get("adierazlea"), errenkada.get("lurraldea")), []).append(errenkada)
    if len(serieak) > KODEAREN_ERRENKADAK or not all("aldia" in e and e.get("balioa") is not None for e in errenkadak):
        return ERRENKADA_GEHIEGI
    testuak = []
    for izenak, seriea in serieak.items():
        seriea.sort(key=lambda e: e["aldia"])
        aipagarriak = {
            "lehena": seriea[0], "azkena": seriea[-1],
            "txikiena": min(seriea, key=lambda e: e["balioa"]), "handiena": max(seriea, key=lambda e: e["balioa"]),
        }
        testuak.append(
            f"{', '.join(i for i in izenak if i)}: "
            + "; ".join(
                f"{zein}, {_balioa_testuz(e, 'balioa')} ({aldia_testuz(str(e['aldia']))})"
                for zein, e in aipagarriak.items()
            )
        )
    return ". ".join(testuak) + ". Serie osoa ikusteko, erabili Esploratzailea."


def _balioak_testuz(errenkada):
    """Lehen balioa, eta besteak parentesi artean: «% 1,8» edo «31.147,96 euro (urte arteko aldaketa: % 7,5)»."""
    testuak = [
        _balioa_testuz(errenkada, z) if z == "balioa" else f"{_etiketa(z)}: {_balioa_testuz(errenkada, z)}"
        for z in _zenbakiak(errenkada)
    ]
    if not testuak:
        return "daturik ez"
    return testuak[0] + (f" ({'; '.join(testuak[1:])})" if testuak[1:] else "")


def _etiketa(zutabea):
    return zutabea.removesuffix("_pct").replace("_", " ")
