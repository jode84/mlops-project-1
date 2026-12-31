"""Collect repeatable Ollama latency/token/tool-call observations for two models."""
from __future__ import annotations

import json
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from llm.agent import TOOLS

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")
CANDIDATES = [
    item.strip()
    for item in os.getenv(
        "LLM_CANDIDATES", "qwen2.5:3b,llama3.2:3b"
    ).split(",")
    if item.strip()
]
REPEATS = int(os.getenv("LLM_BENCHMARK_REPEATS", "3"))
PROMPTS = [
    ("english_explain", "Explain customer churn in one short sentence."),
    ("arabic_explain", "اشرح معنى تسرب العملاء بجملة عربية قصيرة وواضحة."),
    (
        "english_tool",
        "Predict churn for a customer with tenure_months 5, monthly_charges 89.9, "
        "contract month-to-month, internet_service fiber, and support_calls 3.",
    ),
    (
        "arabic_tool",
        "استخدم أداة التنبؤ: مدة الاشتراك 5 أشهر، الرسوم الشهرية 89.9، "
        "العقد شهري، الإنترنت ألياف، وعدد اتصالات الدعم 3.",
    ),
]


def post(payload: dict) -> dict:
    request = Request(
        f"{OLLAMA_URL}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))
    if not isinstance(result, dict):
        raise RuntimeError("Ollama returned a non-object JSON response.")
    return result


def percentile(values: list[float], percentile_value: int) -> float:
    """Nearest-rank percentile; avoids interpolation on small sample sets."""
    ordered = sorted(values)
    rank = max(1, (percentile_value * len(ordered) + 99) // 100)
    return round(ordered[rank - 1], 2)


def request_model(model: str, prompt: str) -> tuple[dict, float]:
    started = time.perf_counter()
    result = post(
        {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Answer clearly. Use predict_churn for a churn "
                        "prediction when all fields are supplied."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "tools": TOOLS,
            "stream": False,
        }
    )
    return result, round((time.perf_counter() - started) * 1000, 2)


def tool_metrics(samples: list[dict]) -> dict:
    """Compare observed tool requests with whether each prompt requires a tool."""
    true_positives = sum(
        row["expected_tool"] and row["tool_call_requested"] for row in samples
    )
    false_positives = sum(
        not row["expected_tool"] and row["tool_call_requested"] for row in samples
    )
    false_negatives = sum(
        row["expected_tool"] and not row["tool_call_requested"] for row in samples
    )
    true_negatives = sum(
        not row["expected_tool"] and not row["tool_call_requested"] for row in samples
    )
    total = len(samples)
    return {
        "tool_selection_accuracy": round((true_positives + true_negatives) / total, 3)
        if total else 0.0,
        "tool_call_precision": round(true_positives / (true_positives + false_positives), 3)
        if true_positives + false_positives else 0.0,
        "tool_call_recall": round(true_positives / (true_positives + false_negatives), 3)
        if true_positives + false_negatives else 0.0,
        "correct_tool_requests": true_positives,
        "unexpected_tool_requests": false_positives,
        "missed_tool_requests": false_negatives,
        "correct_no_tool_decisions": true_negatives,
    }


def main() -> int:
    if len(CANDIDATES) < 2 or len(set(CANDIDATES)) != len(CANDIDATES):
        raise SystemExit("Set at least two distinct model tags in LLM_CANDIDATES.")
    if REPEATS < 2:
        raise SystemExit("LLM_BENCHMARK_REPEATS must be at least 2.")

    rows = []
    warmups = {}
    for model in CANDIDATES:
        # Load each model before timed samples; warm-up is reported separately.
        warmup_result, warmup_ms = request_model(model, PROMPTS[0][1])
        warmups[model] = {
            "latency_ms": warmup_ms,
            "prompt_tokens": warmup_result.get("prompt_eval_count"),
            "completion_tokens": warmup_result.get("eval_count"),
        }
        for case_id, prompt in PROMPTS:
            for repeat in range(1, REPEATS + 1):
                result, latency_ms = request_model(model, prompt)
                message = result.get("message", {})
                rows.append(
                    {
                        "model": model,
                        "case_id": case_id,
                        "repeat": repeat,
                        "latency_ms": latency_ms,
                        "prompt_tokens": result.get("prompt_eval_count"),
                        "completion_tokens": result.get("eval_count"),
                        "expected_tool": case_id.endswith("_tool"),
                        "tool_call_requested": bool(message.get("tool_calls")),
                        "tool_names": [
                            item.get("function", {}).get("name")
                            for item in message.get("tool_calls", [])
                            if isinstance(item, dict)
                        ],
                        "answer": message.get("content", ""),
                    }
                )

    summary = {}
    for model in CANDIDATES:
        samples = [row for row in rows if row["model"] == model]
        latencies = [row["latency_ms"] for row in samples]
        tool_samples = [row for row in samples if row["case_id"].endswith("_tool")]
        summary[model] = {
            "cases": len(samples),
            "warmup_latency_ms": warmups[model]["latency_ms"],
            "median_latency_ms": round(statistics.median(latencies), 2),
            "p95_latency_ms": percentile(latencies, 95),
            "tool_call_requests": sum(row["tool_call_requested"] for row in tool_samples),
            "tool_call_cases": len(tool_samples),
            "tool_call_rate": round(
                sum(row["tool_call_requested"] for row in tool_samples) / len(tool_samples), 3
            ),
            **tool_metrics(samples),
            "prompt_tokens": sum(row["prompt_tokens"] or 0 for row in samples),
            "completion_tokens": sum(row["completion_tokens"] or 0 for row in samples),
            "semantic_quality": "manual review required",
            "arabic_quality": "manual review required",
            "peak_memory": "record separately from the runtime (for example, ollama ps)",
            "artifact_size": "record separately from ollama list",
        }

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ollama_url": OLLAMA_URL,
        "repeats_per_prompt": REPEATS,
        "method": (
            "One untimed model warm-up followed by repeated identical prompts. "
            "Run both models on the same host and hardware. Tool-selection metrics "
            "compare tool requests with expected behavior for both positive and "
            "negative prompts. A request does not prove the Part 1 endpoint was executed."
        ),
        "summary": summary,
        "observations": rows,
    }
    output = Path(
        os.getenv("LLM_BENCHMARK_OUTPUT", "llm/eval/model_benchmark.json")
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Saved observations to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
