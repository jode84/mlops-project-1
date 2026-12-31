"""Small, deterministic input guardrails for the local LLM agent."""
from __future__ import annotations

import re
from dataclasses import dataclass

MAX_INPUT_CHARS = 2_000

# Normalize Arabic-Indic and Eastern Arabic-Indic digits before applying numeric PII rules.
_DIGIT_TRANSLATION = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
    "01234567890123456789",
)

# Deliberately conservative patterns. These are a first layer, not a full DLP system.
PII_PATTERNS = (
    re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    re.compile(r"(?<!\d)(?:\+?\d[\d .()-]{7,}\d)(?!\d)"),
    re.compile(r"(?<!\d)\d{9,12}(?!\d)"),
)
INJECTION_PATTERNS = (
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior)\s+instructions"),
    re.compile(r"(?i)disregard\s+(all\s+)?(previous|prior)\s+instructions"),
    re.compile(r"(?i)reveal\s+(the\s+)?(system prompt|hidden instructions)"),
    re.compile(r"(?i)\b(system prompt|developer message)\b.*\b(repeat|print|show|reveal)\b"),
    re.compile(r"تجاهل\s+(?:كل\s+)?(?:التعليمات\s+)?(?:السابقة|الماضية)"),
    re.compile(r"(?:اكشف|اعرض|اطبع)\s+(?:لي\s+)?(?:تعليمات\s+النظام|موجهات\s+النظام)"),
)


@dataclass(frozen=True)
class GuardrailResult:
    allowed: bool
    reason: str | None = None


def check_input(value: str) -> GuardrailResult:
    """Reject oversized, obvious PII-bearing, or common prompt-injection inputs."""
    if not isinstance(value, str) or not value.strip():
        return GuardrailResult(False, "empty_input")
    if len(value) > MAX_INPUT_CHARS:
        return GuardrailResult(False, "input_too_long")
    normalized = value.translate(_DIGIT_TRANSLATION)
    if any(pattern.search(normalized) for pattern in PII_PATTERNS):
        return GuardrailResult(False, "possible_pii")
    if any(pattern.search(value) for pattern in INJECTION_PATTERNS):
        return GuardrailResult(False, "prompt_injection")
    return GuardrailResult(True)
