# LibreOffice support triage analytics

**What happens to the reports users send to an application's support channel?**
A support-operations analysis of 4,850 real user reports sent to LibreOffice between December 2025 and November 2026: volume, triage backlog, outcomes, duplicates and what a support team could change.

Personal project by Harry Mulembwe, on public data from The Document Foundation's Bugzilla. No synthetic data. No personal data: reporter names and e-mails were never requested.

## Key results (status on 2 December 2026)

| Indicator | Result |
|---|---|
| Reports analysed | 4,850, about 400 per month |
| Still open | 2,565 (53%) |
| Closed reports that needed no code change | 1,466 of 2,285 (64%): duplicates 29%, not a defect 25%, insufficient information 7%, outside scope 2% |
| Closed reports fixed | 755 (33%) |
| Unconfirmed after three months | 902 of 1,229 unconfirmed reports (73%) |
| Duplicates | 666 duplicates point to 444 original reports; 40 originals with 3+ duplicates account for 204 of them |
| Most duplicated report | #169751 "Tab disappears after indenting and pressing Enter": closed as not a bug, reported again 15 times |
| Regressions | fixed in 45% of cases, against 14% for other incidents |
| Writer and Calc | 54% of all reports |

## Three recommendations for the triage team

1. **Publish a "known problems" page** for the originals that keep coming back, starting with expected behaviour such as #169751. A duplicate closed in two days is cheap, but answering it once is cheaper.
2. **Guide the report form**: version, operating system, steps and a sample file. 321 reports are waiting for the user and 171 were closed for insufficient information, after up to seven months at the median.
3. **Review unconfirmed reports older than 90 days every week**, starting with Writer (259) and Calc (227): confirm, ask or close.

## Method

1. `src/collect.py`: one call per month to the public Bugzilla REST API, public fields only.
2. `src/clean.py`: de-duplication, scope (89 account deletion requests removed), outcome groups, age on the snapshot date, quality assertions, SQLite model.
3. `sql/`: schema with constraints, 3 views, 16 analysis queries (CTE, window functions, `RANK`, `LAG`, median with `ROW_NUMBER`).
4. `src/figures.py`: five analysis figures.
5. `tests/test_pipeline.py`: checks that every figure quoted above comes out of the data.

`python run_pipeline.py` rebuilds the database, the query results, the figures and runs the checks.

## Outcome groups

| Group | Bugzilla resolutions |
|---|---|
| Fixed | FIXED |
| Duplicate | DUPLICATE |
| Not a defect | WORKSFORME, NOTABUG, INVALID |
| Insufficient information | INSUFFICIENTDATA |
| Outside scope | NOTOURBUG, MOVED |
| Declined | WONTFIX |

"Closed without a code change" groups duplicate, not a defect, insufficient information and outside scope.

## Limits

- A snapshot: statuses are those of 2 December 2026. Recent reports have had less time to be handled.
- The public API gives no closing date. "Days to last change" is an upper bound of the time to close.
- LibreOffice is triaged mostly by volunteers. The figures describe this process, not a commercial service level.
- "Closed without a code change" does not mean the report was useless: a good duplicate can add information.
- Reporters and triagers set the component and the operating system. Both are sometimes left generic ("All").

Data: The Document Foundation Bugzilla (https://bugs.documentfoundation.org), public REST API.
