# Part 2 — Ollama and tool-calling agent

This folder adds an LLM agent without changing the Part 1 FastAPI churn service. The agent asks Ollama to call the existing Part 1 `/predict` endpoint; it does not duplicate the churn model.

## Configuration

- `OLLAMA_URL`: Ollama API base URL (default `http://ollama:11434`).
- `OLLAMA_MODEL`: model tag (default `qwen2.5:3b`). Before the demo, set this to the exact model selected by Lab 6 `choose_model.py`; the default is only a placeholder.
- `PART1_PREDICT_URL`: full Part 1 prediction URL (default `http://mlops-churn-api:8000/predict`).
- `AGENT_HTTP_TIMEOUT`: upstream timeout in seconds (default 90).

## Local run with Docker Compose

Start the Part 1 API first on port 8000. Then:

```bash
cd llm
docker compose up -d --build
docker compose exec ollama ollama pull qwen2.5:3b
```

If the Lab 6 selected model is different, set `OLLAMA_MODEL` before starting Compose and pull that exact tag. On Linux, change `PART1_PREDICT_URL` to a hostname/IP reachable from the agent container; `host.docker.internal` may need an explicit host-gateway mapping.

Check the agent:

```bash
curl http://localhost:8010/health
```

Ask a prediction (the request is passed to Ollama, which may call Part 1):

```bash
curl -X POST http://localhost:8010/agent/query \
  -H 'Content-Type: application/json' \
  -d '{"message":"Predict churn for a customer with tenure_months 5, monthly_charges 89.9, contract month-to-month, internet_service fiber, and support_calls 3."}'
```

Stop the services with `docker compose down`. Model data remains in the named volume.

## Guardrails

The first deterministic input layer rejects empty and oversized inputs, obvious email/phone/long numeric identifiers, and common prompt-injection phrases. These regex checks are not comprehensive PII detection or a complete prompt-injection defence. They should be expanded and tested against the course golden set before claiming production-grade protection.

## Tests

From the repository root:

```bash
pytest -q llm/tests
```

## Important validation boundary

The GitHub-hosted branch can be linted and unit-tested, but Ollama model download, actual tool-call behavior, and network access to the Part 1 API require a runtime environment. Do not report those as passed until exercised end-to-end.
