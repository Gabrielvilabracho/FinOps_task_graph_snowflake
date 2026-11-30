from pathlib import Path
import re
import sqlite3
import unittest


ROOT = Path(__file__).resolve().parents[1]
COLLECTOR = ROOT / "sql/20_procedures/24_finops_check_queries.sql"


class QueryDistributionTests(unittest.TestCase):
    def test_distribution_keeps_unmatched_and_known_zero_without_double_counting(self):
        sql = COLLECTOR.read_text().split("VIEW FINOPS_QUERY_DISTRIBUTION AS\n")[1].split(";")[0]
        db = sqlite3.connect(":memory:")
        db.create_function("CONVERT_TIMEZONE", 2, lambda zone, value: value)
        db.create_function("TO_DATE", 1, lambda value: value[:10] if value is not None else None)
        db.executescript("""
            CREATE TABLE QUERY_HISTORY(query_id, start_time, user_name, query_tag, warehouse_name);
            CREATE TABLE QUERY_ATTRIBUTION_HISTORY(query_id, start_time, credits_attributed_compute);
            INSERT INTO QUERY_HISTORY VALUES ('a','2026-01-01','A','P','WH'),
              ('b','2026-01-01','A','P','WH'), ('c','2026-01-01','B',NULL,NULL),
              ('d','2026-01-01','C',NULL,'WH');
            INSERT INTO QUERY_ATTRIBUTION_HISTORY VALUES ('a','2026-01-01',2),
              ('a','2026-01-01',2), ('d','2026-01-01',0), ('missing','2026-01-01',4);
        """)
        rows = db.execute(sql.replace("SNOWFLAKE.ACCOUNT_USAGE.", "") + " ORDER BY user_name").fetchall()
        self.assertEqual([row[-4:] for row in rows], [(0, 0, 4, 4), (2, 1, 2, 2), (1, 0, None, None), (1, 1, 0, 0)])
        self.assertEqual(rows[0][:5], ('2026-01-01', None, None, None, 4))

    def test_rule_gap_headline_matches_module_rows(self):
        html = (ROOT / "docs/finops-report-example.html").read_text()
        count = re.search(r"(\d+)</strong><br><span[^>]*>Rule gaps", html)
        self.assertEqual(int(count[1]), html.count(">RULE_NOT_CONFIGURED</td>"))
