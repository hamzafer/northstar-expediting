"""Thin LLM provider protocol (Anthropic live w/ prompt caching, OpenAI adapter, Offline Replay)."""

import hashlib
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Protocol

import anthropic
import openai
from pydantic import BaseModel
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from northstar.config import ProjectConfig
from northstar.telemetry.budget import SpendCap

CallKind = Literal["extract", "draft"]


class ProviderResponse(BaseModel):
    """Raw completion returned by an LLM provider."""

    raw_text: str
    input_tokens: int
    output_tokens: int
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0
    latency_ms: float
    stop_reason: str = "end_turn"


class LLMCallResult(BaseModel):
    """Structured record of one LLM completion (live or replayed)."""

    model: str
    call_kind: CallKind
    prompt_hash: str
    raw_text: str
    input_tokens: int
    output_tokens: int
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0
    latency_ms: float
    cost_usd: float
    from_cache: bool
    stop_reason: str = "end_turn"


class ReplayMissError(KeyError):
    """The offline replay cache has no answer for this exact prompt (inputs or prompt changed)."""


class LLMProvider(Protocol):
    def complete(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str,
        max_tokens: int,
    ) -> ProviderResponse:
        """Execute a completion and return structured text, usage, latency, and stop_reason."""
        ...


def load_dotenv_into_env(env_path: Path) -> None:
    """Load key=value pairs from .env into os.environ without printing or logging secrets."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        k = key.strip()
        if k and k not in os.environ:
            os.environ[k] = value.strip().strip('"').strip("'")


def prompt_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def replay_key_hash(system_prompt: str, user_prompt: str) -> str:
    """Replay key over the FULL prompt (system + user), so any input change misses the cache."""
    return prompt_sha(f"{system_prompt}\n---\n{user_prompt}")


class AnthropicProvider:
    """Live Anthropic Messages API provider (prompt caching + ThinkingBlock + stop_reason)."""

    def __init__(self, api_key: str | None = None) -> None:
        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        self._client = anthropic.Anthropic(api_key=key)

    def complete(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str,
        max_tokens: int,
    ) -> ProviderResponse:
        return self._complete_with_retry(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
            max_tokens=max_tokens,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((anthropic.RateLimitError, anthropic.APIConnectionError)),
        reraise=True,
    )
    def _complete_with_retry(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str,
        max_tokens: int,
    ) -> ProviderResponse:
        t0 = time.perf_counter()
        # All Claude 5.x models may emit adaptive thinking blocks; ensure >= 2048 output tokens.
        effective_max = max(max_tokens, 2048)
        res = self._client.messages.create(
            model=model,
            max_tokens=effective_max,
            system=[
                {
                    "type": "text",
                    "text": system_prompt,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_prompt}],
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        text = "".join(
            getattr(block, "text", "")
            for block in res.content
            if getattr(block, "type", None) == "text"
        ).strip()
        stop_reason = str(getattr(res, "stop_reason", "end_turn") or "end_turn")
        cache_read = int(getattr(res.usage, "cache_read_input_tokens", 0) or 0)
        cache_write = int(getattr(res.usage, "cache_creation_input_tokens", 0) or 0)
        return ProviderResponse(
            raw_text=text,
            input_tokens=res.usage.input_tokens,
            output_tokens=res.usage.output_tokens,
            cache_read_input_tokens=cache_read,
            cache_creation_input_tokens=cache_write,
            latency_ms=latency_ms,
            stop_reason=stop_reason,
        )


class OpenAIProvider:
    """OpenAI Responses API adapter kept in code (unused in current Claude benchmark)."""

    def __init__(self, api_key: str | None = None) -> None:
        key = api_key or os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        self._client = openai.OpenAI(api_key=key)

    def complete(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str,
        max_tokens: int,
    ) -> ProviderResponse:
        return self._complete_with_retry(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
            max_tokens=max_tokens,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        retry=retry_if_exception_type((openai.RateLimitError, openai.APIConnectionError)),
        reraise=True,
    )
    def _complete_with_retry(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str,
        max_tokens: int,
    ) -> ProviderResponse:
        t0 = time.perf_counter()
        res = self._client.responses.create(
            model=model,
            instructions=system_prompt,
            input=user_prompt,
            max_output_tokens=max_tokens,
        )
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        in_tok = res.usage.input_tokens if res.usage else 0
        out_tok = res.usage.output_tokens if res.usage else 0
        stop_reason = str(getattr(res, "status", "completed") or "completed")
        return ProviderResponse(
            raw_text=res.output_text.strip(),
            input_tokens=in_tok,
            output_tokens=out_tok,
            latency_ms=latency_ms,
            stop_reason=stop_reason,
        )


class ReplayStore:
    """Committed offline replay cache keyed by (email_id, call_kind, model, prompt_hash)."""

    def __init__(self, base_dir: Path) -> None:
        self._base_dir = base_dir
        self._memory: dict[tuple[str, CallKind], dict[str, dict[str, Any]]] = {}

    def _file_for(self, model: str, call_kind: CallKind) -> Path:
        safe_model = model.replace("/", "_")
        return self._base_dir / f"{safe_model}__{call_kind}.json"

    def _load_bucket(self, model: str, call_kind: CallKind) -> dict[str, dict[str, Any]]:
        key = (model, call_kind)
        if key not in self._memory:
            path = self._file_for(model, call_kind)
            if path.exists():
                self._memory[key] = json.loads(path.read_text(encoding="utf-8"))
            else:
                self._memory[key] = {}
        return self._memory[key]

    def get(
        self, *, email_id: str, call_kind: CallKind, model: str, prompt_hash: str
    ) -> LLMCallResult | None:
        bucket = self._load_bucket(model, call_kind)
        entry = bucket.get(f"{email_id}:{prompt_hash}")
        if entry is None:
            return None
        return LLMCallResult.model_validate({**entry, "from_cache": True})

    def put(self, *, email_id: str, result: LLMCallResult) -> None:
        bucket = self._load_bucket(result.model, result.call_kind)
        bucket[f"{email_id}:{result.prompt_hash}"] = result.model_dump()
        self._base_dir.mkdir(parents=True, exist_ok=True)
        path = self._file_for(result.model, result.call_kind)
        path.write_text(json.dumps(dict(sorted(bucket.items())), indent=2), encoding="utf-8")


def call_with_replay_and_cap(
    *,
    email_id: str,
    call_kind: CallKind,
    system_prompt: str,
    user_prompt: str,
    model: str,
    max_tokens: int,
    config: ProjectConfig,
    replay_store: ReplayStore,
    provider: LLMProvider | None,
    spend_cap: SpendCap,
    replay_only: bool = True,
) -> LLMCallResult:
    """Resolve from replay cache or execute a live call guarded by SpendCap."""
    p_hash = replay_key_hash(system_prompt, user_prompt)
    cached = replay_store.get(
        email_id=email_id, call_kind=call_kind, model=model, prompt_hash=p_hash
    )
    if cached is not None:
        return cached

    if replay_only or provider is None:
        raise ReplayMissError(
            f"Replay cache miss for ({email_id}, {call_kind}, {model}, {p_hash}) "
            "while running in offline replay mode."
        )

    # Estimate input conservatively from actual prompt size + effective output cap.
    est_in_tokens = max(800, (len(system_prompt) + len(user_prompt)) // 3)
    est_out_tokens = max(max_tokens, 2048)
    est_cost = config.llm.estimate_cost_usd(model, est_in_tokens, est_out_tokens)
    spend_cap.check_before_call(est_cost)

    resp = provider.complete(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        model=model,
        max_tokens=max_tokens,
    )
    actual_cost = config.llm.estimate_cost_usd(
        model,
        resp.input_tokens,
        resp.output_tokens,
        cache_read_input_tokens=resp.cache_read_input_tokens,
        cache_creation_input_tokens=resp.cache_creation_input_tokens,
    )
    spend_cap.record(model, actual_cost)

    result = LLMCallResult(
        model=model,
        call_kind=call_kind,
        prompt_hash=p_hash,
        raw_text=resp.raw_text,
        input_tokens=resp.input_tokens,
        output_tokens=resp.output_tokens,
        cache_read_input_tokens=resp.cache_read_input_tokens,
        cache_creation_input_tokens=resp.cache_creation_input_tokens,
        latency_ms=resp.latency_ms,
        cost_usd=round(actual_cost, 6),
        from_cache=False,
        stop_reason=resp.stop_reason,
    )
    replay_store.put(email_id=email_id, result=result)
    return result


def append_llm_log(
    log_path: Path,
    *,
    email_id: str,
    model: str,
    call_kind: CallKind,
    prompt_hash: str,
    result: LLMCallResult | None,
    quote_verified: bool | None = None,
    error_type: str | None = None,
    error_message: str | None = None,
) -> None:
    """Append a structured JSONL record for every LLM call, including failures and cache tokens."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": datetime.now(UTC).isoformat(),
        "email_id": email_id,
        "call_kind": call_kind,
        "model": model,
        "prompt_hash": prompt_hash,
        "input_tokens": result.input_tokens if result else 0,
        "output_tokens": result.output_tokens if result else 0,
        "cache_read_input_tokens": result.cache_read_input_tokens if result else 0,
        "cache_creation_input_tokens": result.cache_creation_input_tokens if result else 0,
        "cost_usd": result.cost_usd if result else 0.0,
        "latency_ms": result.latency_ms if result else 0.0,
        "from_cache": result.from_cache if result else False,
        "stop_reason": result.stop_reason if result else "error",
        "quote_verified": quote_verified,
        "error_type": error_type,
        "error_message": error_message,
        "output": result.raw_text if result else "",
    }
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
