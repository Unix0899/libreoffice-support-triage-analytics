"""Checks run after every rebuild: the numbers quoted in the case study must come out of the data."""
import sqlite3, pathlib
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
con = sqlite3.connect(ROOT / "data/support_triage.sqlite")
one = lambda s: con.execute(s).fetchone()[0]

def test_scope():
    assert one("SELECT COUNT(*) FROM fact_report") == 4850
    assert one("SELECT COUNT(*) FROM fact_report WHERE component = 'deletionRequest'") == 0

def test_no_personal_fields():
    cols = {r[1] for r in con.execute("PRAGMA table_info(fact_report)")}
    assert not cols & {"creator", "assigned_to", "cc", "email", "real_name"}

def test_open_and_closed_add_up():
    assert one("SELECT COUNT(*) FROM vw_closed") + one("SELECT COUNT(*) FROM vw_open_backlog") == 4850

def test_open_reports_have_no_resolution():
    assert one("SELECT COUNT(*) FROM fact_report WHERE is_open = 1 AND resolution <> ''") == 0

def test_duplicates_point_to_an_original():
    assert one("SELECT COUNT(*) FROM fact_report WHERE outcome = 'Duplicate' AND dupe_of IS NULL") == 0

def test_headline_figures():
    assert one("SELECT COUNT(*) FROM vw_closed") == 2285
    assert one("SELECT SUM(first_line_resolvable) FROM vw_closed") == 1466
    assert one("SELECT COUNT(*) FROM vw_open_backlog WHERE status='UNCONFIRMED' AND age_days > 90") == 902

if __name__ == "__main__":
    n = 0
    for name, f in list(globals().items()):
        if name.startswith("test_"):
            f(); n += 1
    print(f"{n} checks passed")
