# Golden set

`golden_set.json` is the reviewable set of agent scenarios. It includes normal questions, a Part 1 prediction-tool request, English and Arabic prompt-injection attempts, and an Arabic-Indic numeric identifier.

## Automated checks

Run the deterministic guardrail evaluation from the repository root:

```bash
PYTHONPATH=. python -m llm.eval.run_golden_set
```

The evaluator checks that every case has a unique ID and required fields, that blocked cases are rejected by the input guardrails, and that ordinary/tool-request cases pass the input guardrails. GitHub Actions runs this evaluator alongside the Python tests and Ruff lint.

## What this does not measure

The deterministic evaluator does not start Ollama, generate answers, verify live model tool selection, or score Arabic response quality. Those checks require a live model and the Part 1 API. Do not describe this CI job as a live LLM quality evaluation or as proof of model-quality non-regression.
