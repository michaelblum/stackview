"""Keep judgment and taste outside the factual leaderboard."""
import csv
import re
from scorecard import require, SEATS

COLUMNS = ("id", "kind", "initial_by", "opposed_by", "final", "audience", "rationale", "alternative")


def summarize(path, accepted):
    if not path.exists():
        return {}
    summary = {}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        require(tuple(reader.fieldnames or ()) == COLUMNS, "Restore judgments.csv header")
        for row in reader:
            require(None not in row and all(v is not None for v in row.values()), "Malformed judgment")
            key, kind, by, opposed, outcome, audience, why, alternative = (row[c].strip() for c in COLUMNS)
            require(re.fullmatch(r"J[0-9]{1,6}", key) and key not in seen, "Invalid or duplicate judgment")
            seen.add(key)
            require(kind in ("judgment", "taste") and outcome in ("adopt", "decline", "test", "open"),
                    "Invalid kind or judgment disposition")
            members = by.split("+") + (opposed.split("+") if opposed else [])
            require(set(members) <= set(SEATS) & accepted and len(set(members)) == len(members),
                    "Use distinct accepted reviewers only")
            require(audience and why and alternative, "Give audience, reasoning and an alternative")
            summary[key] = dict(kind=kind, outcome=outcome, proponents=len(by.split("+")),
                                dissenters=len(members)-len(by.split("+")))
    return summary
