"""Extraction deep module: LLM email reading, quote verification, cost gating, and drafting."""

from northstar.extraction.providers import (
    AnthropicProvider,
    LLMCallResult,
    LLMProvider,
    OpenAIProvider,
    ProviderResponse,
    ReplayStore,
    load_dotenv_into_env,
    prompt_sha,
)
from northstar.extraction.service import (
    FatalLLMError,
    draft_message,
    extract_email,
    is_ooo_noise,
    verify_quote,
)

__all__ = [
    "AnthropicProvider",
    "FatalLLMError",
    "LLMCallResult",
    "LLMProvider",
    "OpenAIProvider",
    "ProviderResponse",
    "ReplayStore",
    "draft_message",
    "extract_email",
    "is_ooo_noise",
    "load_dotenv_into_env",
    "prompt_sha",
    "verify_quote",
]
