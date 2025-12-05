"""Configuration module for reddit-monitor."""

from .loader import MonitorConfig, SubredditConfig, load_config, load_criteria
from .settings import ClaudeSettings, GitHubSettings, MonitorSettings, RedditSettings

__all__ = [
    "ClaudeSettings",
    "GitHubSettings",
    "MonitorConfig",
    "MonitorSettings",
    "RedditSettings",
    "SubredditConfig",
    "load_config",
    "load_criteria",
]
