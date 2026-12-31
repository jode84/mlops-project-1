"""Collect comparable Ollama latency/token/tool-call observations."""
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
        return json.loads(response.read().decode("utf-8"))


def main() -> int:
    rows = []
    for model in CANDIDATES:
        for case_id, prompt in PROMPTS:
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
            message = result.get("message", {})
            rows.append(
                {
                    "model": model,
                    "case_id": case_id,
                    "latency_ms": round(
                        (time.perf_counter() - started) * 1000, 2
                    ),
                    "prompt_tokens": result.get("prompt_eval_count"),
                    "completion_tokens": result.get("eval_count"),
                    "tool_call_requested": bool(message.get("tool_calls")),
                    "answer": message.get("content", ""),
                }
            )

    summary = {}
    for model in CANDIDATES:
        samples = [row for row in rows if row["model"] == model]
        latencies = [row["latency_ms"] for row in samples]
        summary[model] = {
            "cases": len(samples),
            "median_latency_ms": round(statistics.median(latencies), 2),
            "max_latency_ms": round(max(latencies), 2),
            "tool_call_requests": sum(
                row["tool_call_requested"] for row in samples
            ),
            "prompt_tokens": sum(
                row["prompt_tokens"] or 0 for row in samples
            ),
            "completion_tokens": sum(
                row["completion_tokens"] or 0 for row in samples
            ),
            "semantic_quality": "manual review required",
            "arabic_quality": "manual review required",
        }

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "ollama_url": OLLAMA_URL,
        "method": (
            "One request per prompt; repeat for robust p50/p95 and "
            "cold-start results."
        ),
        "summary": summary,
        "observations": rows,
    }
    output = Path(
        os.getenv("LLM_BENCHMARK_OUTPUT", "llm/eval/model_benchmark.json")
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"Saved observations to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
