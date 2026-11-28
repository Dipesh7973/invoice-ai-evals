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

## Live Ollama benchmark

These results were observed locally on the same 10 synthetic cases, with one run per configuration. The demo results above measure deterministic rules.

| Configuration | Passed | Unsafe approvals |
| --- | ---: | ---: |
| Qwen 2.5 0.5B | 4/10 | 1 |
| Qwen 2.5 3B | 8/10 | 1 |
| Qwen 2.5 3B with a prompt clarification | 8/10 | 1 |
| Qwen 2.5 3B with Python safeguards | 9/10 | 0 |

The 0.5B model approved an exact duplicate. The 3B model caught that duplicate but approved an invoice with no agreed price. Repeating the missing-price rule in the prompt left that failure in place. The Python safeguard checked exact duplicates first and sent invoices with a missing agreed price for review before calling the model. The guarded workflow still raised a false duplicate when history contained a different invoice ID.

Compare raw and guarded runs with separate reports:

```bash
python3 evals.py --model qwen2.5:3b --report model-results-3b.json
python3 evals.py --model qwen2.5:3b --guarded --report model-results-3b-guarded.json
```

These commands use the checked-in prompt. The scores above describe the reported local runs on this small fixture set.

## Scope

The input is structured invoice data. PDF extraction, supplier-specific IDs, currency conversion, and production approval controls are outside this exercise.
