"""RAG Text-to-SQL: galdera -> SQLa (LLM) -> errenkadak (MySQL) -> erantzuna (kodea edo LLM).

LLMak rag_datuak bista bakarrik ikusten du, eta SQLa irakurtzeko soilik den erabiltzaileak exekutatzen du.
"""
from dataclasses import dataclass, field
from functools import cache

from django.conf import settings
from llama_index.core import MockEmbedding, SQLDatabase
from llama_index.core.llms import CompletionResponse, MockLLM
from llama_index.core.query_engine import NLSQLTableQueryEngine
from llama_index.llms.groq import Groq
from sqlalchemy import create_engine

from .aldiak import aldia_testuz
from .rag_galdera import prestatu
from .rag_testuak import BISTA, ERANTZUN_PROMPTA, EZ_DAGO, SQL_PROMPTA, TESTUINGURUA

# Gehiago badira ez zaizkio LLMari bidaltzen (tokenak): erabiltzailea Esploratzailera bidaltzen da
GEHIENEZKO_ERRENKADAK = 300
GEHIENEZKO_SEGUNDOAK = 5
# Honaino, erantzuna kodeak idazten du; hortik gora, LLMak laburtzen du
KODEAREN_ERRENKADAK = 10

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
    """Groq-en ordezkoa testetarako eta garapenerako: beti SQL eta erantzun berak itzultzen ditu."""

    sql: str = (
        f"SELECT adierazlea, lurraldea, aldia, balioa, unitatea, iturria FROM {BISTA} "
        "WHERE adierazlea = 'Langabezia-tasa' AND lurraldea = 'Euskadi' AND maiztasuna = 'urtekoa' "
        "ORDER BY aldia DESC LIMIT 1"
    )
    erantzuna: str = "Erantzun simulatua."

    def __init__(self, sql=None):
        super().__init__()
        if sql is not None:
            self.sql = sql

    def complete(self, prompt, formatted=False, **kwargs):
        return CompletionResponse(text=self.sql if prompt.rstrip().endswith("SQL:") else self.erantzuna)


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
        llm = llm or sortu_llm()
        sql = _sortu_sql(galdera, llm)
        if sql.strip("`'\"; ") == EZ_DAGO:
            return RagErantzuna(DATURIK_EZ, "")
        errenkadak = _exekutatu(sql)
        return RagErantzuna(_idatzi(galdera, errenkadak, llm), sql, errenkadak)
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


def _sortu_sql(galdera, llm):
    """1. deia: SQLa idatzi, exekutatu gabe. Izenak eta aldiak lehenago prestatzen dira (rag_galdera)."""
    motorra = NLSQLTableQueryEngine(
        sql_database=_datu_basea(settings.RAG_DB_URL),
        tables=[BISTA],
        llm=llm,
        embed_model=MockEmbedding(embed_dim=1),
        context_query_kwargs={BISTA: TESTUINGURUA},
        text_to_sql_prompt=SQL_PROMPTA,
        synthesize_response=False,
        sql_only=True,
    )
    return motorra.query(prestatu(galdera)).metadata["sql_query"]


def _exekutatu(sql):
    """Errenkadak, hiztegi gisa. Muga gaindituta ere, bat gehiago bakarrik irakurtzen da."""
    if not sql.lower().startswith(("select", "with")):
        raise ValueError("SELECT kontsultak bakarrik onartzen dira.")
    with _datu_basea(settings.RAG_DB_URL).engine.connect() as konexioa:
        # exec_driver_sql-ek ez ditu «:» ikurrak parametrotzat hartzen
        emaitza = konexioa.execution_options(no_parameters=True).exec_driver_sql(sql)
        return [dict(errenkada) for errenkada in emaitza.mappings().fetchmany(GEHIENEZKO_ERRENKADAK + 1)]


def _idatzi(galdera, errenkadak, llm):
    """Errenkada gutxi badira, kodeak idazten ditu; serie luzeak LLMak laburtzen ditu (2. deia)."""
    if not any(_zenbakiak(errenkada) for errenkada in errenkadak):
        return DATURIK_EZ
    if len(errenkadak) > GEHIENEZKO_ERRENKADAK:
        return ERRENKADA_GEHIEGI
    if len(errenkadak) <= KODEAREN_ERRENKADAK:
        erantzuna = _errenkadak_testuz(errenkadak)
    else:
        prompta = ERANTZUN_PROMPTA.format(galdera=galdera, emaitza=_taula_testuz(errenkadak))
        erantzuna = " ".join(llm.complete(prompta).text.split())
    iturriak = sorted({errenkada["iturria"] for errenkada in errenkadak if errenkada.get("iturria")})
    return f"{erantzuna} Iturria: {', '.join(iturriak)}." if iturriak else erantzuna


TESTU_ZUTABEAK = {"adierazlea", "unitatea", "maiztasuna", "lurraldea", "lurralde_mota", "iturria"}


def _aldia_da(zutabea):
    return zutabea.endswith("aldia")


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


def _taula_testuz(errenkadak):
    """LLMarentzako taula: errenkada guztietan berdina dena behin bakarrik, tokenak aurrezteko."""
    zutabeak = [
        z for z in errenkadak[0]
        if z not in ("iturria", "unitatea") and any(errenkada[z] is not None for errenkada in errenkadak)
    ]
    berdinak = [z for z in zutabeak if z in TESTU_ZUTABEAK and len({e[z] for e in errenkadak}) == 1]
    besteak = [z for z in zutabeak if z not in berdinak]
    lerroak = [f"{z}: {errenkadak[0][z]}" for z in berdinak] + [" | ".join(besteak)]
    for errenkada in errenkadak:
        lerroak.append(
            " | ".join(
                aldia_testuz(str(errenkada[z])) if _aldia_da(z)
                else str(errenkada[z]) if z in TESTU_ZUTABEAK
                else _balioa_testuz(errenkada, z)
                for z in besteak
            )
        )
    return "\n".join(lerroak)
