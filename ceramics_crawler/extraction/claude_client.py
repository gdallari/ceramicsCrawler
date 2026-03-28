from __future__ import annotations

import anthropic
import structlog

logger = structlog.get_logger(__name__)


class ClaudeClient:
    """Singleton async wrapper around the Anthropic API client."""

    _instance: "ClaudeClient | None" = None

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6") -> None:
        self._client = anthropic.AsyncAnthropic(api_key=api_key)
        self._model = model
        self._total_tokens = 0

    @classmethod
    def get_instance(cls) -> "ClaudeClient":
        if cls._instance is None:
            from config.settings import settings
            cls._instance = cls(
                api_key=settings.anthropic_api_key,
                model=settings.claude_model,
            )
        return cls._instance

    async def extract(
        self,
        prompt: str,
        text: str,
        max_tokens: int = 4096,
        system: str | None = None,
    ) -> str:
        messages = [{"role": "user", "content": f"{prompt}\n\n---\n\n{text}"}]
        kwargs: dict = dict(
            model=self._model,
            max_tokens=max_tokens,
            messages=messages,
        )
        if system:
            kwargs["system"] = system

        logger.debug("claude.request", model=self._model, prompt_chars=len(prompt), text_chars=len(text))
        response = await self._client.messages.create(**kwargs)
        tokens = response.usage.input_tokens + response.usage.output_tokens
        self._total_tokens += tokens
        logger.debug("claude.response", tokens=tokens, total_tokens=self._total_tokens)

        return response.content[0].text

    @property
    def total_tokens_used(self) -> int:
        return self._total_tokens
