"""Configuration module for reddit-monitor."""

from .loader import MonitorConfig, SubredditConfig, load_config, load_criteria
from .settings import ClaudeSettings, GitHubSettings, MonitorSettings

__all__ = [
    "ClaudeSettings",
    "GitHubSettings",
    "MonitorConfig",
    "MonitorSettings",
    "SubredditConfig",
    "load_config",
    "load_criteria",
]
