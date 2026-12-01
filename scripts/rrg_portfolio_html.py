"""rrg_portfolio_html.py — standalone HTML renderer for the published
RRA portfolio page (design: docs/enhancements/rrg_portfolio_design.md
v2.2, Decision 3 — Publishing).

Reads ``docs/rra/portfolio_backtest.json`` (produced by
``scripts/rrg_portfolio.py --rebuild``) and writes
``docs/rra/portfolio.html`` — a fully standalone page in the
``rra_html.py`` aesthetic: same CSS, same sortable-table snippet,
inline-SVG equity chart, zero external JS dependencies.

Page contents (per the design):
- inline-SVG equity chart indexed to 100 — RRA-130/30 net (headline),
  SPY 100% benchmark, and the Net-call overlay when
  ``docs/rra/portfolio_overlay.yaml`` supplies a NAV/return series;
  gross stays in the stats table (the "gross toggle" is a stats row,
  not a fifth chart line)
- stats table: cum/ann return, ann vol, net Sharpe, max DD, hit-rate
  vs SPY, turnover/rebalance, avg seats, cost drag, best/worst week
- per-week positions table: date -> long seats, short seats, park
  fill % (SPY or SGOV), week return, NAV, link to that week's report
  .html on the Pages site (only when the local report .md exists —
  pre-report training weeks have no page to link to)
- rules-version footer + caveats/disclaimer

Degrade contract (Decision 4): a missing/malformed backtest JSON is a
hard error (there is nothing to render); a missing or malformed
``portfolio_overlay.yaml`` only drops the overlay series and records a
flag — the rest of the page renders.

Usage:
    python scripts/rrg_portfolio_html.py            # json -> docs/rra/portfolio.html
    python scripts/rrg_portfolio_html.py --backtest X --overlay Y --out Z
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Optional, Sequence

import yaml

_REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_RRA = _REPO_ROOT / "docs" / "rra"
BACKTEST_JSON = DOCS_RRA / "portfolio_backtest.json"
OVERLAY_YAML = DOCS_RRA / "portfolio_overlay.yaml"
OUT_HTML = DOCS_RRA / "portfolio.html"

# Same Pages base the pipeline ships to (see summarize_rra.PAGES_BASE).
PAGES_BASE = ("https://vialliw.github.io/"
              "Relative-Rotation-Analysis-Dashboard/report")
REPORT_STEM = ("Relative_Rotation_Dashboard_ETFs_{date}"
               "_analysis_report")

_SERIES_ORDER = (
    ("rra_130_30_net", "RRA-130/30 (net — headline)"),
    ("rra_130_30_gross", "RRA-130/30 (gross)"),
    ("net_call_overlay", "Net-call overlay"),
    ("spy_100", "SPY 100%"),
)


# ------------------------------------------------------------------
# Inputs
# ------------------------------------------------------------------


def load_backtest(path: Path) -> dict:
    """Read the engine's backtest JSON; hard-fail on absent/malformed."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "weeks" not in data \
            or "stats" not in data:
        raise ValueError(f"{path}: not a portfolio_backtest.json "
                         "(missing 'weeks'/'stats')")
    return data


def load_overlay(path: Path) -> tuple[Optional[dict], Optional[str]]:
    """Read ``portfolio_overlay.yaml`` for the Net-call series.

    Returns ``(series_or_None, flag_or_None)`` where series is
    ``{date_str: nav}``.  Absent/malformed files and stanza-only files
    (no ``nav``/``ret`` yet — T4 backfill pending) degrade to a flag;
    they never abort the render.
    """
    if not path.exists():
        return None, ("portfolio_overlay.yaml absent — Net-call "
                      "overlay series omitted")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as exc:
        return None, (f"portfolio_overlay.yaml malformed ({exc}) — "
                      "Net-call overlay series omitted")
    stanzas = (data.get("weeks") or data.get("stanzas")
               if isinstance(data, dict) else data)
    if not isinstance(stanzas, list):
        return None, ("portfolio_overlay.yaml has no weekly stanza "
                      "list — Net-call overlay series omitted")
    nav_by_date: dict[str, float] = {}
    nav = 100.0
    saw_ret = False
    # justified: per-stanza scalar extraction — each entry yields one
    # date->nav point; not a bulk transform.
    for st in stanzas:
        if not isinstance(st, dict) or not st.get("date"):
            continue
        d = str(st["date"])
        if isinstance(st.get("nav"), (int, float)):
            nav_by_date[d] = float(st["nav"])
        elif isinstance(st.get("ret"), (int, float)):
            nav = nav * (1.0 + float(st["ret"]))
            nav_by_date[d] = nav
            saw_ret = True
    if not nav_by_date:
        return None, ("portfolio_overlay.yaml carries stanzas but no "
                      "nav/ret series (T4 backfill pending) — overlay "
                      "omitted")
    flag = ("overlay series compounded from per-week 'ret' fields"
            if saw_ret else None)
    return nav_by_date, flag


def report_dates_with_pages(reports_dir: Path) -> frozenset:
    """Dates that have a local dated report .md — only those get a
    report link (pre-report training weeks have no page to link to)."""
    dates = set()
    # justified: per-file stem parse over the dated-report glob — a
    # directory scan, not a data transform.
    for p in reports_dir.glob("*_analysis_report.md"):
        stem = p.stem
        for part in stem.split("_"):
            if len(part) == 10 and part[4] == "-" and part[7] == "-":
                dates.add(part)
                break
    return frozenset(dates)


# ------------------------------------------------------------------
# Inline-SVG equity chart
# ------------------------------------------------------------------


def _nice_ticks(vmin: float, vmax: float, n: int = 5) -> list:
    if vmax <= vmin:
        vmax = vmin + 1.0
    step = (vmax - vmin) / max(1, n - 1)
    return [vmin + i * step for i in range(n)]


def _svg_chart(series: Sequence[tuple], dates: Sequence[str],
               width: int = 1060, height: int = 400) -> str:
    """Base-100 indexed multi-line chart as an inline <svg>.

    ``series`` = ``[(label, color, {date: value}), ...]`` — each
    series is normalized to 100 at its first available date.
    """
    pad_l, pad_r, pad_t, pad_b = 56, 16, 18, 34
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    n = max(1, len(dates) - 1)

    norm: list[tuple] = []
    all_vals: list[float] = []
    # justified: per-series scalar normalization — builds the plot
    # point lists, not a bulk data transform.
    for label, color, by_date in series:
        pts = [(i, by_date[d]) for i, d in enumerate(dates)
               if d in by_date]
        if not pts:
            continue
        base = pts[0][1] or 1.0
        idx_pts = [(i, v / base * 100.0) for i, v in pts]
        norm.append((label, color, idx_pts))
        all_vals.extend(v for _, v in idx_pts)
    if not norm:
        return "<p><em>No series data to chart.</em></p>"

    vmin, vmax = min(all_vals), max(all_vals)
    if vmin == vmax:
        vmin, vmax = vmin - 1.0, vmax + 1.0
    span = vmax - vmin
    vmin, vmax = vmin - span * 0.06, vmax + span * 0.06

    def _x(i: float) -> float:
        return pad_l + plot_w * (i / n)

    def _y(v: float) -> float:
        return pad_t + plot_h * (1.0 - (v - vmin) / (vmax - vmin))

    out = [f'<svg viewBox="0 0 {width} {height}" '
           'xmlns="http://www.w3.org/2000/svg" role="img" '
           'aria-label="Equity curves, indexed to 100">']
    out.append(f'<rect x="0" y="0" width="{width}" height="{height}" '
               'fill="#ffffff"/>')
    # horizontal gridlines + y labels
    # justified: ≤6 tick positions — fixed small assembly.
    for t in _nice_ticks(vmin, vmax, 6):
        y = _y(t)
        out.append(f'<line x1="{pad_l}" y1="{y:.1f}" '
                   f'x2="{width - pad_r}" y2="{y:.1f}" '
                   'stroke="#e3e9ef" stroke-width="1"/>')
        out.append(f'<text x="{pad_l - 8}" y="{y + 4:.1f}" '
                   'text-anchor="end" font-size="11" fill="#667">'
                   f'{t:.0f}</text>')
    # base-100 reference line
    y100 = _y(100.0)
    if pad_t <= y100 <= pad_t + plot_h:
        out.append(f'<line x1="{pad_l}" y1="{y100:.1f}" '
                   f'x2="{width - pad_r}" y2="{y100:.1f}" '
                   'stroke="#b7c2cc" stroke-width="1" '
                   'stroke-dasharray="5,4"/>')
    # x labels: ~6 evenly spaced dates
    step = max(1, len(dates) // 6)
    # justified: ≤7 axis captions — fixed small assembly.
    for i in range(0, len(dates), step):
        out.append(f'<text x="{_x(i):.1f}" y="{height - 10}" '
                   'text-anchor="middle" font-size="11" fill="#667">'
                   f'{dates[i]}</text>')
    # axes
    out.append(f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" '
               f'y2="{pad_t + plot_h}" stroke="#9fb0bf"/>')
    out.append(f'<line x1="{pad_l}" y1="{pad_t + plot_h}" '
               f'x2="{width - pad_r}" y2="{pad_t + plot_h}" '
               'stroke="#9fb0bf"/>')
    # polylines
    # justified: one <polyline> per plotted series — DOM assembly.
    for label, color, pts in norm:
        points = " ".join(f"{_x(i):.1f},{_y(v):.1f}" for i, v in pts)
        out.append(f'<polyline points="{points}" fill="none" '
                   f'stroke="{color}" stroke-width="2">'
                   f'<title>{html.escape(label)}</title></polyline>')
    # legend (top-right, inside the plot area)
    lx, ly = width - pad_r - 210, pad_t + 6
    out.append(f'<rect x="{lx - 10}" y="{ly - 4}" width="220" '
               f'height="{18 * len(norm) + 10}" fill="#ffffff" '
               'stroke="#d0d7de" opacity="0.92"/>')
    # justified: ≤4 legend rows — fixed small assembly.
    for k, (label, color, _) in enumerate(norm):
        yy = ly + 8 + 18 * k
        out.append(f'<line x1="{lx}" y1="{yy}" x2="{lx + 24}" '
                   f'y2="{yy}" stroke="{color}" stroke-width="3"/>')
        out.append(f'<text x="{lx + 30}" y="{yy + 4}" font-size="12" '
                   f'fill="#333">{html.escape(label)}</text>')
    out.append("</svg>")
    return "".join(out)


# ------------------------------------------------------------------
# Tables
# ------------------------------------------------------------------


def _pct(v, digits: int = 1) -> str:
    return "—" if v is None else f"{v:.{digits}%}"


def _num(v, fmt: str) -> str:
    return "—" if v is None else fmt.format(v)


def _stats_table(stats: dict) -> str:
    rows = []
    # justified: ≤4 series rows — fixed small assembly over the
    # stats dict's declared series order.
    for key, label in _SERIES_ORDER:
        s = stats.get(key)
        if not s:
            continue
        seats = "—"
        if s.get("avg_long_seats") is not None:
            seats = (f"{s['avg_long_seats']:.1f} / "
                     f"{_num(s.get('avg_short_seats'), '{:.1f}')}")
        drag = (f"${s['cost_drag_total']:,.0f}"
                if s.get("cost_drag_total") is not None else "—")
        rows.append(
            f"<tr><td><strong>{html.escape(label)}</strong></td>"
            f"<td>{_pct(s.get('cum_return'))}</td>"
            f"<td>{_pct(s.get('ann_return'))}</td>"
            f"<td>{_pct(s.get('ann_vol'))}</td>"
            f"<td>{_num(s.get('sharpe'), '{:.2f}')}</td>"
            f"<td>{_pct(s.get('max_drawdown'))}</td>"
            f"<td>{_pct(s.get('hit_rate_vs_spy'), 0)}</td>"
            f"<td>{_pct(s.get('avg_turnover_per_rebal'), 0)}</td>"
            f"<td>{seats}</td><td>{drag}</td>"
            f"<td>{_pct(s.get('best_week'))}</td>"
            f"<td>{_pct(s.get('worst_week'))}</td></tr>")
    head = ("<tr><th>Series</th><th>Cum</th><th>Ann</th><th>Vol</th>"
            "<th>Sharpe</th><th>MaxDD</th><th>Hit vs SPY</th>"
            "<th>Turnover/rebal</th><th>Avg seats L/S</th>"
            "<th>Cost drag</th><th>Best wk</th><th>Worst wk</th></tr>")
    return ('<table class="sortable">' + head
            + "".join(rows) + "</table>")


def _seat_cell(seats: Sequence[dict]) -> str:
    if not seats:
        return "—"
    tickers = ", ".join(html.escape(str(s.get("ticker", "?")))
                        for s in seats)
    return f"{tickers} <em>({len(seats)})</em>"


def _positions_table(weeks: Sequence[dict],
                     report_dates: frozenset) -> str:
    head = ("<tr><th>Date</th><th>Long seats</th><th>Short seats</th>"
            "<th>Park</th><th>Week ret (net)</th><th>SPY</th>"
            "<th>NAV net</th><th>Report</th></tr>")
    rows = []
    # justified: per-week row assembly — HTML string building per
    # record, not a vectorizable transform.
    for w in weeks:
        park = "—"
        if w.get("park") and w.get("park_weight"):
            park = f"{html.escape(str(w['park']))} " \
                   f"{w['park_weight']:.0%}"
        elif w.get("park_weight"):
            park = f"{w['park_weight']:.0%} cash"
        ret = w.get("ret_net")
        cls = ""
        if isinstance(ret, (int, float)):
            cls = ' class="pos"' if ret >= 0 else ' class="neg"'
        # RRG-PORT-T7: link only when the dated report exists; weeks
        # with no report degrade to the plain date (the long-window
        # companion has ~594 reportless weeks — no dead links).
        report = html.escape(str(w.get("date", "—")))
        if w.get("date") in report_dates:
            stem = REPORT_STEM.format(date=w["date"])
            report = (f'<a href="{PAGES_BASE}/{stem}.html">'
                      "week report</a>")
        nav = (f"{w['nav_net']:,.0f}"
               if isinstance(w.get("nav_net"), (int, float)) else "—")
        rows.append(
            f"<tr><td>{html.escape(str(w.get('date', '?')))}</td>"
            f"<td>{_seat_cell(w.get('longs') or [])}</td>"
            f"<td>{_seat_cell(w.get('shorts') or [])}</td>"
            f"<td>{park}</td>"
            f"<td{cls}>{_pct(ret, 2)}</td>"
            f"<td>{_pct(w.get('ret_spy'), 2)}</td>"
            f"<td>{nav}</td><td>{report}</td></tr>")
    return ('<table class="sortable">' + head
            + "".join(rows) + "</table>")


# ------------------------------------------------------------------
# Page
# ------------------------------------------------------------------

_PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>{title}</title>
<style>
  body {{ font-family:'Segoe UI',Calibri,sans-serif; max-width:1180px; margin:32px auto; padding:0 24px; color:#1a1a1a; line-height:1.55; font-size:15px; }}
  h1 {{ font-size:26px; border-bottom:3px solid #2c5f8a; padding-bottom:8px; }}
  h2 {{ font-size:20px; color:#2c5f8a; margin-top:36px; border-bottom:1px solid #cdd7e0; padding-bottom:4px; }}
  h3 {{ font-size:16px; color:#444; }}
  table {{ border-collapse:collapse; width:100%; margin:14px 0; font-size:12.5px; }}
  th,td {{ border:1px solid #d0d7de; padding:6px 10px; text-align:left; vertical-align:top; }}
  th {{ background:#f0f4f8; }}
  tr:nth-child(even) td {{ background:#fafbfc; }}
  tr.x-lead td {{ background:#d4edda; }}
  tr.x-lag td {{ background:#f8d7da; }}
  td.pos {{ background:#d4edda; }}
  td.neg {{ background:#f8d7da; }}
  table.sortable th {{ cursor:pointer; user-select:none; }}
  table.sortable th:hover {{ background:#dce6ef; }}
  table.sortable th.sorted-asc::after  {{ content:" ▲"; font-size:10px; color:#2c5f8a; }}
  table.sortable th.sorted-desc::after {{ content:" ▼"; font-size:10px; color:#2c5f8a; }}
  code {{ background:#eef2f6; padding:1px 5px; border-radius:3px; font-size:12.5px; }}
  blockquote {{ border-left:4px solid #2c5f8a; background:#f4f8fb; margin:14px 0; padding:8px 16px; color:#333; }}
  blockquote p {{ margin:4px 0; }}
  .meta {{ color:#555; font-size:13.5px; }}
  .foot {{ margin-top:40px; padding-top:12px; border-top:1px solid #cdd7e0; color:#667; font-size:12.5px; }}
  .flag {{ color:#8a4b00; }}
</style></head><body>
{body}
<script>
document.querySelectorAll('table.sortable th').forEach(function(th){{
  th.addEventListener('click', function(){{
    var table=th.closest('table'), idx=[...th.parentNode.children].indexOf(th);
    var asc=!th.classList.contains('sorted-asc');
    table.querySelectorAll('th').forEach(function(h){{h.classList.remove('sorted-asc','sorted-desc');}});
    th.classList.add(asc?'sorted-asc':'sorted-desc');
    var rows=[...table.tBodies[0].rows];
    rows.sort(function(a,b){{
      var x=a.cells[idx].textContent.trim(), y=b.cells[idx].textContent.trim();
      var nx=parseFloat(x), ny=parseFloat(y);
      var cmp=(!isNaN(nx)&&!isNaN(ny))?nx-ny:x.localeCompare(y);
      return asc?cmp:-cmp;
    }});
    rows.forEach(function(r){{table.tBodies[0].appendChild(r);}});
  }});
}});
</script>
</body></html>"""


def render(backtest: dict,
           overlay_series: Optional[dict] = None,
           report_dates: frozenset = frozenset(),
           render_flags: Optional[Sequence[str]] = None,
           *, title: Optional[str] = None,
           lede: Optional[str] = None,
           source_label: str = "docs/rra/portfolio_backtest.json") -> str:
    """Render the standalone portfolio page from a backtest dict.

    RRG-PORT-T7 companion-page hooks: ``title`` overrides the page
    <title> and h1 (default: the published-book heading), ``lede`` adds
    an explanatory blockquote under the meta line (e.g. marking the
    page as the cal-2.0 long-window companion, not the published book),
    and ``source_label`` names the backtest JSON in the footer.
    """
    weeks = backtest.get("weeks") or []
    stats = backtest.get("stats") or {}
    dates = [str(w.get("date")) for w in weeks]
    nav_start = backtest.get("nav_start") or 100000.0

    series = [("RRA-130/30 (net)", "#2c5f8a",
               {str(w["date"]): w["nav_net"] for w in weeks
                if isinstance(w.get("nav_net"), (int, float))}),
              ("SPY 100%", "#8a97a5",
               {str(w["date"]): w["nav_spy"] for w in weeks
                if isinstance(w.get("nav_spy"), (int, float))})]
    if overlay_series:
        series.insert(1, ("Net-call overlay", "#c98a2d", overlay_series))
    chart = _svg_chart(series, dates)

    flags = list(backtest.get("flags") or [])
    flags.extend(render_flags or [])
    flag_items = "".join(
        f'<li class="flag">{html.escape(str(f))}</li>' for f in flags)
    caveats = [
        "Backtest over adjusted weekly closes; same-bar Friday-close "
        "execution (lookahead-free, mildly optimistic vs next-session "
        "execution — disclosed in the design).",
        "Costs modeled on the IBKR Pro Fixed table ($0.005/sh min $1 "
        "cap 1% of trade + 5 bps slippage + 50 bps/yr short borrow); "
        "headline curve is net-of-cost.",
        f"~{stats.get('rra_130_30_net', {}).get('n_intervals', '?')} "
        "weekly intervals — a tiny sample; every number on this page "
        "is illustrative, not a forecast.",
        "Unfilled long seats park in SPY (SGOV in flagged bearish "
        "regimes); the book is proceeds-funded — long gross = 100% + "
        "short gross.",
        "Rule parameters are calibrated on the Jan-2026+ computed "
        "window and are explicitly overfit-prone; see "
        "portfolio_calibration.md (internal) for the split results.",
        "Not investment advice. Mechanical backtest for research "
        "tracking only.",
    ]
    caveat_items = "".join(f"<li>{html.escape(c)}</li>"
                           for c in caveats)

    ev = backtest.get("eval_window") or {}
    h1 = title or "RRA Portfolio — 130/30 RRG Rules Book"
    lede_html = (f"<blockquote><p>{html.escape(lede)}</p></blockquote>"
                 if lede else "")
    # Default (publish) footer keeps its original bytes verbatim;
    # companion pages drop the publish-pipeline clause.
    pipeline_clause = (" — regenerated by the\nweekly publish pipeline"
                       if source_label == "docs/rra/portfolio_backtest.json"
                       else "")
    body = f"""
<h1>{html.escape(h1)}</h1>
{lede_html}
<p class="meta">Backtest generated {html.escape(str(backtest.get('generated_at', '?')))} ·
rules version <code>{html.escape(str(backtest.get('rules_version', '?')))}</code> ·
calibrated_through <code>{html.escape(str(backtest.get('calibrated_through')))}</code> ·
{html.escape(str(ev.get('first', '?')))} → {html.escape(str(ev.get('last', '?')))}
({html.escape(str(ev.get('n_weeks', '?')))} weekly obs) ·
universe {html.escape(str(backtest.get('universe_size', '?')))} ETFs ·
NAV start ${nav_start:,.0f} ·
{html.escape(str(backtest.get('execution', '')))}</p>

<h2>Equity curves (indexed to 100)</h2>
{chart}
<p class="meta">Dashed grey line = base 100. Headline is the net-of-cost
RRA-130/30 sleeve; the gross sleeve is in the stats table below.</p>

<h2>Headline stats</h2>
{_stats_table(stats)}

<h2>Weekly positions</h2>
{_positions_table(weeks, report_dates)}

<h2>Flags &amp; caveats</h2>
{"<ul>" + flag_items + "</ul>" if flags else "<p>Engine flags: none.</p>"}
<ul>{caveat_items}</ul>

<div class="foot">
Rules version <code>{html.escape(str(backtest.get('rules_version', '?')))}</code>
(calibrated_through <code>{html.escape(str(backtest.get('calibrated_through')))}</code>) produced this backtest.
Rendered by <code>scripts/rrg_portfolio_html.py</code> from
<code>{html.escape(str(source_label))}</code>{pipeline_clause}. Reports index:
<a href="{PAGES_BASE}/report_index.md">report_index.md</a>.
</div>
"""
    return _PAGE.format(
        title=title or "RRA Portfolio — 130/30 RRG rules book",
        body=body)


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--backtest", type=Path, default=BACKTEST_JSON,
                    help="engine backtest JSON (default: "
                         "docs/rra/portfolio_backtest.json)")
    ap.add_argument("--overlay", type=Path, default=OVERLAY_YAML,
                    help="Net-call overlay stanzas YAML (optional; "
                         "default: docs/rra/portfolio_overlay.yaml)")
    ap.add_argument("--reports-dir", type=Path, default=DOCS_RRA,
                    help="dir of dated report .md files for the "
                         "per-week report links (default: docs/rra)")
    ap.add_argument("--out", type=Path, default=OUT_HTML,
                    help="write .html here (default: "
                         "docs/rra/portfolio.html; '-' = stdout)")
    ap.add_argument("--no-overlay", action="store_true",
                    help="skip the Net-call overlay entirely (companion "
                         "pages like the RRG-PORT-T7 long-window book)")
    ap.add_argument("--title", default=None,
                    help="override the page <title> and h1 heading")
    ap.add_argument("--lede", default=None,
                    help="intro paragraph rendered as a blockquote under "
                         "the meta line (e.g. marking a companion page "
                         "as not the published book)")
    args = ap.parse_args(argv)

    backtest = load_backtest(args.backtest)
    overlay_series, overlay_flag = ((None, None) if args.no_overlay
                                    else load_overlay(args.overlay))
    report_dates = report_dates_with_pages(args.reports_dir)
    flags = [overlay_flag] if overlay_flag else []
    # Footer source label: docs/rra-relative when the JSON lives there
    # (keeps the publish footer's original text byte-identical).
    source_label = (f"docs/rra/{args.backtest.name}"
                    if args.backtest.resolve().parent == DOCS_RRA
                    else str(args.backtest))
    page = render(backtest, overlay_series=overlay_series,
                  report_dates=report_dates, render_flags=flags,
                  title=args.title, lede=args.lede,
                  source_label=source_label)

    if str(args.out) == "-":
        sys.stdout.write(page)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(page, encoding="utf-8")
        print(f"wrote {args.out} ({len(page)} bytes)", file=sys.stderr)
    if overlay_flag:
        print(f"NOTE: {overlay_flag}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
