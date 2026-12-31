"""rag_datuak: txatbotak ikusten duen bista bakarra (ikus docs/datu-eredua.md).

Inflazio-tasak eta urte arteko aldaketak kalkulatuta daude, LLMak irakurri besterik ez egiteko.
Aurreko urteko balioa aldiaren bidez bilatzen da: aldi hori falta bada, aldaketa NULL da.
"""
from django.db import migrations

SORTU = """
CREATE OR REPLACE VIEW rag_datuak AS
WITH oinarria AS (
    SELECT a.kodea,
           CASE a.kodea
               WHEN 'bpg' THEN 'BPG'
               WHEN 'biztanleria' THEN 'Biztanleria'
               WHEN 'bpg_biztanleko' THEN 'BPG biztanleko'
               WHEN 'langabezia_tasa' THEN 'Langabezia-tasa'
               WHEN 'langabezia_tasa_bja' THEN 'Langabezia-tasa'
               WHEN 'gazteen_langabezia_tasa' THEN 'Gazteen langabezia-tasa'
               WHEN 'kpi' THEN 'KPI indizea'
           END AS adierazlea,
           a.unitatea,
           a.maiztasuna,
           l.izena AS lurraldea,
           l.maila AS lurralde_mota,
           b.aldia,
           b.balioa,
           CASE WHEN a.mota <> 'tasa' THEN ROUND((b.balioa / aurrekoa.balioa - 1) * 100, 2) END AS aldaketa,
           IF(a.kodea = 'langabezia_tasa_bja', 'INE (BJA)', i.izena) AS iturria
    FROM datuak_balioa b
    JOIN datuak_adierazlea a ON a.id = b.adierazlea_id
    JOIN datuak_iturria i ON i.id = a.iturria_id
    JOIN datuak_lurraldea l ON l.id = b.lurraldea_id
    LEFT JOIN datuak_balioa aurrekoa
           ON aurrekoa.adierazlea_id = b.adierazlea_id
          AND aurrekoa.lurraldea_id = b.lurraldea_id
          AND aurrekoa.aldia = CONCAT(LEFT(b.aldia, 4) - 1, SUBSTRING(b.aldia, 5))
    WHERE a.kodea IN ('bpg', 'biztanleria', 'bpg_biztanleko', 'langabezia_tasa', 'langabezia_tasa_bja',
                      'gazteen_langabezia_tasa', 'kpi', 'kpih')
)
SELECT adierazlea, unitatea, maiztasuna, lurraldea, lurralde_mota, aldia, balioa,
       aldaketa AS urte_arteko_aldaketa_pct, iturria
FROM oinarria
WHERE kodea <> 'kpih'
UNION ALL
SELECT CONCAT('Inflazio-tasa (', UPPER(kodea), ')'), '%', maiztasuna, lurraldea, lurralde_mota, aldia,
       aldaketa, NULL, iturria
FROM oinarria
WHERE kodea IN ('kpi', 'kpih') AND aldaketa IS NOT NULL
UNION ALL
SELECT CONCAT('Inflazio-tasa (', UPPER(kodea), ')'), '%', 'urtekoa', lurraldea, lurralde_mota, LEFT(aldia, 4),
       aldaketa, NULL, iturria
FROM oinarria
WHERE kodea IN ('kpi', 'kpih') AND aldaketa IS NOT NULL AND SUBSTRING(aldia, 5) = '-12'
"""


class Migration(migrations.Migration):
    dependencies = [("datuak", "0001_initial")]

    # params=None: SQLko % ikurra bere horretan bidaltzeko
    operations = [migrations.RunSQL([(SORTU, None)], "DROP VIEW IF EXISTS rag_datuak")]
