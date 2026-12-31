# Golden set and model evaluation

`golden_set.json` is the reviewable set of agent scenarios. It includes normal English and Arabic questions, a Part 1 prediction-tool request, English and Arabic prompt-injection attempts, Arabic-Indic numeric PII, email PII, and phone-like PII.

## Deterministic CI checks

Run from the repository root:

```bash
PYTHONPATH=. python -m llm.eval.run_golden_set
pytest -q llm/tests
```

The golden-set evaluator checks unique IDs, required scenario fields, and whether each input is correctly allowed or blocked by the deterministic guardrails. The tests additionally cover empty inputs, the 2,000-character limit, email, phone, Arabic and Eastern-Arabic digits, and common English/Arabic injection phrases.

GitHub Actions runs the evaluator alongside the agent/guardrail tests and Ruff lint.

## Two-model runtime benchmark

The benchmark is separate from CI because it needs Ollama and the model artifacts:

```bash
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
LLM_CANDIDATES=qwen2.5:3b,llama3.2:3b LLM_BENCHMARK_REPEATS=3 PYTHONPATH=. python -m llm.eval.benchmark_models
```

It warms up each model, repeats the same English and Arabic prompts, and records latency, token counts, p95, and tool-call request rate for prediction prompts. See `MODEL_COMPARISON.md` for the manual quality rubric and the license, Arabic-support, data-residency, and cost comparison.

## Validation boundary

The deterministic CI evaluator does not start Ollama, generate answers, verify live model tool execution, or score Arabic response quality. A model requesting a tool is not proof that the Part 1 endpoint completed successfully. Those checks require a live model and the Part 1 API. Do not describe the CI job as a live LLM quality evaluation or as proof of model-quality non-regression.
