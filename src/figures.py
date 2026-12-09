"""Analysis figures for the case study (matplotlib, light surface)."""
import sqlite3, pathlib, textwrap
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"; OUT.mkdir(exist_ok=True)
con = sqlite3.connect(ROOT / "data/support_triage.sqlite")
q = lambda s: pd.read_sql_query(s, con)

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#c9c9c9"
TXT, TXT2 = "#191919", "#666666"
SEQ = ["#84b9f3", "#519ced", "#2370cd", "#0f4a96"]   # ordinal ramp, steps 250 to 650
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": TXT,
                     "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
                     "axes.edgecolor": "#d0d0d0", "axes.spines.top": False, "axes.spines.right": False})

def save(fig, name):
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)

def title(ax, t, sub):
    ax.set_title(t, loc="left", fontsize=14, fontweight="bold", pad=26)
    ax.text(0, 1.02, sub, transform=ax.transAxes, fontsize=10.5, color=TXT2)

# 1. Monthly intake, closed vs still open
m = q("SELECT created_month, COUNT(*) n, SUM(is_open) o FROM fact_report GROUP BY 1 ORDER BY 1")
labels = pd.to_datetime(m.created_month).dt.strftime("%b %y")
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.bar(labels, m.n - m.o, color=BLUE, width=0.62, label="Closed")
ax.bar(labels, m.o, bottom=m.n - m.o, color=ORANGE, width=0.62, label="Still open on 2 Dec 2026",
       edgecolor="white", linewidth=2)
for x, n in zip(labels, m.n):
    ax.text(x, n + 8, str(n), ha="center", fontsize=9.5, color=TXT2)
ax.set_ylabel("Reports created"); ax.grid(axis="y", color="#eeeeee"); ax.set_axisbelow(True)
ax.set_ylim(0, 620); ax.legend(frameon=False, loc="upper right", ncol=2)
title(ax, "About 400 new reports every month", "LibreOffice reports created per month, Dec 2025 to Nov 2026 (4,850 reports)")
save(fig, "fig_01_monthly_intake.png")

# 2. How closed reports ended
o = q("SELECT outcome, COUNT(*) n FROM vw_closed GROUP BY 1 ORDER BY n")
nocode = {"Duplicate", "Not a defect", "Insufficient information", "Outside scope"}
fig, ax = plt.subplots(figsize=(10, 4.2))
cols = [ORANGE if x in nocode else BLUE for x in o.outcome]
ax.barh(o.outcome, o.n, color=cols, height=0.6)
tot = o.n.sum()
for y, n in zip(o.outcome, o.n):
    ax.text(n + 10, y, f"{n}  ({100*n/tot:.0f}%)", va="center", fontsize=10, color=TXT)
ax.set_xlim(0, o.n.max() * 1.22); ax.set_xlabel("Closed reports")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=ORANGE, label="Closed without a code change"), Patch(color=BLUE, label="Fixed or declined")],
          frameon=False, loc="lower right")
title(ax, "Two closed reports in three needed no code change", f"Outcome of the {tot:,} reports closed by 2 Dec 2026")
save(fig, "fig_02_closed_outcomes.png")

# 3. Open backlog by status and age
b = q("SELECT status, age_band, COUNT(*) n FROM vw_open_backlog WHERE status IN ('UNCONFIRMED','NEW','NEEDINFO') GROUP BY 1,2")
bands = ["0-30 days", "31-90 days", "91-180 days", "over 180 days"]
order = ["NEEDINFO", "NEW", "UNCONFIRMED"]
names = {"UNCONFIRMED": "Unconfirmed\n(nobody reproduced it yet)", "NEW": "Confirmed, not assigned", "NEEDINFO": "Waiting for the user"}
pv = b.pivot(index="status", columns="age_band", values="n").reindex(order)[bands].fillna(0)
fig, ax = plt.subplots(figsize=(10, 4.2))
left = [0] * len(pv)
for band, c in zip(bands, SEQ):
    ax.barh([names[s] for s in pv.index], pv[band], left=left, color=c, height=0.6, label=band,
            edgecolor="white", linewidth=2)
    left = [l + v for l, v in zip(left, pv[band])]
for y, t in zip([names[s] for s in pv.index], left):
    ax.text(t + 12, y, f"{int(t)}", va="center", fontsize=10)
ax.set_xlabel("Open reports on 2 Dec 2026"); ax.set_xlim(0, max(left) * 1.12)
ax.legend(frameon=False, ncol=2, loc="lower right", title="Age of the report")
title(ax, "902 reports still unconfirmed after three months", "Open reports by status and age, among reports created Dec 2025 to Nov 2026")
save(fig, "fig_03_open_backlog.png")

# 4. Known problems that attract duplicates
k = q("""SELECT r.dupe_of id, COUNT(*) n, p.summary, p.resolution
         FROM fact_report r JOIN dim_known_problem p ON p.original_id = r.dupe_of
         GROUP BY r.dupe_of ORDER BY n DESC, r.dupe_of LIMIT 8""").iloc[::-1]
lab = [textwrap.shorten(f"#{i} {s}", 62, placeholder="…") for i, s in zip(k.id, k.summary)]
fig, ax = plt.subplots(figsize=(10, 4.6))
cols = [ORANGE if r in ("NOTABUG", "NOTOURBUG") else BLUE for r in k.resolution]
ax.barh(lab, k.n, color=cols, height=0.6)
for y, n in zip(lab, k.n):
    ax.text(n + 0.2, y, str(n), va="center", fontsize=10)
ax.set_xlabel("Duplicate reports received"); ax.tick_params(axis="y", labelsize=9.5)
ax.legend(handles=[Patch(color=ORANGE, label="Original closed as not a LibreOffice defect"), Patch(color=BLUE, label="Real defect (fixed or open)")],
          frameon=False, loc="lower right")
title(ax, "The same problems are reported again and again", "Original reports with the most duplicates among reports created Dec 2025 to Nov 2026")
save(fig, "fig_04_known_problems.png")

# 5. Components: volume and unconfirmed share
c = q("""SELECT component, reports, unconfirmed FROM vw_component_kpi WHERE reports >= 60 ORDER BY reports""")
fig, ax = plt.subplots(figsize=(10, 4.6))
ax.barh(c.component, c.reports - c.unconfirmed, color=BLUE, height=0.6, label="Other statuses")
ax.barh(c.component, c.unconfirmed, left=c.reports - c.unconfirmed, color=ORANGE, height=0.6,
        label="Still unconfirmed", edgecolor="white", linewidth=2)
for y, r, u in zip(c.component, c.reports, c.unconfirmed):
    ax.text(r + 12, y, f"{r}  ({100*u/r:.0f}% unconfirmed)", va="center", fontsize=9.5)
ax.set_xlim(0, c.reports.max() * 1.3); ax.set_xlabel("Reports")
ax.legend(frameon=False, loc="lower right")
title(ax, "Writer and Calc receive more than half of all reports", "Reports by component (components with 60+ reports)")
save(fig, "fig_05_components.png")
print(sorted(p.name for p in OUT.glob("*.png")))
