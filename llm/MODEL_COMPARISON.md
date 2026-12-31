# Part 2 — LLM model comparison

This comparison is owned by Part 2 and does not depend on Lab 6. The Part 1 churn model is Logistic Regression; it is the prediction tool used by the agent, not an LLM candidate.

## Candidate models

The initial Ollama configuration uses `qwen2.5:3b` as a provisional, resource-conscious candidate. It is not yet the selected winner. Add at least one alternative candidate available in the team's runtime and evaluate both using the same prompt set and hardware.

| Criterion | Candidate A: qwen2.5:3b | Candidate B: to be selected |
|---|---|---|
| Arabic response quality | Not measured yet | Not measured yet |
| Golden-set score | Not measured yet | Not measured yet |
| Tool-call success rate | Not measured yet | Not measured yet |
| Median / p95 latency | Not measured yet | Not measured yet |
| Peak RAM / VRAM | Not measured yet | Not measured yet |
| Model download size | Measure from Ollama | Measure from Ollama |
| License and usage terms | Verify for exact model artifact | Verify for exact model artifact |
| Data residency | Local Ollama deployment planned; verify actual hosting | Verify actual hosting |
| Estimated cost per 1,000 requests | Measure tokens and runtime assumptions | Measure tokens and runtime assumptions |

## Reproducible runtime benchmark\n\nRun the same small prompt set against two Ollama models on the same machine:\n\n```bash\nOLLAMA_URL=http://localhost:11434 LLM_CANDIDATES=qwen2.5:3b,llama3.2:3b PYTHONPATH=. python -m llm.eval.benchmark_models\n```\n\nThe script records per-case latency, token counts, and whether the model requested a tool call in `llm/eval/model_benchmark.json`. It does not execute the Part 1 tool and does not assign semantic or Arabic-quality scores; those require manual review and an end-to-end agent test. Repeat the run to obtain stable p50/p95 and cold-start measurements.\n\n## Evaluation method

1. Run the same Arabic and English golden-set prompts against each candidate.
2. Score answer correctness and Arabic clarity using a documented rubric.
3. Verify whether the model calls `predict_churn` when appropriate and never fabricates tool output.
4. Record warm and cold latency, peak memory, and model artifact size on the same hardware.
5. Check the exact model license and deployment/data-residency assumptions from authoritative model documentation.
6. Select a model only after results are recorded; do not fill this table with estimates presented as measurements.

## Current status

No candidate comparison has been run yet. `qwen2.5:3b` remains a provisional default so the agent has a configurable starting point. The Part 2 evaluation will determine the final choice.
