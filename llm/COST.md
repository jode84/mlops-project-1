
# Part 2 LLM Cost and Optimization Report

## 1. Deployment Assumptions

The current design uses Ollama locally with a persistent model volume and one LLM agent service.

No paid inference API is configured. This avoids external per-token provider charges but does not make inference free. Local inference still consumes:

- CPU/GPU compute resources.
- RAM and potentially VRAM.
- Electricity.
- Model storage.
- CI and container registry resources when used.

The Ollama Kubernetes manifest currently requests 0.5 CPU and 2 GiB RAM and limits the container to 2 CPU and 6 GiB RAM.

These values are configured resource bounds, not measured resource consumption.

The configured model is `qwen2.5:3b`.

## 2. Cost Model

Estimated local cost per 1,000 requests:

Cost = average power (kW) × runtime hours × electricity rate, plus allocated compute, storage, and CI costs.

For a hosted token-priced model, if used in a future comparison:

Cost per 1,000 requests =
1,000 × (average input tokens × input price + average output tokens × output price) / 1,000,000.

Use the provider's current price sheet and actual token counts. Do not insert assumed prices as measured project cost.

## 3. Optimization Baseline and Evidence

| Optimization | Before | After | Evidence / Status |
|---|---|---|---|
| Local Ollama instead of paid hosted inference | External provider pricing would apply if a hosted API were used | Local inference without external per-token billing | Architecture choice; no measured bill comparison |
| Small model candidate | No completed comparative benchmark | qwen2.5:3b configured provisionally | Runtime comparison not yet completed |
| Persistent model volume | Repeated model download possible | Model files retained in persistent volume | Kubernetes configuration verified |
| Token accounting | Token usage was not exposed as Prometheus metrics | Prompt and completion token counters exposed | Metrics endpoint and Grafana dashboard verified |
| Request latency monitoring | No end-to-end latency dashboard | Request duration histogram and p95 query available | Prometheus metrics and Grafana dashboard verified |
| Distributed tracing | No complete agent/tool trace visibility | OpenTelemetry traces exported to Jaeger | Agent and predict_churn tool spans verified |
| Input data drift monitoring | No production-input drift metric | PSI calculated for five input features | 100 successful prediction requests collected and one drift check completed |
| Alerting | No operational drift alert verification | Prometheus alert rules configured and tested | ChurnDataDriftDetected reached FIRING |

No numeric before/after financial savings are claimed because the same workload has not yet been benchmarked under controlled before-and-after conditions.

## 4. Monitoring Implementation and Results

### 4.1 LLM Agent Metrics

The LLM Agent exposes Prometheus metrics including:

- `llm_agent_requests_total`
- `llm_agent_request_duration_seconds`
- `llm_agent_tool_calls_total`
- `llm_agent_tokens_total`
- `llm_agent_guardrail_blocks_total`

The Grafana dashboard includes:

1. Request rate.
2. Error ratio.
3. P95 request latency.
4. Token throughput.
5. Tool calls.
6. CPU usage.
7. Memory usage.
8. Guardrail blocks.

### 4.2 Distributed Tracing

OpenTelemetry instrumentation was added to the agent.

Jaeger was used to inspect traces and verify the agent request and child operations, including:

- `agent.request`
- `ollama.chat.initial`
- `part1.predict_churn`
- `ollama.chat.final`

The `part1.predict_churn` tool span was successfully observed in Jaeger.

### 4.3 Input Data Drift Monitoring

A PSI-based drift monitor was added to the churn prediction API.

The monitor compares recent prediction inputs against the reference dataset:

`data/churn_v1.csv`

Configuration:

- Drift window size: 100 requests.
- PSI threshold: 0.2.
- Drift features: tenure_months, monthly_charges, support_calls, contract, internet_service.

A test workload of 100 successful prediction requests was submitted using deliberately shifted input values.

The completed drift check reported:

| Feature | PSI |
|---|---:|
| tenure_months | 16.7994 |
| monthly_charges | 15.1421 |
| support_calls | 14.7452 |
| contract | 7.8728 |
| internet_service | 9.8533 |

All five features exceeded the configured PSI threshold of 0.2.

These results demonstrate that the drift monitor detects a deliberately shifted test workload. They do not establish that real production traffic is currently drifting.

### 4.4 Prometheus and Grafana Verification

Prometheus successfully scraped both targets:

- `llm-agent:8010`
- `host.docker.internal:8002`

Both targets reported an UP status.

The drift metrics were successfully exposed and collected, including:

- `churn_data_drift_psi`
- `churn_data_drift_detected`
- `churn_data_drift_checks_total`
- `churn_data_drift_window_size`
- `churn_data_drift_available`

The Grafana dashboard was extended with drift panels showing PSI values, detection status, collected requests, completed checks, and reference dataset availability.

### 4.5 SLO and Alert Verification

The project uses the following initial availability objective:

- Availability SLO: 99%.
- Error budget: 1%.
- High error-rate alert: error ratio above 1% for 5 minutes.

Three Prometheus alert rules were configured:

| Alert | Condition | Verification |
|---|---|---|
| HighErrorRate | Error ratio exceeds 1% for 5 minutes | Rule loaded; currently inactive |
| LLMAgentDown | LLM Agent target is down | Rule loaded; currently inactive |
| ChurnDataDriftDetected | A feature has PSI drift detected | Successfully reached FIRING |

The drift alert was tested using the shifted workload. It transitioned from PENDING to FIRING after its configured 60-second duration.

This confirms that Prometheus successfully evaluates the drift condition and activates the corresponding alert.

The HighErrorRate and LLMAgentDown rules were also verified as loaded and healthy.

## 5. Measurements Still Required for Financial Comparison

The following measurements are still needed before claiming numeric optimization savings:

1. Run the model benchmark script for each candidate on the same hardware.
2. Record model download size, peak RAM/VRAM, CPU/GPU utilization, prompt and completion tokens, median latency, and p95 latency.
3. Send a fixed workload with identical prompts and request counts before and after each optimization.
4. Measure host power draw or use a documented power estimate and local electricity tariff.
5. Record GitHub Actions minutes and GHCR storage if these are material to deployment.
6. Calculate cost per 1,000 requests using the formulas in Section 2.
7. Preserve raw benchmark JSON for reproducibility.

## 6. Current Conclusion

The local Ollama architecture removes an external per-token inference dependency from the current demonstration, although local hardware and operational costs remain.

The project now includes working instrumentation for token usage, request latency, tool calls, distributed tracing, CPU and memory monitoring, input data drift detection, and Prometheus alerting.

The PSI drift test successfully detected significant shifts across all five monitored input features, and the corresponding Prometheus alert reached FIRING.

These results demonstrate that the monitoring and alerting components are operational.

However, actual financial savings and percentage performance improvements remain unmeasured. A controlled before-and-after benchmark is still required before reporting numeric cost reductions.
