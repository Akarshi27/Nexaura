"""Configurable LLM provider adapter (Grok / OpenAI / Gemini) with deterministic offline fallback."""

import json
import re
import time
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Test hook to simulate provider outage/timeout without modifying environment
_FORCE_LLM_FAILURE = False


def set_force_llm_failure(enabled: bool) -> None:
    global _FORCE_LLM_FAILURE
    _FORCE_LLM_FAILURE = enabled


class LLMAdapter:
    """Bounded, timeout-protected LLM client with clean fallback."""

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
    ) -> Optional[str]:
        """Call configured LLM provider with bounded retries/timeout. Returns None if unavailable."""
        if _FORCE_LLM_FAILURE:
            logger.warning("LLM call skipped due to simulated provider failure flag.")
            return None

        settings = get_settings()
        provider, api_key, model, base_url = settings.resolve_llm_config()
        if provider == "deterministic" or not api_key:
            return None

        attempts = settings.llm_max_retries + 1
        for attempt in range(attempts):
            try:
                if provider in {"groq", "grok", "openai"}:
                    return self._call_openai_compatible(
                        base_url=base_url,
                        api_key=api_key,
                        model=model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        temperature=temperature,
                        timeout=settings.llm_timeout_seconds,
                    )
                if provider == "gemini":
                    return self._call_gemini(
                        base_url=base_url,
                        api_key=api_key,
                        model=model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        temperature=temperature,
                        timeout=settings.llm_timeout_seconds,
                    )
            except Exception as exc:
                logger.warning(
                    "LLM provider request failed; falling back if retries exhausted.",
                    extra={"extra_data": {"provider": provider, "attempt": attempt + 1, "error": str(exc)}},
                )
                if attempt + 1 < attempts:
                    time.sleep(0.3)
        return None

    def _call_openai_compatible(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        timeout: int,
    ) -> str:
        url = f"{base_url.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    def _call_gemini(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        timeout: int,
    ) -> str:
        url = f"{base_url.rstrip('/')}/models/{model}:generateContent?key={api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()


llm_adapter = LLMAdapter()


def safe_json_extract(text: Optional[str]) -> Optional[dict]:
    """Attempt to parse a JSON object from LLM text output."""
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").lstrip("json").strip()
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def clean_human_prose(text: str) -> str:
    """Convert markdown/code-styled text into clean human-readable prose without *, -, _, #, or backticks."""
    if not text:
        return ""
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if re.match(r"^[-*_]{3,}$", line):
            continue
        # Strip markdown heading markers (#, ##, ###)
        line = re.sub(r"^#{1,6}\s+", "", line)
        # Convert markdown bullet prefixes (- or *) into clean bullet dot
        line = re.sub(r"^[-*]\s+", "• ", line)
        # Strip bold/italic asterisks and inline backticks
        line = line.replace("**", "").replace("__", "").replace("`", "")
        line = re.sub(r"(?<!\w)\*([^\n*]+?)\*(?!\w)", r"\1", line)
        # Replace remaining snake_case identifiers with spaced words (while preserving URLs/emails)
        line = re.sub(r"\b([a-zA-Z0-9]+(?:_[a-zA-Z0-9]+)+)\b", lambda m: m.group(1).replace("_", " "), line)
        # Clean stray isolated dashes used as separators
        line = re.sub(r"\s+--\s+", ": ", line)
        lines.append(line)
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()
