---
name: incident-handle
description: Work incident folders from the StockIngestion-HealthWatch store end-to-end — heartbeat check, triage, delisting vs fetch-failure vs corruption tree, remediation via Flight actions or suppressions, verify auto-resolve, then record the resolution in plain English (resolution_note + closed GitHub issue)
triggers:
  - user
  - model
allowed-tools:
  - read
  - grep
  - glob
  - exec
  - edit
---

# incident-handle — working the incident queue, end to end

Companion to the `stock-ingestion-ops` runbook; the human-facing version of
this whole procedure is `docs/INCIDENT_PLAYBOOK.md`. Invoke when
`incidents/open/` (repo junction → `C:\Intel\incidents\stock-ingestion\open`)
is non-empty or `_last_check.json` is stale. Covers the full lifecycle:
detect → triage → root-cause → remediate → verify → **record** (plain-English
writeup, steps 6 below).

Store: `C:\Intel\incidents\stock-ingestion\` · Spec:
`docs/incident_management_requirements.md` · Ops guide: `docs/INCIDENT_WATCH.md`

## Step 0 — heartbeat first, always

Read `_last_check.json` before anything else. Stale `ts` = the watcher itself
is down → check `StockIngestion-HealthWatch` (runs as user, Interactive — only
while logged on) before trusting "open/ is empty".

## Step 1 — triage each folder

Read `incident.json` (severity, check, evidence_summary, suggested_action,
unacked_checks) and `report.json` (verbatim offending JSON). Group folders by
check before acting — one remediation often clears several.

## Step 2 — root cause (decision tree, learned 2026-10-17)

Probe DB state via Flight SQL, then upstream yfinance on the affected window:

```python
import pyarrow.flight as fl, json
c = fl.FlightClient("grpc://127.0.0.1:8815")
tbl = c.do_get(fl.Ticket(json.dumps({"sql": "<SQL>"}).encode())).read_all()
```

| Signal | Upstream `yf.download` shows… | Verdict | Action |
|--------|------------------------------|---------|--------|
| stale/gap | nothing after DB last_date | **Delisted/corporate action** | `acknowledged_delisted` (see below) |
| stale/gap — recurring misses (same ticker flagged repeatedly) OR news confirms delisting | upstream may STILL serve bars — a suspended ticker keeps quoting on OTC (real case 2026-10: LESL suspended from Nasdaq 10-06, kept producing bars via OTC/LESLQ) | **Delisted (moved to OTC)** — upstream bars do NOT prove listed | Web-verify (below), then `acknowledged_delisted` + toast user (below) |
| stale/gap — dead upstream | old alias served until recently, then stopped entirely | **Symbol renamed, not delisted** — the company trades on under a new ticker (real cases 2026-11: MGPI→CASK rename, PTLE→ZYN rename, TCBI→TXCP Nasdaq→TXSE move) | Web-verify the rename → `acknowledged_delisted` the old symbol + toast user suggesting the `config.yaml` swap (their decision); after swap, `on_request_load` backfill + `metadata_load` + Flight restart |
| stale/gap on a NEW swapped-in symbol | new alias skips days the old alias still serves | **Vendor alias-window quirk** (real case 2026-11: CASK skipped 11-09..11-11 that MGPI served — same instrument) | Re-label the verified stored old-symbol rows as the new symbol via `do_put` (RawClose preserved) + `weekly_refresh`; self-heals if the vendor backfills |
| `flight_read` | — (watcher-side probe, no upstream) | **Read path dead, server reachable** — `data_health` stays green while all `do_get` reads fail; almost always dependency drift shadowing a pinned dep (a `--user` `duckdb` 2.0 install did this twice: 2026-11-06, 11-21 — ~26h dead each before IW-T1) | `pip list --user` vs system site-packages → uninstall the shadow → restart `Flight Server` task |
| stale/gap | data exists for missing days | **Fetch miss** | Re-fetch (below) |
| coverage `missing_tickers` | upstream serves nothing at all | **Invalid/mis-configured symbol** | Check `git log src/config.yaml` for a recent add; correct or remove the symbol (user decision), never suppress |
| coverage + metadata warn | upstream healthy | **Newly configured, never backfilled** | `on_request_load` from the data floor + `metadata_load` (below) |
| integrity row | same "bad" values upstream | **Real weird bar** (halted final day, negative WTI) | `benign_integrity` entry |
| integrity row | different values upstream | **Corrupt row** | Re-fetch ticker/date |
| flat O=H=L=C, Vol=0 at a delisted ticker's end | upstream stopped earlier | **Vendor terminal placeholder** | Quarantine (below) — NOT benign |
| zero/neg Open with tiny Vol at delist end | upstream still serves it | **Suspect terminal bar — cause unresolved** | Quarantine (below) |
| `raw_close` invalid (NULL/non-finite RawClose) | upstream serves the window | **Fixable gap** | `on_request_load` re-fetch repopulates RawClose |
| `raw_close` invalid | upstream does NOT serve the window | **Pre-v9 schema-migration row** | `do_put` upsert with `RawClose=Close` — only when exact (see below) |

**`raw_close` NULL repair via `do_put`** (no code needed): read the invalid
rows (`WHERE RawClose IS NULL OR NOT isfinite(RawClose)`), set
`RawClose = Close`, and `do_put` an 8-column Arrow frame (Date date32,
Ticker, OHLC, Volume, RawClose float64) with a `for_path(b"daily_close")`
descriptor — the legacy path MERGE-upserts and fills NULL RawClose.
`RawClose = Close` is EXACT only when no corporate action touched the row —
verify `yf.Ticker(...).dividends`/`.splits` over the row's date and that
the row post-dates any ex-date. If corp actions exist in-window, don't
hand-fill — the raw value isn't reconstructible; treat per severity.
Delisted tickers' NULL history (upstream withdrawn) stays suppressed via
`acknowledged_delisted`.

**Config-vs-data distinction:** a ticker absent from `daily_close` entirely
shows up under **coverage** (`missing_tickers`), not gaps — gap-days only
count tickers with at least one stored row. An absent ticker with an
upstream-empty probe is almost always a bad symbol, not a data problem
(real case 2026-10-17: user added `DXY`; Yahoo serves nothing — the dollar
index is `DX-Y.NYB`; fixed by replacing with `UUP`). A config change needs
a **`Flight Server` task restart** — the server holds config in memory;
the watcher will keep flagging the old symbol until then.

**Internet delisting check** — for ANY stale/gap finding where the ticker
repeats (flagged more than once in a week), or where upstream went silent,
verify against the web BEFORE calling it a fetch miss or a dead feed:

1. `web_search "<TICKER> delisted"` — fast, no session needed.
   SEC-filing/8-K and news hits about a Nasdaq/NYSE delisting notice,
   trading suspension, or Chapter-11 delist are authoritative; a
   matching SEC-derived source + news coverage counts as confirmed.
   (Do NOT use the ChatGPT relay for this — it is domain-locked to
   chatgpt.com and cannot fetch web pages.)
2. **Upstream data does NOT rule out delisting.** A Nasdaq/NYSE suspension
   moves the stock to OTC (often a renamed ticker like LESL→LESLQ); Yahoo
   may keep serving delayed/partial bars under the old symbol — so
   recurring single-day gap misses are a signature, not proof of a live
   feed. Real case: LESL "settle-window misses" on 10-19/20/21 were
   actually its 10-06 Nasdaq suspension playing out on the OTC feed.
3. If confirmed delisted:
   - add the ticker to `acknowledged_delisted` in
     `incidents/_config/suppressions.json` (suppresses stale/gap even
     while spotty OTC bars keep arriving — data continues, noise stops);
   - toast the user:
     `powershell -NoProfile -File "C:\Users\user\.devin\scripts\notify_done.ps1"
     -Message "<TICKER> is delisted — suggest append the exclude_tickers list"`
     (the exclude_tickers/removal decision is the user's — OTC bars may
     still have value; `exclude_tickers` also triggers history purge when
     upstream goes empty, so it's a deliberate choice);
   - record the finding in the incident's `resolution_note` + GitHub issue
     naming the suspension date, the new OTC symbol if known, and the
     source (8-K / news).

Real 2026-10-17 precedent: DBRG/QRVO/WBD confirmed delisted this way.
**Correction to earlier handling:** WBD 2026-10-05 `Open=0, Vol=40` is NOT
established benign — vendor-consistent ≠ valid. Both it and the phantom
QRVO 2026-10-05 flat bar were quarantined (deleted + exclude_rows) after an
external review found they'd propagated to weekly_close/weekly_indicators.
Three confirmations per ticker is normal (no upstream rows, `daily_load`
"Empty dataset" error, hard stop in DB).

## Step 3 — remediate

**Re-fetch genuine misses** (idempotent MERGE-upsert, safe to over-fetch):

```python
# targeted window — FAST, preferred for known date ranges
c.do_action(fl.Action("on_request_load", json.dumps(
    {"tickers": ["ITEQ"], "start_date": "2026-10-16",
     "end_date": "2026-10-17"}).encode()))   # end-EXCLUSIVE
```

`daily_load {"tickers": [...], "force": true}` works too but ignores the list
for scoping and ran a full 1214-ticker catch-up (~6 min, 4842 rows) on
2026-10-17 — harmless but slow; prefer `on_request_load` for targeted windows.

**Newly configured ticker checklist** (coverage/metadata incidents):
`on_request_load` with `start_date` at the data floor (~2010-01-04 after the
2010 backfill) → `metadata_load {"tickers": [...]}` → restart `Flight Server`
if the config edit postdates the last server start → re-run the watcher.

**Suppress confirmed delisted / benign rows** — edit
`incidents/_config/suppressions.json` (operational data, safe to edit):

```json
{"benign_integrity": [{"ticker": "CL=F", "date": "2020-04-20"}, ...],
 "acknowledged_delisted": ["DBRG", "QRVO", "WBD"]}
```

`acknowledged_delisted` suppresses stale/gap findings at EVERY level incl.
aggregates (INC-T5). `benign_integrity` suppresses specific (ticker, date)
integrity rows — CL=F 2020-04-20/21 and ^IRX 2020-03-18..30 are built-in.
`quarantined_rows` is audit-only (documents rows removed via
`delete_daily_rows`); the enforcement lives in `src/config.yaml`.

**Quarantine artifact/placeholder rows** (INC-T6/T7, enforced):

```python
# remove the stored row(s)
c.do_action(fl.Action("delete_daily_rows", json.dumps(
    {"rows": [{"ticker": "QRVO", "date": "2026-10-05"}]}).encode()))
# then rebuild rollups — weekly rebuilds delete orphan weeks (INC-T7)
c.do_action(fl.Action("weekly_refresh", b"{}"))
```

Then add the pair to `ingestion.exclude_rows` in `src/config.yaml` (loader
drops matching (Ticker,Date) rows from every load path + legacy do_put) —
REQUIRED when upstream still serves the bad bar, else it returns on the next
backfill. Deletion alone is durable only for withdrawn upstream bars.
Requires a Flight server running code ≥ INC-T6 (restart `Flight Server` task
if the action is unknown).

**Never** "fix" a delisted ticker by re-fetching — upstream returns empty
forever; suppression is the resolution.

## Step 4 — verify

```powershell
python scripts\incident_watch.py
```

Cleared findings auto-resolve (`open/` → `resolved/` + `events.jsonl` line).
Reconcile: `suppressed_detail` in stdout/heartbeat should account for every
known-benign/delisted item. `open/` empty + fresh heartbeat = done.

Move a folder `open/` → `acknowledged/` only for findings you've seen but
can't fix yet — it stops the ≥3-check escalation, watcher keeps updating
`last_seen`. Don't hand-move to `resolved/` — let the watcher do it.

## Step 5 — false positive? File a defect, don't bury it

If a folder was created by a watcher bug (not a data problem), the fix is a
code task on `scripts/incident_watch.py` via the blackboard (INC-T5 pattern:
registered, executor B, challenger, critic) — NOT a suppression entry. Tell
the orchestrator; do not hand-edit `src/`/`scripts/` from a handler session.

## Step 6 — record (plain-English writeup) — MANDATORY before finishing

**Documentation is part of resolution, not optional follow-up.** Every
folder in `resolved/` must end up with BOTH:

1. a `resolution_note` field in its `incident.json`, and
2. a **closed GitHub issue** in `vialliw/stock-ingestion`
   (labels `incident` + `sevN` + `resolved`; title `[INC YYYY-MM-DD] …`;
   GitHub can't backdate — the body carries the true timeline table:
   incident key, severity, check, first/last seen, severity history,
   verbatim report).

**Scope = the whole `resolved/` directory, not just what you touched.**
Folders auto-resolve between handler sessions whenever a finding clears
on its own — self-healed fetch misses, suppressed delistings, findings
that morph into another check (gap → stale). Those never pass through a
handler, so they silently accumulate undocumented. On 2026-12-03 a sweep
found 11 resolved folders with no issue (backfilled as #43–53).

**Coverage check — run before declaring the queue done:**

```bash
# every resolved folder key vs. every issue title — eyeball the diff
ls "C:/Intel/incidents/stock-ingestion/resolved/" | sort
gh issue list --repo vialliw/stock-ingestion --state all --limit 200 \
  --json number,title -q '.[] | "\(.number)\t\(.title)"' | sort -n
```

Match each folder's `YYYYMMDD` + ticker/identity token to an issue title
(`[INC YYYY-MM-DD] … TICKER …`). Anything unmatched → file it now,
reconstructing the story from `incident.json` (severity_history,
resolved_ts), `report.json` (verbatim evidence), and `events.jsonl` (the
`resolved` event + surrounding suppressed/created lines explain *how* it
cleared). `acknowledged_delisted` + `quarantined_rows` in
`_config/suppressions.json` name which tickers died and which bars were
removed — the fastest way to reconstruct a delisting story.

When one event produces multiple folders (a gap that became a stale, or a
rename flagged on both aliases), file one issue per folder and
cross-reference them — e.g. the 11-25 BKH gap's issue points at the 12-01
stale issue that closed the story.

Write the Resolution in plain English — three parts:

```
**What happened:**
- <what the check flagged, one line>
- <what we checked and found>
- <"First fix (too weak): …" — admit course-corrections>

**What we did:**
1. <action>
2. <action>

**Outcome:** <what's true now, residual risk, anything reversible>
```

Vocabulary rules:
- Everyday words first: "the vendor still serves this bar" not
  "vendor-consistent"; "marked harmless" not "suppressed"; "re-downloaded"
  not "re-fetched"; "removed" not "purged" (unless purge is the load-bearing
  semantic — then "removed (purged)").
- Keep exact identifiers verbatim — `delete_daily_rows`, `on_request_load`,
  `ingestion.exclude_rows`, `acknowledged_delisted`, INC-T6, `daily_close`,
  `weekly_close`. Never paraphrase these.
- Name the vendor once, plainly: "Yahoo" or "the vendor (Yahoo)".
- Translate jargon once, inline ("a ghost bar the vendor keeps for a dead
  stock"); keep numbers concrete (row counts, dates, windows).
- Honest uncertainty: "we couldn't prove it was safe — removed but logged,
  so it can be restored if ever proven real."
- Short sentences; a reader who doesn't know this codebase should follow
  flagged → checked → found → fixed → verified.

Reference example (approved style — WBD 2026-10-05 ghost bar): GitHub issue
#1's Resolution section.

## Gotchas

- **Config changes are not live until `Flight Server` restarts** — the
  server holds `config.yaml` in memory; a symbol add/remove/fix invisible to
  the watcher until then. Restart via the `Flight Server` scheduled task.
- **The server runs `pythonw -s`** (since 2026-11-22, `register_flight_service.ps1`
  and the live task) — user site-packages are excluded, so a stray `pip --user`
  install can no longer shadow pinned deps. If `do_get` breaks, suspect a
  system-site install instead; `pip list` (system) vs `pip list --user` to diff.
- **`flight_read` SEV1 = the do_get probe, added by IW-T1 (2026-11-22)** —
  a green `data_health` no longer proves reads work; the watcher probes a real
  `SELECT 1` via `do_get` each run. A `flight_read` failure with a fresh
  heartbeat means reachability is fine but the read path is dead.
- When a user action resolves an incident (e.g. a config fix), add a
  `resolution_note` field to the resolved folder's `incident.json` so the
  record explains *why* it cleared, not just that it did.
- SEV3 findings escalate to SEV2 (rename + re-page) on the 3rd consecutive
  check — resolve or acknowledge before then to avoid the page.
- `pending_session` is never a finding — today's session inside the +2h grace
  is expected.
- Toast fires on NEW SEV1/SEV2 and escalations only; suppressed items never
  toast.
- Report-level `health_status` stays WARN while delisted tickers remain in
  `src/config.yaml` — that's expected; suppression is at incident level.
  Removing delisted tickers from config is a separate user decision (data
  is preserved by delisting protection).
- `daily_load` returns PARTIAL for delisted names — normal, not a failure.
- Probe scripts go in `%TEMP%`, never the repo; no real `C:\Intel` writes in
  tests.
