"""Reddit Monitor - Event-driven Reddit monitoring with Claude evaluation."""

from .config import (
    load_config,
    load_criteria,
    MonitorConfig,
    SubredditConfig,
    RedditSettings,
    GitHubSettings,
    ClaudeSettings,
    MonitorSettings,
)
from .core import MonitorEngine, Event, EventType, StateManager
from .reddit import RedditClient, RedditPost, RedditComment
from .github import GitHubIssueManager
from .evaluation import ClaudeEvaluator

__version__ = "0.1.0"

__all__ = [
    # Config
    "load_config",
    "load_criteria",
    "MonitorConfig",
    "SubredditConfig",
    "RedditSettings",
    "GitHubSettings",
    "ClaudeSettings",
    "MonitorSettings",
    # Core
    "MonitorEngine",
    "Event",
    "EventType",
    "StateManager",
    # Reddit
    "RedditClient",
    "RedditPost",
    "RedditComment",
    # GitHub
    "GitHubIssueManager",
    # Evaluation
    "ClaudeEvaluator",
]
