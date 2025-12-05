"""Reddit Monitor - Event-driven Reddit monitoring with Claude evaluation."""

from .config import (
    ClaudeSettings,
    GitHubSettings,
    MonitorConfig,
    MonitorSettings,
    RedditSettings,
    SubredditConfig,
    load_config,
    load_criteria,
)
from .core import Event, EventType, MonitorEngine, StateManager
from .evaluation import ClaudeEvaluator
from .github import GitHubIssueManager
from .reddit import RedditClient, RedditComment, RedditPost

__version__ = "0.1.0"

__all__ = [
    "ClaudeEvaluator",
    "ClaudeSettings",
    "Event",
    "EventType",
    "GitHubIssueManager",
    "GitHubSettings",
    "MonitorConfig",
    "MonitorEngine",
    "MonitorSettings",
    "RedditClient",
    "RedditComment",
    "RedditPost",
    "RedditSettings",
    "StateManager",
    "SubredditConfig",
    "load_config",
    "load_criteria",
]
