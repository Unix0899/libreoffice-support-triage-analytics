"""Download one month of LibreOffice reports from the public Bugzilla REST API of The Document Foundation.

Only public, non-personal fields are requested (no reporter name or e-mail).
Usage: python src/collect.py 2026-11
"""
import json, sys, pathlib, urllib.request, urllib.parse
from datetime import date

ROOT = pathlib.Path(__file__).resolve().parents[1]
API = "https://bugs.documentfoundation.org/rest/bug"
FIELDS = ("id,component,version,severity,priority,status,resolution,is_confirmed,keywords,"
          "op_sys,creation_time,last_change_time,dupe_of,summary")

def month_bounds(ym):
    y, m = map(int, ym.split("-"))
    nxt = date(y + (m == 12), m % 12 + 1, 1)
    return f"{ym}-01T00:00:00Z", nxt.isoformat()

def collect(ym):
    start, end = month_bounds(ym)
    params = {"product": "LibreOffice", "creation_time": start, "f1": "creation_ts", "o1": "lessthan",
              "v1": end, "include_fields": FIELDS, "limit": 0}
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"})) as r:
        bugs = json.load(r)["bugs"]
    out = ROOT / "data/raw" / f"{ym}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    json.dump(bugs, open(out, "w", encoding="utf-8"))
    print(ym, len(bugs), "reports")

if __name__ == "__main__":
    collect(sys.argv[1])
