"""Environment-based settings using pydantic-settings."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class RedditSettings(BaseSettings):
    """Reddit API credentials from environment variables."""

    model_config = SettingsConfigDict(env_prefix="REDDIT_")

    client_id: str
    client_secret: str
    user_agent: str = "reddit-monitor:v0.1.0"
    username: str | None = None
    password: str | None = None


class GitHubSettings(BaseSettings):
    """GitHub API settings from environment variables."""

    model_config = SettingsConfigDict(env_prefix="GITHUB_")

    token: str
    repository: str  # "owner/repo" format


class ClaudeSettings(BaseSettings):
    """Claude API settings from environment variables."""

    model_config = SettingsConfigDict(env_prefix="CLAUDE_")

    model: str = "claude-sonnet-4-20250514"
    max_turns: int = 1


class MonitorSettings(BaseSettings):
    """General monitor settings from environment variables."""

    model_config = SettingsConfigDict(env_prefix="MONITOR_")

    config_path: Path = Path("./config.yaml")
    criteria_dir: Path = Path("./criteria")
    state_file: Path = Path("./.reddit_monitor_state.json")
    poll_interval_seconds: int = 60
    comment_batch_interval_seconds: int = 300
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
