"""Render an offline comparison. Only controlled IDs and aggregate counts leave the ledger."""
import json
import sys
from html import escape
from pathlib import Path

from scorecard import scores

TITLE = "Review with Jury"
COLUMNS = ("Review", "Findings", "Confirmed", "High or critical", "False", "Unknown", "Precision")


def demo():
    path = Path(__file__).resolve().parents[1] / "references" / "demo.csv"
    return scores(path, stages={"walk": 3, "review": 3, "check": 3, "decide": 3})


def rows(card):
    stages = card.get("stage_receipts") or {}
    groups = [("Juror " + k, v) for k, v in card["solo"].items()]
    groups.append(("Pooled", card["pooled"]))
    if stages.get("check"):
        groups.append(("After checks", card["after_check"]))
    groups.append(("Final selection", card["final"]))
    for name, m in groups:
        v = m["precision_among_resolved"]
        yield (name, str(m["claims"]), str(m["confirmed"]), str(m["confirmed_high_or_critical"]),
               str(m["false_alarms"]), str(m["unverified"]), f"{v:.1%}" if v is not None else "—")


def preferences(card):
    for key, item in card.get("judgments", {}).items():
        yield key + " · " + item["kind"], (f'{item["outcome"]} · {item["proponents"]} supporting · '
                                            f'{item["dissenters"]} dissenting · outside factual ranking')


def details(card):
    yield from preferences(card)
    def ids(values):
        return ", ".join(values) if values else "none"

    stages = card.get("stage_receipts") or {}
    yield "Accepted reports", " · ".join(f"{step} {n}" for step, n in stages.items())
    if card["unavailable"]:
        yield "Outside the comparison", ids(card["unavailable"])
    if not card["provisional_best_solo"]:
        yield "Solo benchmark", "Insufficient confirmed evidence"
    for key, diff in card["final_vs_best"].items():
        yield "Final versus solo " + key, ("added " + ids(diff["confirmed_added"]) +
                                          " · lost " + ids(diff["confirmed_no_longer_retained"]))
    yield "Pooling", f'{card["pooled"]["confirmed"]} confirmed across independent audits'
    for label, field, step in (("Cross-check", "check_effect", "check"),
                               ("Final deliberation", "decision_effect", "decide")):
        if stages.get(step):
            diff = card[field]
            yield label, ("confirmed added " + ids(diff["confirmed_added"])
                          + " · no longer retained " + ids(diff["confirmed_no_longer_retained"]))
        else:
            yield label, "No accepted reports"
    yield "Refuted and dropped", ids(card["confirmed_false_alarms_dropped"])
    yield "Confirmed but dropped", ids(card["dropped_valid"])
    yield "Open findings", ids(card["open_items"])


NOTE = ("Precision covers resolved findings only. The retrospective solo benchmark prioritizes "
        "confirmed high-impact findings, then all confirmed findings, then fewer false alarms. "
        "A single review cannot establish general performance.")


def markdown(card, demo):
    if "status" in card:
        return "\n".join([card["status"], *(f"- {k} — {v}" for k,v in preferences(card))])
    out = ["# " + TITLE, "", "Synthetic example · No models called" if demo else "Run comparison", "",
           "| " + " | ".join(COLUMNS) + " |", "| --- |" + " ---: |" * (len(COLUMNS) - 1)]
    out.extend("| " + " | ".join(row) + " |" for row in rows(card))
    out.append("")
    out.extend(f"- **{name}** — {value}" for name, value in details(card))
    return "\n".join(out + ["", NOTE])


def html(card, demo):
    if "status" in card:
        return "<!doctype html><meta charset=utf-8><title>Review with Jury</title><pre>" + escape(markdown(card, demo)) + "</pre>"
    template = (Path(__file__).resolve().parents[1] / "references" / "scorecard.html").read_text(
        encoding="utf-8")
    data = list(rows(card))
    scale = max(1, max(int(r[1]) for r in data))
    records, bars = [], []
    for row in data:
        name, n, good, _, false, unknown, _ = row
        bars.append(f'<div class="plot"><span>{escape(name)}</span><div class="track">'
                    + "".join(f'<i class="{k}" style="width:{100 * int(v)/scale:.3f}%"></i>'
                              for k, v in (("true", good), ("false", false), ("unknown", unknown)))
                    + f'</div><b>{good}/{n}</b></div>')
        records.append('<tr><th scope="row">' + escape(name) + "</th>" +
                       "".join(f"<td>{escape(c)}</td>" for c in row[1:]) + "</tr>")
    evidence = "".join("<dt>" + escape(k) + "</dt><dd>" + escape(v) + "</dd>"
                       for k, v in details(card))
    return template.format(label="Synthetic example · No models called" if demo else "Run comparison",
                           title=TITLE, note=NOTE, bars="".join(bars), details=evidence,
                           columns="".join(f'<th scope="col">{c}</th>' for c in COLUMNS),
                           records="".join(records))


def output(card, args, demo=False):
    if args.format == "json":
        text = json.dumps(card if "schema" in card else {"synthetic": demo, **card}, indent=2)
    else:
        text = (html if args.format == "html" else markdown)(card, demo)
    payload = (text.rstrip() + "\n").encode("utf-8")
    if args.out:
        with args.out.expanduser().open("xb") as stream:
            stream.write(payload)
    else:
        sys.stdout.buffer.write(payload)
