# Part 2 observability and SLO

## Metrics exposed by the agent

The agent exposes Prometheus metrics at `GET /metrics`:

- `llm_agent_requests_total{outcome}`: completed, blocked, and failed request counts.
- `llm_agent_request_duration_seconds`: end-to-end request duration histogram.
- `llm_agent_tool_calls_total{tool,outcome}`: Part 1 tool-call outcomes.
- `llm_agent_tokens_total{kind}`: prompt and completion tokens reported by Ollama.
- `llm_agent_guardrail_blocks_total{reason}`: input requests rejected by guardrails.

Each accepted request response and upstream error includes a generated `trace_id`. Privacy-safe application log events include the same identifier at request start, Ollama response, Part 1 tool start/completion, and request completion/failure. Prompt text and customer field values are not logged. It is not distributed tracing and does not replace OpenTelemetry spans.

## Initial service objectives

| SLI | Initial objective | Alert |
|---|---:|---|
| Successful request ratio | >= 95% over a rolling 10-minute window | Error ratio > 5% for 10 minutes |
| p95 end-to-end latency | <= 10 seconds | p95 > 10 seconds for 10 minutes |
| Scrape availability | target up | target down for 3 minutes |

These are initial academic-demo thresholds, not validated production SLOs. Ollama model size, hardware, and request complexity materially affect latency. Recalibrate after collecting representative runtime measurements.

## Prometheus integration

The Kubernetes Service includes scrape annotations for Prometheus installations that honor pod/service annotations. `llm-agent-slo-rules.yaml` contains Prometheus Operator alert rules. The cluster must have Prometheus Operator CRDs installed and the rule selector must match `release: prometheus`; otherwise the rule resource will not be accepted or loaded.

## Dashboard panels

Build a Grafana dashboard using these PromQL queries:

```promql
sum(rate(llm_agent_requests_total[5m]))
```

```promql
sum(rate(llm_agent_requests_total{outcome="error"}[5m]))
/
clamp_min(sum(rate(llm_agent_requests_total[5m])), 0.001)
```

```promql
histogram_quantile(0.95, sum by (le) (rate(llm_agent_request_duration_seconds_bucket[5m])))
```

```promql
sum by (kind) (rate(llm_agent_tokens_total[5m]))
```

```promql
sum by (tool, outcome) (rate(llm_agent_tool_calls_total[5m]))
```

## Validation boundary

Metrics and alert manifests are committed configuration. They are not evidence that Prometheus scraped the service, Grafana imported a dashboard, or alerts fired. Verify those steps in the target Minikube environment before reporting runtime observability as complete.
