"""Claude independent re-derivation of the H1 exit-only calibration (addendum 1 section 5, P0) from Codex's
retained raw IEX minute pages. Written without reading Codex's engine; compares only against its saved CSV."""
import csv, glob, json, sys
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York"); root = sys.argv[1]
inp = json.load(open(f"{root}/inputs.json")); plan = json.load(open(f"{root}/minute-cache/plan.json"))
bars = {}
for i, w in enumerate(plan["windows"], 1):
    for page in sorted(glob.glob(f"{root}/minute-cache/window-{i:02d}-page-*.json")):
        for b in json.load(open(page))["bars"]:
            bars.setdefault(w["symbol"], {})[b["t"]] = b
def ts(s): return datetime.fromisoformat(s.replace(" ", "T").replace("Z", "+00:00"))
saved = {r["outcome_id"]: r for r in csv.DictReader(open(f"{root}/calibration/calibration.csv"))}
out = []; matches = 0
for t in inp["trades"]:
    fill_at = ts(t["fill"]["filled_at"]); fill = t["fill"]["price"]; stop = t["placed_stop"]; target = t["placed_target"]
    due = datetime.fromisoformat(t["due_session"]).date()
    seq = sorted((ts(k), b) for k, b in bars[t["symbol"]].items())
    res = None
    entry_minute = fill_at.replace(second=0, microsecond=0)
    for at, b in seq:
        loc = at.astimezone(ET)
        if not (time(9, 30) <= loc.time() < time(16, 0)) or at < entry_minute: continue
        if at == entry_minute:
            if b["l"] <= stop or b["h"] >= target: res = ("ambiguous", at, None); break
            continue
        if loc.date() == due and loc.time() >= time(9, 35):
            res = ("time_expiry", at, b["o"]); break
        hit_s, hit_t = b["l"] <= stop, b["h"] >= target
        if hit_s and hit_t: res = ("ambiguous", at, None); break
        if hit_s: res = ("stop", at, min(stop, b["o"])); break
        if hit_t: res = ("target", at, max(target, b["o"])); break
    reason, at, px = res if res else ("unresolved", None, None)
    r = (px - fill) / (fill - stop) if px is not None else None
    rec = t["recorded_reason"]; manual = t["manual_exit"]
    match = (not manual) and reason == rec and r is not None and abs(r - t["recorded_gross_r"]) <= 0.1
    matches += match
    s = saved[t["outcome_id"]]
    agree = (s["modeled_exit_reason"] == reason and px is not None and abs(float(s["modeled_exit_price"]) - px) < 1e-9
             and (s["match"] == "True") == match)
    out.append((t["symbol"], t["fill"]["filled_at"][:10], reason, at.isoformat() if at else None, px, round(r, 6) if r is not None else None, rec, t["recorded_gross_r"], match, "AGREES" if agree else "DIFFERS"))
for o in out: print(*o)
print("MATCHES", matches, "of", len(out), "| rows agreeing with Codex CSV:", sum(o[-1] == "AGREES" for o in out))
