# Part 2 LLM cost and optimization report

## Deployment assumptions

The current design uses Ollama locally with a persistent model volume and one LLM agent pod. No paid inference API is configured. This avoids per-token provider charges but does not make inference free: CPU/GPU time, RAM, electricity, storage, and CI usage are consumed.

The Ollama Kubernetes manifest currently requests 0.5 CPU and 2 GiB RAM and limits the container to 2 CPU and 6 GiB RAM. These are configured resource bounds, not measured consumption.

## Cost model

Estimated cost per 1,000 requests = average power (kW) × runtime hours × electricity rate, plus allocated compute, storage, and CI costs.

For a hosted token-priced model, if used in a future comparison:

Cost per 1,000 requests = 1,000 × (average input tokens × input price + average output tokens × output price) / 1,000,000.

Use the provider's current price sheet and actual token counts; do not insert assumed prices as measured project cost.

## Optimization baseline and evidence

| Optimization | Before | After | Evidence/status |
|---|---|---|---|
| Local Ollama instead of paid hosted inference | Provider price depends on vendor and token volume | No provider token bill in local mode; electricity and hardware remain | Architecture choice; no measured bill comparison |
| Small model candidate | Not benchmarked | qwen2.5:3b is configured provisionally | Runtime comparison not yet executed |
| Persistent model volume | Repeated model download possible | Model retained in PVC | Kubernetes configuration only |
| Token accounting | Not exposed | Prompt and completion token counters from Ollama | Metrics implemented; runtime values pending |
| Request latency tracking | Not exposed | End-to-end histogram and p95 dashboard query | Metrics implemented; runtime values pending |

No numeric before/after savings are claimed because the cluster has not yet been run under a measured workload. Fill this report after collecting the same workload before and after each optimization.

## Measurements to collect

1. Run the model benchmark script for each candidate on the same hardware.
2. Record model download size, peak RAM/VRAM, CPU/GPU utilization, prompt and completion tokens, median and p95 latency.
3. Send a fixed workload (same prompts, same request count) before and after an optimization.
4. Measure host power draw or use a documented power estimate and local electricity tariff.
5. Record GitHub Actions minutes and GHCR storage if these are material to the team's deployment.
6. Calculate cost per 1,000 requests using the formulas above and preserve raw benchmark JSON.

## Current conclusion

The local Ollama architecture removes an external per-token inference dependency from the demo, but actual cost and savings remain unmeasured. The model benchmark and Prometheus token/latency metrics provide the instrumentation needed for a defensible comparison. Do not report a percentage saving until measurements exist.
