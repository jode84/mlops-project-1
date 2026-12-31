# Part 2 — LLM model comparison

## Scope and decision status

The Part 1 churn model is Logistic Regression. It is the prediction tool used by the agent, not an LLM candidate.

This memo compares two same-size Ollama candidates:

- Candidate A: `qwen2.5:3b`
- Candidate B: `llama3.2:3b`

**A GitHub Actions runtime benchmark has completed** for both candidates on the same hosted runner (12 prompt executions per model). Measured latency and token counts are recorded below. Arabic/semantic answer quality, peak memory, model disk size, and monetary cost remain *pending separate measurement*. Do not describe either candidate as the quality winner.

## Evidence-based comparison

| Criterion | Qwen2.5 3B | Llama 3.2 3B |
|---|---|---|
| Model size | 3.09B parameters | 3.21B parameters |
| Arabic language support | Qwen's model card explicitly lists Arabic among supported languages. | Arabic is not among Meta's eight officially supported languages. It may produce Arabic, but quality and safety need direct testing. |
| Context window | 32K tokens for Qwen2.5 3B | 128K for the standard model card; quantized variants may have a shorter context limit. Confirm the Ollama tag's actual configuration. |
| License | Qwen Research License for the 3B variant; **not Apache 2.0**. Review the exact license before redistribution or commercial use. | Llama 3.2 Community License, a custom license with additional terms and an acceptable-use policy; not an OSI-style permissive license. |
| Tool-call request rate on prediction prompts | 6/6 (100%) | 6/6 (100%) |
| Unexpected tool requests on explanation prompts | 0/6 | 6/6 |
| Overall tool-selection accuracy across 12 prompts | 12/12 (100%) | 6/12 (50%) |
| Arabic quality / correctness | Pending manual scoring on the same Arabic cases. | Pending manual scoring on the same Arabic cases. |
| Median latency (same CI runner) | 2,491.55 ms | 2,564.03 ms |
| P95 latency (same CI runner) | 3,331.63 ms | 3,410.68 ms |
| Prompt / completion tokens (12 cases) | 3,336 / 533 | 3,543 / 558 |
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

## Recorded CI benchmark result

- Workflow run: [53021125448](https://github.com/jode84/mlops-project-1/actions/runs/53021125448)
- Benchmark commit: `faef96609457a984153d6955ad75eeb9485b9137`
- Runner: same GitHub-hosted runner for both models; this is not the eventual deployment hardware.
- Workload: 12 executions per model (four identical English/Arabic prompts repeated three times), plus one warm-up per model.
- Qwen2.5 3B: median 2,491.55 ms; p95 3,331.63 ms; 3,336 prompt tokens; 533 completion tokens.
- Llama 3.2 3B: median 2,564.03 ms; p95 3,410.68 ms; 3,543 prompt tokens; 558 completion tokens.
- Both models requested tool calls in all six prediction cases. In addition, the raw observations show Qwen made no tool requests on the six explanation prompts, while Llama made unexpected tool requests on all six explanation prompts. This gives first-run tool-selection accuracy of 12/12 (100%) for Qwen and 6/12 (50%) for Llama. This is a small prompt-set observation, not a general model-quality score. A tool request is **not proof** that the Part 1 API executed or returned successfully.
- The raw JSON is uploaded as the `llm-model-benchmark` artifact (30-day retention).

In this single CI run, Qwen's median latency was about 2.8% lower and p95 about 2.3% lower than Llama's. This small runtime difference is not a statistically robust or universal speed claim; it applies only to this run, runner, model tags, and prompt set. It does not establish better answer quality.

## Latest repeated benchmark run

- Workflow run: [53022173638](https://github.com/jode84/mlops-project-1/actions/runs/53022173638) — completed successfully; raw JSON artifact uploaded.
- Workload: 12 timed executions per model (four English/Arabic prompts repeated three times), plus one warm-up per model, on the same GitHub-hosted runner.
- Qwen2.5 3B: median 3,391.72 ms; p95 4,596.72 ms; 3,336 prompt tokens; 506 completion tokens. Tool-selection accuracy 12/12 (100%); precision 100%; recall 100%; zero unexpected tool requests and zero missed requests.
- Llama 3.2 3B: median 3,351.48 ms; p95 4,378.30 ms; 3,543 prompt tokens; 571 completion tokens. Tool-selection accuracy 6/12 (50%); precision 50%; recall 100%; six unexpected tool requests and zero missed requests.
- Llama was about 1.2% faster by median and 4.8% faster by p95 in this run, while Qwen selected tools more appropriately on this small prompt set. These results are runner- and prompt-set-specific and do not establish overall model quality.
- The new run differs from the earlier run, so do not combine their latency samples into one average. The latest run's raw output is in the `llm-model-benchmark` artifact attached to the workflow run.

## Manual quality rubric

Score each generated answer from 1 (poor) to 5 (excellent), using the same prompts and a reviewer who can assess Arabic:

| Dimension | What to check |
|---|---|
| Correctness | Does the answer stay faithful to the prompt and avoid invented facts? |
| Arabic clarity | Is the Arabic understandable, grammatically reasonable, and natural for the intended audience? |
| Instruction following | Does it follow the requested language and answer format? |
| Tool selection | Does it request `predict_churn` for a complete prediction request and avoid requesting it for general explanations? |
| Tool-grounded answer | After the real Part 1 call, does it report the returned result without changing or inventing the probability? |

For each model, record the score per prompt and calculate the average. Keep the raw outputs with the benchmark report so the scores can be reviewed. The CSV at `llm/eval/quality_scorecard_template.csv` now contains an **assistant-assisted preliminary review** of the outputs actually returned in the latest artifact. It scores only observable explanation quality and tool selection; correctness/clarity/grounding cells remain blank where the benchmark produced tool-call requests but no final answer, and tool grounding is not measured because the Part 1 API is not executed. These preliminary ratings are not independent human scores; an Arabic-speaking reviewer should confirm the Arabic assessment before presenting it as human evaluation.

## Data residency and processing boundary

The benchmark workflow runs Ollama locally on a temporary GitHub-hosted Actions runner; prompts are sent to that runner's local Ollama endpoint, not to a hosted inference API. The workflow then uploads the raw benchmark JSON as a GitHub Actions artifact (30-day retention). Consequently, the benchmark prompts and generated outputs are processed on GitHub-hosted infrastructure and the benchmark artifact is stored by GitHub. This repository/workflow does **not** establish a production data-residency region, nor does it prove where a future application deployment will process or persist customer data.

For production, record the actual serving host/region, model endpoint, application logs/traces, backups, artifact/object storage region, and any third-party processors. Until that deployment is identified and checked, production data residency is **unverified / not applicable to this CI-only benchmark**. Do not claim production data remains in Jordan or any other specific country based on this workflow.

## Cost estimate and limits

### Measured CI benchmark cost

- The repository is public and the benchmark workflow uses the standard `ubuntu-latest` GitHub-hosted runner.
- GitHub states that standard GitHub-hosted runner usage is free for public repositories. Therefore, the **GitHub Actions compute charge for this benchmark run is USD $0.00**. This is a CI benchmark cost, not the cost of operating a production inference service.
- The benchmark calls Ollama locally on that runner; it does not call a paid hosted inference API. Therefore, **hosted-model API charges for these benchmark prompts are USD $0.00**.
- The uploaded raw benchmark artifact was 1,635 bytes. Artifact storage is separate from runner compute and may be subject to the account's shared storage allowance.
- GitHub's billing documentation: https://docs.github.com/en/billing/concepts/product-billing/github-actions

### Production cost: not yet measurable from this CI run

The CI runner is temporary benchmark infrastructure, not the target deployment host. The benchmark did not measure electricity, cloud VM charges for a serving host, peak memory, storage allocated to persistent model files, or operational overhead. Therefore, a defensible production cost per 1,000 requests **cannot yet be calculated** for either model. Do not report $0 per 1,000 production requests.

For a local Ollama deployment, calculate:

`cost per 1,000 requests = (electricity + allocated compute/depreciation + storage + operations) / completed requests × 1,000`

For a cloud deployment, replace/add the actual VM/GPU and storage charges. Record the measurement period, exact hardware/instance type, electricity tariff or cloud invoice, completed request count, and total prompt/completion tokens. Run both models on the same target hardware before comparing production cost.

## Provisional recommendation

Qwen2.5 3B is the more defensible first candidate for an Arabic-focused assignment because its model card explicitly lists Arabic, while Arabic is not in Meta's official supported-language list for Llama 3.2. This is a **documentation-based reason to test Qwen first, not a measured quality result or final selection**. The final choice must still consider the exact Qwen Research License terms and the measured results from the shared benchmark.


## Run the benchmark in GitHub Actions

A manual workflow is available at `.github/workflows/llm-model-benchmark.yml`. From the repository's **Actions** tab, select **llm-model-benchmark**, choose **Run workflow**, keep the default of three repetitions (or enter a value of at least two), and start the run. The workflow installs Ollama on one GitHub-hosted runner, downloads both candidate models, runs the same English and Arabic prompts, and uploads `llm-model-benchmark` containing the raw `model_benchmark.json` report. Use the workflow summary for median/p95 latency, token counts, and tool-call request rate.

This hosted-runner measurement is a reproducible CI-hardware comparison, not a measurement of the eventual Kubernetes cluster or a monetary electricity bill. The script's tool-call rate measures model requests only; it does not execute the Part 1 API. Arabic and semantic quality still require human scoring with the rubric above. Do not fill those scores or a cost-per-1,000-requests figure without the corresponding evidence.
