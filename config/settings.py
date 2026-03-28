from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Anthropic
    anthropic_api_key: str = Field(..., description="Anthropic API key")
    claude_model: str = Field("claude-sonnet-4-6", description="Claude model ID")

    # Concurrency & rate limiting
    max_concurrent_agents: int = Field(3, description="Max agents running in parallel")
    rate_limit_delay: float = Field(2.0, description="Seconds between requests per domain")

    # Storage
    database_path: Path = Field(Path("./data/ceramics.db"), description="SQLite DB path")
    output_path: Path = Field(Path("./data/output"), description="JSON output directory")

    # Logging
    log_level: str = Field("INFO", description="Log level")

    # Browser (Playwright)
    browser_type: str = Field("chromium", description="Playwright browser type")
    browser_headless: bool = Field(True, description="Run browser in headless mode")

    # HTTP
    http_timeout: int = Field(30, description="HTTP request timeout in seconds")
    max_retries: int = Field(3, description="Max retries for failed requests")

    def ensure_directories(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.mkdir(parents=True, exist_ok=True)


settings = Settings()  # type: ignore[call-arg]
