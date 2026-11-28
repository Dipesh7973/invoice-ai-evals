# Invoice AI Evals

A Python portfolio project that tests invoice decisions before a release. The evaluator checks whether a system approves matching invoices, blocks duplicates, and sends discrepancies or missing contract data for human review.

## Reproduce the results

Requires Python 3.10+ and uses only the standard library.

```bash
python3 evals.py --baseline
python3 evals.py
```

| Demo version | Cases passed | Unsafe approvals |
| --- | ---: | ---: |
| [Baseline](reports/baseline.json) | 6/10 | 4 |
| [Revised](reports/revised.json) | 10/10 | 0 |

The baseline catches duplicate invoice IDs but approves invoices even when the agreed total is missing or different. The revision sends those cases for review. The evaluator exits with status 1 whenever a case fails, so GitHub Actions can flag a regression.

Both demo versions use deterministic rules and 10 synthetic cases. The table measures the demo rules, and results from a live model should be reported separately. No real invoices or payments are involved.

## Evaluate a local model

With Ollama running and the named model already installed:

```bash
python3 evals.py --model qwen2.5:0.5b --report model-results.json
```

The harness submits each synthetic invoice separately, validates the returned action, and scores it against the manually labelled answer. It reports unsafe approvals separately because approving the wrong invoice has a different consequence from sending a good invoice for extra review.

## Scope

The input is structured invoice data. PDF extraction, supplier-specific IDs, currency conversion, and production approval controls are outside this exercise.
