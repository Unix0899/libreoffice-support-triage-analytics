"""Run every named query in sql/analysis_queries.sql and save each result as CSV."""
import re, sqlite3, pathlib
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]

def queries():
    text = open(ROOT / "sql/analysis_queries.sql", encoding="utf-8").read()
    for block in re.split(r"(?m)^-- @name: ", text)[1:]:
        name, body = block.split("\n", 1)
        yield name.strip(), body.strip()

if __name__ == "__main__":
    con = sqlite3.connect(ROOT / "data/support_triage.sqlite")
    out = ROOT / "outputs"; out.mkdir(exist_ok=True)
    for name, sql in queries():
        df = pd.read_sql_query(sql, con)
        assert len(df) > 0, f"{name} returned no row"
        df.to_csv(out / f"{name}.csv", index=False)
        print(f"\n== {name} ({len(df)} rows)\n{df.head(15).to_string(index=False)}")
