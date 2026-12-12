"""Configurable LLM provider adapter (Gemini / Groq / Grok / OpenAI) with deterministic offline fallback."""

import json
import re
import time
from datetime import datetime, timezone
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.logging import get_logger, redact_text

logger = get_logger(__name__)

# Test hook to simulate provider outage/timeout without modifying environment
_FORCE_LLM_FAILURE = False


def set_force_llm_failure(enabled: bool) -> None:
    global _FORCE_LLM_FAILURE
    _FORCE_LLM_FAILURE = enabled
    if not enabled:
        llm_adapter.clear_error()


class LLMAdapter:
    """Bounded, timeout-protected LLM client with clean fallback and error tracking."""

    def __init__(self) -> None:
        self.last_error: Optional[str] = None
        self.last_error_at: Optional[str] = None
        self.last_success_at: Optional[str] = None

    def clear_error(self) -> None:
        self.last_error = None
        self.last_error_at = None

    def _record_error(self, message: str) -> None:
        self.last_error = redact_text(message)[:400]
        self.last_error_at = datetime.now(timezone.utc).isoformat()

    def _record_success(self) -> None:
        self.last_success_at = datetime.now(timezone.utc).isoformat()
        self.last_error = None
        self.last_error_at = None

    def generate_text_with_meta(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        response_mime_type: Optional[str] = None,
    ) -> tuple[Optional[str], bool]:
        """Call configured LLM provider. Returns (text, used_fallback)."""
        if _FORCE_LLM_FAILURE:
            logger.warning("LLM call skipped due to simulated provider failure flag.")
            self._record_error("Simulated LLM provider failure (test hook).")
            return None, True

        settings = get_settings()
        provider, api_key, model, base_url = settings.resolve_llm_config()
        if provider == "deterministic" or not api_key:
            return None, True

        attempts = settings.llm_max_retries + 1
        last_exc: Optional[Exception] = None
        for attempt in range(attempts):
            try:
                if provider in {"groq", "grok", "openai"}:
                    text = self._call_openai_compatible(
                        base_url=base_url,
                        api_key=api_key,
                        model=model,
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        temperature=temperature,
                        timeout=settings.llm_timeout_seconds,
                    )
                    self._record_success()
                    return text, False
                if provider == "gemini":
                    try:
                        text = self._call_gemini(
                            base_url=base_url,
                            api_key=api_key,
                            model=model,
                            system_prompt=system_prompt,
                            user_prompt=user_prompt,
                            temperature=temperature,
                            timeout=settings.llm_timeout_seconds,
                            response_mime_type=response_mime_type,
                        )
                    except (httpx.TimeoutException, httpx.HTTPStatusError) as primary_exc:
                        status_code = getattr(getattr(primary_exc, "response", None), "status_code", None)
                        if model != "gemini-3.5-flash-lite" and (
                            isinstance(primary_exc, httpx.TimeoutException) or status_code in {404, 429, 503}
                        ):
                            logger.warning(
                                "Primary Gemini model unavailable/slow; retrying with gemini-3.5-flash-lite.",
                                extra={"extra_data": {"primary_model": model, "status_code": status_code}},
                            )
                            text = self._call_gemini(
                                base_url=base_url,
                                api_key=api_key,
                                model="gemini-3.5-flash-lite",
                                system_prompt=system_prompt,
                                user_prompt=user_prompt,
                                temperature=temperature,
                                timeout=min(settings.llm_timeout_seconds, 15),
                                response_mime_type=response_mime_type,
                            )
                        else:
                            raise
                    self._record_success()
                    return text, False
            except Exception as exc:
                last_exc = exc
                err_msg = redact_text(str(exc))
                logger.warning(
                    "LLM provider request failed; falling back if retries exhausted.",
                    extra={"extra_data": {"provider": provider, "model": model, "attempt": attempt + 1, "error": err_msg}},
                )
                if attempt + 1 < attempts:
                    time.sleep(0.3)

        self._record_error(f"{provider}/{model}: {last_exc or 'Request failed'}")
        return None, True

    def generate_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.2,
        response_mime_type: Optional[str] = None,
    ) -> Optional[str]:
        """Call configured LLM provider with bounded retries/timeout. Returns None if unavailable."""
        text, _ = self.generate_text_with_meta(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            response_mime_type=response_mime_type,
        )
        return text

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
        response_mime_type: Optional[str] = None,
    ) -> str:
        url = f"{base_url.rstrip('/')}/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }
        gen_config: dict = {"temperature": temperature}
        if response_mime_type:
            gen_config["responseMimeType"] = response_mime_type
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": gen_config,
        }
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            parts = data["candidates"][0]["content"].get("parts", [])
            non_thought_texts = [p["text"] for p in parts if isinstance(p, dict) and "text" in p and not p.get("thought")]
            if non_thought_texts:
                return "\n".join(non_thought_texts).strip()
            all_texts = [p["text"] for p in parts if isinstance(p, dict) and "text" in p]
            return "\n".join(all_texts).strip()


llm_adapter = LLMAdapter()


def safe_json_extract(text: Optional[str]) -> Optional[dict]:
    """Attempt to parse a JSON object from LLM text output."""
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        match = re.search(r"\{[\s\S]*\}", cleaned)
        if not match:
            return None
        try:
            parsed = json.loads(match.group(0))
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
