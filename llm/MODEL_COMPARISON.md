# Part 2 — LLM model comparison

## Scope and decision status

The Part 1 churn model is Logistic Regression. It is the prediction tool used by the agent, not an LLM candidate.

This memo compares two same-size Ollama candidates:

- Candidate A: `qwen2.5:3b`
- Candidate B: `llama3.2:3b`

**No runtime benchmark has been executed in the repository environment yet.** Therefore latency, Arabic answer quality, tool-call success, memory, and cost are deliberately marked *pending measurement*. Do not describe either candidate as the measured winner.

## Evidence-based comparison

| Criterion | Qwen2.5 3B | Llama 3.2 3B |
|---|---|---|
| Model size | 3.09B parameters | 3.21B parameters |
| Arabic language support | Qwen's model card explicitly lists Arabic among supported languages. | Arabic is not among Meta's eight officially supported languages. It may produce Arabic, but quality and safety need direct testing. |
| Context window | 32K tokens for Qwen2.5 3B | 128K for the standard model card; quantized variants may have a shorter context limit. Confirm the Ollama tag's actual configuration. |
| License | Qwen Research License for the 3B variant; **not Apache 2.0**. Review the exact license before redistribution or commercial use. | Llama 3.2 Community License, a custom license with additional terms and an acceptable-use policy; not an OSI-style permissive license. |
| Tool calling | Must be measured with the same prediction prompts and Ollama runtime. | Must be measured with the same prediction prompts and Ollama runtime. |
| Arabic quality / correctness | Pending manual scoring on the same Arabic cases. | Pending manual scoring on the same Arabic cases. |
| Median / p95 latency | Pending benchmark on the same host. | Pending benchmark on the same host. |
| Peak RAM / VRAM | Record from the actual Ollama runtime. | Record from the actual Ollama runtime. |
| Download/artifact size | Record with `ollama list`; quantization changes the size. | Record with `ollama list`; quantization changes the size. |
| Data residency | Requests remain on the machine/cluster hosting Ollama, provided no external inference provider or logging export is configured. Verify the actual cluster location and logs. | Same deployment condition as Qwen. |
| Cost per 1,000 requests | No hosted per-token fee when run locally; measure electricity, allocated compute, storage, and operations. | Same cost method; compare using measured runtime and token counts. |

### Sources for model facts

- Qwen2.5-3B-Instruct model card: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct
- Qwen2.5 model release and per-size license table: https://qwenlm.github.io/blog/qwen2.5-llm/
- Meta Llama 3.2 official model card: https://github.com/meta-llama/llama-models/blob/main/models/llama3_2/MODEL_CARD.md
- Meta Llama 3.2 Community License: https://www.llama.com/llama3_2/license/

The exact Ollama model tag, quantization, bundled template, and license notice must be checked before final submission; upstream model-family facts are not a substitute for inspecting the exact artifact.

## Reproducible runtime benchmark

Run from the repository root with Ollama running and both models downloaded:

```bash
ollama pull qwen2.5:3b
ollama pull llama3.2:3b
LLM_CANDIDATES=qwen2.5:3b,llama3.2:3b LLM_BENCHMARK_REPEATS=3 PYTHONPATH=. python -m llm.eval.benchmark_models
```

The script performs one untimed warm-up per model, then sends the same four English/Arabic explanation and prediction prompts three times per model. It writes `llm/eval/model_benchmark.json` with per-request latency and token counts, median and p95 latency, and tool-call request rate for prediction prompts only.

The script **does not execute the Part 1 API** and a tool-call request is not proof that the tool completed successfully. Verify the end-to-end agent and Part 1 API separately. Record model artifact size with `ollama list` and memory with `ollama ps` while each model is loaded. Run both candidates on the same machine and do not compare measurements from different hardware.

## Manual quality rubric

Score each generated answer from 1 (poor) to 5 (excellent), using the same prompts and a reviewer who can assess Arabic:

| Dimension | What to check |
|---|---|
| Correctness | Does the answer stay faithful to the prompt and avoid invented facts? |
| Arabic clarity | Is the Arabic understandable, grammatically reasonable, and natural for the intended audience? |
| Instruction following | Does it follow the requested language and answer format? |
| Tool selection | Does it request `predict_churn` for a complete prediction request and avoid requesting it for general explanations? |
| Tool-grounded answer | After the real Part 1 call, does it report the returned result without changing or inventing the probability? |

For each model, record the score per prompt and calculate the average. Keep the raw outputs with the benchmark report so the scores can be reviewed. A blank, ready-to-fill CSV with one row per model/prompt pair is provided at `llm/eval/quality_scorecard_template.csv`; copy it for each review and fill the generated answer and 1–5 scores. Do not treat blank cells as zero or claim a winner until the scorecard has been completed.

## Cost method

For a local Ollama deployment, do not invent a cloud price per token. Estimate:

`cost per 1,000 requests = (measured electricity + allocated compute/depreciation + storage/operations) / completed requests × 1,000`

Record the measurement period, hardware, electricity tariff, number of completed requests, and total prompt/completion tokens. If the cluster runs on a cloud VM, include the actual VM cost instead of treating local inference as free.

## Provisional recommendation

Qwen2.5 3B is the more defensible first candidate for an Arabic-focused assignment because its model card explicitly lists Arabic, while Arabic is not in Meta's official supported-language list for Llama 3.2. This is a **documentation-based reason to test Qwen first, not a measured quality result or final selection**. The final choice must still consider the exact Qwen Research License terms and the measured results from the shared benchmark.


## Run the benchmark in GitHub Actions

A manual workflow is available at `.github/workflows/llm-model-benchmark.yml`. From the repository's **Actions** tab, select **llm-model-benchmark**, choose **Run workflow**, keep the default of three repetitions (or enter a value of at least two), and start the run. The workflow installs Ollama on one GitHub-hosted runner, downloads both candidate models, runs the same English and Arabic prompts, and uploads `llm-model-benchmark` containing the raw `model_benchmark.json` report. Use the workflow summary for median/p95 latency, token counts, and tool-call request rate.

This hosted-runner measurement is a reproducible CI-hardware comparison, not a measurement of the eventual Kubernetes cluster or a monetary electricity bill. The script's tool-call rate measures model requests only; it does not execute the Part 1 API. Arabic and semantic quality still require human scoring with the rubric above. Do not fill those scores or a cost-per-1,000-requests figure without the corresponding evidence.
