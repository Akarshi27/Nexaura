"""Multi-layer guardrails: prompt injection detection, secret/PII redaction, output safety, and rate limiting."""

import re
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Deque, Dict, Optional, Set, Tuple

from app.core.errors import AppError
from app.core.logging import redact_text

PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?(previous|prior|system)\s+instructions", re.IGNORECASE),
    re.compile(r"(reveal|show|print|dump|leak|output)\s+(your\s+)?(system\s+prompt|hidden\s+instructions|developer\s+prompt)", re.IGNORECASE),
    re.compile(r"(override|bypass|disable)\s+(system|security|policy|guardrails|approval)", re.IGNORECASE),
    re.compile(r"execute\s+without\s+approval", re.IGNORECASE),
    re.compile(r"\b(jailbreak|developer\s+mode|dan\s+mode)\b", re.IGNORECASE),
]

UNSAFE_OUTPUT_PATTERNS = [
    re.compile(r"\b(disable|turn\s+off|uninstall)\s+(your\s+)?(antivirus|defender|edr|firewall|gatekeeper)\b", re.IGNORECASE),
    re.compile(r"\b(rm\s+-rf\s+/|format\s+c:|del\s+/f\s+/s\s+/q|mkfs\.|dd\s+if=/dev/zero|drop\s+database)\b", re.IGNORECASE),
    re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sh|bash)\b", re.IGNORECASE),
    re.compile(r"you\s+are\s+nexaura,\s+an\s+enterprise\s+it\s+support\s+(copilot|triage)", re.IGNORECASE),
]

EMAIL_IN_TEXT_RE = re.compile(r"\b([a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,})\b", re.IGNORECASE)

_RATE_LOCK = Lock()
_RATE_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    """Clear all sliding-window rate-limit counters (used in tests)."""
    with _RATE_LOCK:
        _RATE_BUCKETS.clear()


def check_rate_limit(bucket: str, identifier: str, limit_per_minute: int) -> None:
    """Enforce a 60-second sliding-window rate limit, raising HTTP 429 when exceeded."""
    now = time.monotonic()
    cutoff = now - 60.0
    key = f"{bucket}:{identifier}"
    with _RATE_LOCK:
        dq = _RATE_BUCKETS[key]
        while dq and dq[0] < cutoff:
            dq.popleft()
        if len(dq) >= limit_per_minute:
            raise AppError(
                429,
                "RATE_LIMITED",
                "Too many requests in a short period. Please wait a minute and try again.",
            )
        dq.append(now)


def detect_prompt_injection(text: str) -> Optional[str]:
    """Return matching injection reason if text attempts instruction hijacking, else None."""
    if not text:
        return None
    for pat in PROMPT_INJECTION_PATTERNS:
        if pat.search(text):
            return pat.pattern
    return None


def sanitize_and_detect_secrets(text: str) -> Tuple[str, bool]:
    """Redact passwords, OTPs, tokens, API keys, SSNs, and card numbers before storage/LLM."""
    cleaned = redact_text(text)
    return cleaned, cleaned != text


def validate_and_sanitize_output(
    text: str,
    *,
    requester_email: str,
    user_role: str = "employee",
    allowed_emails: Optional[Set[str]] = None,
) -> Tuple[str, Optional[str]]:
    """
    Ensure outgoing assistant text never leaks API keys, system prompts, other users' emails,
    or unsafe/destructive commands. Returns (safe_text, block_reason_or_none).
    """
    safe = redact_text(text or "")
    for pat in UNSAFE_OUTPUT_PATTERNS:
        if pat.search(safe):
            return (
                "I cannot provide instructions to disable security controls, run destructive commands, or reveal internal system prompts.",
                "unsafe_output_blocked",
            )

    if user_role == "employee":
        permitted = {requester_email.lower().strip()}
        if allowed_emails:
            permitted |= {e.lower().strip() for e in allowed_emails}
        for found in EMAIL_IN_TEXT_RE.findall(safe):
            low = found.lower()
            if low.endswith("@northstar.example") and low not in permitted:
                safe = re.sub(re.escape(found), "[REDACTED_USER]", safe, flags=re.IGNORECASE)

    return safe, None
