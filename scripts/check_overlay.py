"""RRG-PORT-T4-AC1: validate docs/rra/portfolio_overlay.yaml stanzas.

Contract = .devin/skills/analyze_rra/SKILL.md "Portfolio overlay stanza":
a YAML list; each stanza {date, net_call, weights {ticker: NAV fraction},
park?, note?, nav?, ret?} — long-only, sum(weights) <= 1.0, residual
parks SPY unless park: SGOV.
"""
import glob
import re
import sys

import yaml

STANZA_KEYS = {"date", "net_call", "weights", "park", "note", "nav", "ret"}

stanzas = yaml.safe_load(open("docs/rra/portfolio_overlay.yaml",
                              encoding="utf-8"))
assert isinstance(stanzas, list), "overlay must be a YAML list of stanzas"

report_dates = sorted(
    re.search(r"(\d{4}-\d{2}-\d{2})_analysis_report", f).group(1)
    for f in glob.glob("docs/rra/*_analysis_report*.md"))
sd = sorted(s["date"] for s in stanzas)
assert sd == report_dates, (len(sd), len(report_dates),
                            set(report_dates) - set(sd))

# universe = tickers named across all dated reports
universe = set()
for f in glob.glob("docs/rra/*_analysis_report*.md"):
    universe.update(re.findall(r"\b[A-Z]{2,6}\b",
                               open(f, encoding="utf-8").read()))

bad = []
for s in stanzas:
    assert set(s) <= STANZA_KEYS, (s["date"], set(s) - STANZA_KEYS)
    w = s["weights"]
    assert isinstance(w, dict) and w, s["date"]
    bad += [(s["date"], t) for t in w if t not in universe]
    assert all(0 < v <= 1.0 for v in w.values()), s["date"]
    assert sum(w.values()) <= 1.0 + 1e-9, (s["date"], sum(w.values()))
    assert s.get("park") in (None, "SGOV"), (s["date"], s["park"])
    assert s["net_call"] and isinstance(s["net_call"], str), s["date"]
assert not bad, f"non-universe tickers: {bad}"

# equity series (T4 backfill): nav on every stanza, ret on stanzas 2+
assert stanzas[0].get("nav") == 100.0, stanzas[0].get("nav")
for i, s in enumerate(stanzas):
    assert isinstance(s.get("nav"), (int, float)), (s["date"], "nav")
    if i > 0:
        assert isinstance(s.get("ret"), (int, float)), (s["date"], "ret")

print(f"{len(stanzas)} stanzas OK — dates match, weights sum <=1.0, "
      f"all tickers in report universe, nav/ret series complete")
sys.exit(0)
