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
    """Bounded, timeout-protected LLM client with rate-aware model fallback and error tracking."""

    def __init__(self) -> None:
        self.last_error: Optional[str] = None
        self.last_error_at: Optional[str] = None
        self.last_success_at: Optional[str] = None
        self.last_model_used: Optional[str] = None
        self._model_cooldowns: dict[str, float] = {}

    def clear_error(self) -> None:
        self.last_error = None
        self.last_error_at = None
        self._model_cooldowns.clear()

    def _record_error(self, message: str) -> None:
        self.last_error = redact_text(message)[:400]
        self.last_error_at = datetime.now(timezone.utc).isoformat()

    def _record_success(self, model_name: Optional[str] = None) -> None:
        self.last_success_at = datetime.now(timezone.utc).isoformat()
        if model_name:
            self.last_model_used = model_name
        self.last_error = None
        self.last_error_at = None

    def get_gemini_candidates(self, primary_model: str) -> list[str]:
        """Return Gemini text-out models ordered by health/cooldown, keeping primary first when healthy."""
        settings = get_settings()
        ordered = [primary_model] + [m for m in settings.gemini_fallback_model_list if m != primary_model]
        now = time.monotonic()
        healthy = [m for m in ordered if self._model_cooldowns.get(m, 0.0) <= now]
        cooling = sorted(
            [m for m in ordered if self._model_cooldowns.get(m, 0.0) > now],
            key=lambda m: self._model_cooldowns.get(m, 0.0),
        )
        return healthy if healthy else cooling

    def mark_gemini_model_cooldown(self, model_name: str, exc: Exception) -> None:
        """Place a failing/rate-limited Gemini model on temporary cooldown so traffic routes to healthy models."""
        status_code = getattr(getattr(exc, "response", None), "status_code", None)
        body_lower = str(getattr(getattr(exc, "response", None), "text", "") or exc).lower()
        if status_code == 404:
            ttl = 3600.0
        elif status_code == 429:
            if "limit: 0" in body_lower or "perday" in body_lower or "daily" in body_lower or "rpd" in body_lower:
                ttl = 900.0
            else:
                ttl = 65.0
        elif isinstance(exc, httpx.TimeoutException) or status_code in {500, 502, 503, 504}:
            ttl = 45.0
        else:
            ttl = 30.0
        self._model_cooldowns[model_name] = time.monotonic() + ttl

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

        if provider == "gemini":
            candidates = self.get_gemini_candidates(model)
            last_exc: Optional[Exception] = None
            for idx, candidate in enumerate(candidates):
                attempts = 1 if len(candidates) > 1 else (settings.llm_max_retries + 1)
                for attempt in range(attempts):
                    try:
                        text = self._call_gemini(
                            base_url=base_url,
                            api_key=api_key,
                            model=candidate,
                            system_prompt=system_prompt,
                            user_prompt=user_prompt,
                            temperature=temperature,
                            timeout=settings.llm_timeout_seconds,
                            response_mime_type=response_mime_type,
                        )
                        self._record_success(candidate)
                        return text, False
                    except httpx.HTTPStatusError as exc:
                        last_exc = exc
                        status_code = exc.response.status_code
                        if status_code in {401, 403}:
                            err_msg = redact_text(str(exc))
                            logger.warning(
                                "Gemini authentication failed; skipping model fallbacks.",
                                extra={"extra_data": {"model": candidate, "status_code": status_code, "error": err_msg}},
                            )
                            self._record_error(f"gemini/{candidate}: {err_msg}")
                            return None, True
                        self.mark_gemini_model_cooldown(candidate, exc)
                        logger.warning(
                            "Gemini text model unavailable or rate-limited; rotating to next model.",
                            extra={
                                "extra_data": {
                                    "model": candidate,
                                    "status_code": status_code,
                                    "remaining_candidates": len(candidates) - idx - 1,
                                }
                            },
                        )
                        break
                    except httpx.TimeoutException as exc:
                        last_exc = exc
                        self.mark_gemini_model_cooldown(candidate, exc)
                        logger.warning(
                            "Gemini text model timed out; rotating to next model.",
                            extra={
                                "extra_data": {
                                    "model": candidate,
                                    "remaining_candidates": len(candidates) - idx - 1,
                                }
                            },
                        )
                        break
                    except Exception as exc:
                        last_exc = exc
                        err_msg = redact_text(str(exc))
                        logger.warning(
                            "Gemini request error; retrying/falling back.",
                            extra={"extra_data": {"model": candidate, "attempt": attempt + 1, "error": err_msg}},
                        )
                        if attempt + 1 < attempts:
                            time.sleep(0.3)

            self._record_error(f"gemini/{candidates[-1] if candidates else model}: {last_exc or 'All models exhausted'}")
            return None, True

        attempts = settings.llm_max_retries + 1
        last_exc = None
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
                    self._record_success(model)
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
