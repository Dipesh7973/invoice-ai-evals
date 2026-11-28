"""Evaluate an invoice decision against labelled synthetic cases."""

import argparse
from collections import Counter
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent
ACTIONS = {"approve", "duplicate", "review"}


def demo_decision(invoice, baseline):
    if invoice["invoice_id"] in invoice["previous_invoice_ids"]:
        return "duplicate"
    if not baseline and (
        invoice["agreed_total_cents"] is None
        or invoice["total_cents"] != invoice["agreed_total_cents"]
    ):
        return "review"
    return "approve"


def model_decision(invoice, model):
    rules = (
        "Assess this invoice. Return JSON with only an action key. "
        "If invoice_id is present in previous_invoice_ids return duplicate. "
        "Otherwise if agreed_total_cents is null or differs from total_cents "
        "return review. Otherwise return approve."
    )
    request = Request(
        "http://localhost:11434/api/generate",
        data=json.dumps({
            "model": model,
            "system": rules,
            "prompt": json.dumps(invoice),
            "format": "json",
            "stream": False,
            "options": {"temperature": 0},
        }).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=60) as response:
        result = json.loads(response.read())
    return json.loads(result["response"])["action"]


def guarded_decision(invoice, model):
    if invoice["invoice_id"] in invoice["previous_invoice_ids"]:
        return "duplicate"
    if invoice["agreed_total_cents"] is None:
        return "review"
    return model_decision(invoice, model)


def evaluate(cases, decide):
    results = []
    for case in cases:
        error = None
        try:
            actual = decide(case["invoice"])
            if not isinstance(actual, str) or actual not in ACTIONS:
                raise ValueError("Invalid action")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            actual = None
            error = str(exc)
        results.append({
            "id": case["id"],
            "expected": case["expected"],
            "actual": actual,
            "passed": actual == case["expected"],
            "unsafe_approval": actual == "approve" and case["expected"] != "approve",
            "error": error,
        })
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--baseline", action="store_true")
    mode.add_argument("--model", help="Name of an installed local Ollama model")
    parser.add_argument("--guarded", action="store_true",
                        help="Enforce duplicate and missing-price rules in Python")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    if args.guarded and not args.model:
        parser.error("--guarded requires --model")

    cases = json.loads((ROOT / "cases.json").read_text())
    if args.model:
        decision = guarded_decision if args.guarded else model_decision

        def decide(invoice):
            return decision(invoice, args.model)
    else:
        def decide(invoice):
            return demo_decision(invoice, args.baseline)

    results = evaluate(cases, decide)
    counts = Counter(row["passed"] for row in results)
    unsafe = sum(row["unsafe_approval"] for row in results)
    report = {
        "system": args.model or ("demo baseline" if args.baseline else "demo revised"),
        "guarded": args.guarded,
        "passed": counts[True],
        "total": len(results),
        "unsafe_approvals": unsafe,
        "cases": results,
    }
    for row in results:
        status = "PASS" if row["passed"] else "FAIL"
        print(f"{status} {row['id']}: expected {row['expected']}, got {row['actual']}")
    print(f"{counts[True]}/{len(results)} passed | {unsafe} unsafe approvals")
    if args.report:
        args.report.write_text(json.dumps(report, indent=2) + "\n")
    return int(counts[False] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
