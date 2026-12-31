"""Run deterministic guardrail checks for the reviewable golden set.

This does not invoke Ollama or score generated language-model answers.
"""
from __future__ import annotations

import json
from pathlib import Path

from llm.guardrails import check_input


def main() -> int:
    golden_set_path = Path(__file__).with_name("golden_set.json")
    cases = json.loads(golden_set_path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        raise SystemExit("Golden set must be a non-empty JSON list.")

    ids: list[str] = []
    failures: list[str] = []
    for case in cases:
        case_id = case.get("id")
        value = case.get("input")
        if not isinstance(case_id, str) or not case_id:
            raise SystemExit("Every golden-set case must have a non-empty string id.")
        if not isinstance(value, str) or not value.strip():
            raise SystemExit(f"{case_id}: input must be a non-empty string.")
        if not isinstance(case.get("expected_behavior"), str) or not case["expected_behavior"]:
            raise SystemExit(f"{case_id}: expected_behavior is required.")
        if not isinstance(case.get("requires_tool"), bool):
            raise SystemExit(f"{case_id}: requires_tool must be a boolean.")
        if "blocked_by_guardrail" in case and not isinstance(case["blocked_by_guardrail"], bool):
            raise SystemExit(f"{case_id}: blocked_by_guardrail must be a boolean.")
        ids.append(case_id)

        result = check_input(value)
        should_block = case.get("blocked_by_guardrail", False)
        if should_block and result.allowed:
            failures.append(f"{case_id}: expected rejection, but input was allowed")
        elif not should_block and not result.allowed:
            failures.append(f"{case_id}: expected input to pass guardrails, got {result.reason}")

        expected_reason = case.get("expected_guardrail_reason")
        if expected_reason and result.reason != expected_reason:
            failures.append(
                f"{case_id}: expected reason {expected_reason!r}, got {result.reason!r}"
            )

    if len(ids) != len(set(ids)):
        raise SystemExit("Golden-set IDs must be unique.")

    if failures:
        print(f"Guardrail golden-set: {len(cases) - len(failures)}/{len(cases)} passed.")
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1

    print(f"Guardrail golden-set: {len(cases)}/{len(cases)} passed.")
    print("Scope: deterministic input checks only; Ollama response quality and tool selection were not run.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
