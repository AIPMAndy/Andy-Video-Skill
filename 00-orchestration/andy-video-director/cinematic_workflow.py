"""Offline manifest checks for an independently authored cinematic workflow.
Inspired by zahT3/china (see CINEMATIC-WORKFLOW.md). No generation or network calls.
"""
from pathlib import Path
import math
import statistics

KINDS = {"owned-footage", "licensed-footage", "still", "code", "3d", "generated-video"}

def number(x):
    return type(x) in (int, float) and math.isfinite(x)

def integer(x):
    return type(x) is int and x >= 0

def normalized(x):
    return number(x) and 0 <= x <= 1

def recorded(x):
    return isinstance(x, str) and bool(x.strip())

def cadence_ratio(steps):
    """Median displacement for each four-step phase relative to the other phases.
    This is a screening heuristic for supplied measurements, not optical flow.
    """
    if not isinstance(steps, list) or len(steps) < 12 or any(not number(x) or x < 0 for x in steps):
        return None
    phases = [statistics.median(steps[i::4]) for i in range(4)]
    if max(phases) < 0.05:
        return 1.0
    return max(v / max(0.05, statistics.median(phases[:i] + phases[i+1:]))
               for i, v in enumerate(phases))

def audit(manifest, assets_root):
    errors, warnings = [], []
    root = Path(assets_root).resolve()
    def check(ok, msg):
        if not ok:
            errors.append(msg)
    def file_ok(value):
        if not recorded(value):
            return False
        path = Path(value)
        if path.is_absolute() or ".." in path.parts:
            return False
        resolved = (root / path).resolve()
        return resolved.is_relative_to(root) and resolved.is_file()
    if not isinstance(manifest, dict):
        raise ValueError("manifest must be a JSON object")
    check(recorded(manifest.get("version")), "version missing")
    check(recorded(manifest.get("reference_provenance")), "reference provenance missing")
    fps, total = manifest.get("fps"), manifest.get("total_frames")
    check(integer(fps) and fps > 0, "fps must be positive integer")
    check(integer(total) and total > 0, "total_frames must be positive integer")
    check(manifest.get("aspect") in {"16:9", "9:16", "1:1", "4:3", "3:4"}, "unsupported aspect")
    target, tol, gap_tol = (manifest.get(k) for k in ("anchor_target", "anchor_tolerance", "cut_gap_tolerance"))
    check(normalized(target) and normalized(tol) and normalized(gap_tol), "invalid normalized anchor/gap parameters")
    shots = manifest.get("shots")
    if not isinstance(shots, list) or not shots:
        errors.append("shots must be nonempty")
        shots = []
    cursor, ids = 0, set()
    for i, shot in enumerate(shots):
        label = f"shot {i+1}"
        if not isinstance(shot, dict):
            errors.append(f"{label}: invalid object")
            continue
        sid, start, end = shot.get("id"), shot.get("start_frame"), shot.get("end_frame")
        check(recorded(sid) and sid not in ids, f"{label}: missing or duplicate id")
        if recorded(sid):
            ids.add(sid)
        if integer(start) and integer(end) and start == cursor and end > start:
            cursor = end
        else:
            errors.append(f"{label}: noncontiguous/invalid frame range")
        check(shot.get("kind") in KINDS, f"{label}: invalid production kind")
        check(file_ok(shot.get("asset")), f"{label}: asset missing or unsafe")
        check(file_ok(shot.get("evidence")), f"{label}: measurement evidence missing or unsafe")
        check(recorded(shot.get("source")) and recorded(shot.get("license")) and shot.get("rights_confirmed") is True,
              f"{label}: source/license/rights not recorded")
        check(shot.get("human_selected") is True, f"{label}: human selection not recorded")
        anchor = shot.get("anchor_y")
        check(normalized(anchor) and normalized(target) and normalized(tol) and abs(anchor-target) <= tol,
              f"{label}: anchor missing/outside tolerance")
        if shot.get("match_next") is True:
            nxt = shots[i+1] if i+1 < len(shots) else None
            a, b = shot.get("exit_line"), nxt.get("entry_line") if isinstance(nxt, dict) else None
            valid = isinstance(a, list) and isinstance(b, list) and len(a) == len(b) and len(a) >= 3 and all(normalized(x) for x in a+b)
            check(valid and normalized(gap_tol) and statistics.mean(abs(x-y) for x,y in zip(a,b)) <= gap_tol,
                  f"{label}: match-cut line evidence missing or gap too large")
        elif shot.get("match_next") is not False:
            errors.append(f"{label}: match_next must be boolean")
        if shot.get("kind") == "generated-video":
            ratio = cadence_ratio(shot.get("motion_steps_px"))
            check(ratio is not None and ratio <= 1.35, f"{label}: missing cadence data or periodic imbalance > 1.35")
            if ratio is not None and max(shot["motion_steps_px"]) < 0.05:
                warnings.append(f"{label}: near-static displacement; cadence inconclusive")
    check(cursor == total, "timeline does not equal total_frames")

    quote = manifest.get("quote")
    if not isinstance(quote, dict):
        errors.append("quote missing")
        quote = {}
    check(recorded(quote.get("id")) and quote.get("currency") in {"CNY", "USD"}, "invalid quote ID/currency")
    lines = quote.get("lines")
    amount = 0
    if not isinstance(lines, list):
        errors.append("quote lines must be a list")
        lines = []
    for i, line in enumerate(lines):
        if not isinstance(line, dict):
            errors.append(f"quote line {i+1}: invalid object")
            continue
        vals = [line.get(k) for k in ("unit_price_minor", "units", "max_retry_units")]
        valid = all(integer(v) for v in vals) and all(recorded(line.get(k)) for k in ("provider", "model", "output", "unit"))
        check(valid, f"quote line {i+1}: missing cost/billing details")
        if valid:
            price, units, retries = vals
            amount += price*(units+retries)
    check(integer(quote.get("worst_case_minor")) and quote["worst_case_minor"] == amount, "quote total mismatch")
    if amount > 0:
        approval = quote.get("approval")
        check(isinstance(approval, dict) and recorded(approval.get("human_reference"))
              and approval.get("quote_id") == quote.get("id")
              and type(approval.get("amount_minor")) is int and approval["amount_minor"] == amount,
              "paid quote requires matching recorded human approval")
    return {"status": "blocked" if errors else "manifest-check-passed",
            "errors": errors, "warnings": warnings, "shot_count": len(shots),
            "worst_case_minor": amount, "currency": quote.get("currency"),
            "rendered": False, "note": "Checks supplied records only; no pixel, price, rights, human-approval or final MP4 verification."}
