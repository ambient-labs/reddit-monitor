"""Configuration file loading and validation."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class SubredditConfig:
    """Configuration for a single subreddit to monitor."""

    name: str
    criteria_file: str
    github_labels: list[str] = field(default_factory=list)
    enabled: bool = True
    post_limit: int = 25
    comment_depth: int = 3


@dataclass
class PollingConfig:
    """Polling interval configuration."""

    posts: int = 60  # seconds
    comments: int = 300  # seconds


@dataclass
class MonitorConfig:
    """Complete monitor configuration loaded from YAML."""

    subreddits: list[SubredditConfig]
    default_labels: list[str] = field(default_factory=list)
    value_threshold: float = 0.7
    polling: PollingConfig = field(default_factory=PollingConfig)
    state_file: Path = Path("./.reddit_monitor_state.json")


def load_config(config_path: Path) -> MonitorConfig:
    """Load and validate YAML configuration file.

    Args:
        config_path: Path to the config.yaml file

    Returns:
        Validated MonitorConfig instance

    Raises:
        FileNotFoundError: If config file doesn't exist
        ValueError: If config is invalid
    """
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")

    with open(config_path) as f:
        data = yaml.safe_load(f)

    if not data:
        raise ValueError("Config file is empty")

    if "subreddits" not in data:
        raise ValueError("Config must contain 'subreddits' key")

    subreddits = [
        SubredditConfig(
            name=sub["name"],
            criteria_file=sub["criteria_file"],
            github_labels=sub.get("github_labels", []),
            enabled=sub.get("enabled", True),
            post_limit=sub.get("post_limit", 25),
            comment_depth=sub.get("comment_depth", 3),
        )
        for sub in data["subreddits"]
    ]

    polling_data = data.get("polling", {})
    polling = PollingConfig(
        posts=polling_data.get("posts", 60),
        comments=polling_data.get("comments", 300),
    )

    return MonitorConfig(
        subreddits=subreddits,
        default_labels=data.get("default_labels", []),
        value_threshold=data.get("value_threshold", 0.7),
        polling=polling,
        state_file=Path(data.get("state_file", "./.reddit_monitor_state.json")),
    )


def load_criteria(criteria_dir: Path, filename: str) -> str:
    """Load markdown criteria file content.

    Args:
        criteria_dir: Directory containing criteria files
        filename: Name of the criteria file (e.g., "python.md")

    Returns:
        Raw markdown content of the criteria file

    Raises:
        FileNotFoundError: If criteria file doesn't exist
    """
    filepath = criteria_dir / filename
    if not filepath.exists():
        raise FileNotFoundError(f"Criteria file not found: {filepath}")

    return filepath.read_text()
