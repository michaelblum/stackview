"""Compare fixed sets of claims using independently supplied evidence labels."""
import csv
import re

SEATS = ("A", "B", "C")
STEPS = ("walk", "review", "check", "decide")
SME_STATES = ("pending", "accepted", "revised", "rejected")
COLUMNS = ("id", "first_seen", "initial_by", "impact", "truth", "evidence",
           "after_check", "final", "reason", "sme")


def require(test, message):
    if not test:
        raise ValueError(message)


def scores(path, participants=SEATS, stages=None):
    """Score the same adjudicated claims against every snapshot. Never label claims."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        require(tuple(rows.fieldnames or ()) == COLUMNS, "Restore the original CSV header.")
        items = {}
        for nr, entry in enumerate(rows, 2):
            require(None not in entry and None not in entry.values(), f"Malformed CSV row {nr}")
            rec = {k: v.strip() for k, v in entry.items()}
            key = rec["id"]
            require(re.fullmatch(r"F[0-9]{1,6}", key) and key not in items,
                    f"Row {nr}: use a unique numeric finding ID like F01.")
            require(rec["first_seen"] in STEPS, f"{key}: invalid first_seen")
            if stages is not None:
                require(stages[rec["first_seen"]], f"{key}: no accepted reports for that step")
            members = rec["initial_by"].split("+") if rec["initial_by"] else []
            require(set(members) <= set(SEATS) and len(members) == len(set(members)),
                    f"{key}: use A, B, C, A+B, etc.")
            require(set(members) <= set(participants), f"{key}: check missing or excluded seats.")
            require(bool(members) == (rec["first_seen"] in STEPS[:2]),
                    f"{key}: only initial findings have initial_by.")
            require(rec["impact"] in ("critical", "high", "medium", "low"), f"{key}: impact")
            require(rec["truth"] in ("true", "false", "unknown"), f"{key}: truth")
            require(rec["truth"] == "unknown" or rec["evidence"], f"{key}: missing proof")
            require(rec["sme"] in SME_STATES, f"{key}: invalid SME status")
            require(all(rec[c] in ("keep", "drop", "open") for c in ("after_check", "final")),
                    f"{key}: dispositions must be keep/drop/open.")
            require(rec["first_seen"] != "decide" or rec["after_check"] == "open",
                    f"{key}: a new decision-stage finding has no prior decision.")
            require(rec["reason"], f"{key}: missing rationale")
            rec["who"] = set(members)
            items[key] = rec
    if not items:
        return {"status": "No findings entered. Inspect coverage before drawing conclusions."}

    def pick(pred):
        return {key for key, item in items.items() if pred(item)}

    solo = {s: pick(lambda r: s in r["who"]) for s in SEATS if s in participants}
    initial = set().union(*solo.values())
    true = pick(lambda r: r["truth"] == "true")
    false = pick(lambda r: r["truth"] == "false")
    high = pick(lambda r: r["impact"] in ("critical", "high"))
    after = pick(lambda r: r["after_check"] == "keep")
    final = pick(lambda r: r["final"] == "keep")

    def measure(keys):
        judged = len(keys & (true | false))
        return dict(claims=len(keys), confirmed_high_or_critical=len(keys & true & high),
                    confirmed=len(keys & true), false_alarms=len(keys & false),
                    unverified=len(keys - true - false),
                    precision_among_resolved=round(len(keys & true) / judged, 3) if judged else None)

    def delta(left, right):
        return dict(confirmed_added=sorted((right - left) & true),
                    confirmed_no_longer_retained=sorted((left - right) & true),
                    false_alarms_no_longer_retained=sorted((left - right) & false),
                    false_alarms_added=sorted((right - left) & false))
    by_seat = {s: {**measure(ids), "unique_confirmed":
               sorted(ids & true & pick(lambda r: r["who"] == {s}))} for s, ids in solo.items()}

    def baseline_rank(seat):
        row = by_seat[seat]
        return (row["confirmed_high_or_critical"], row["confirmed"], -row["false_alarms"])

    best = max(map(baseline_rank, solo), default=None)
    leaders = [s for s in solo if baseline_rank(s) == best] if true & initial else []
    checked = stages is None or stages.get("check")
    decided = stages is None or stages.get("decide")
    return dict(solo=by_seat, stage_receipts=stages,
                final_vs_best={s: delta(solo[s], final) for s in leaders},
                unavailable=sorted(set(SEATS)-set(participants)),
                provisional_best_solo=leaders,
                pooling_vs_best={s: delta(solo[s], initial) for s in leaders},
                pooled=measure(initial), after_check=measure(after) if checked else None,
                final=measure(final), check_effect=delta(initial, after) if checked else None,
                decision_effect=delta(after, final) if decided else None, total_effect=delta(initial, final),
                dropped_valid=sorted(true & pick(lambda r: r["final"] == "drop")),
                open_items=sorted(pick(lambda r: r["final"] == "open")),
                open_valid=sorted(true & pick(lambda r: r["final"] == "open")),
                confirmed_false_alarms_dropped=sorted(initial & false &
                                                     pick(lambda r: r["final"] == "drop")),
                sme_by_claim={v: sorted(pick(lambda r: r["sme"] == v)) for v in SME_STATES})
