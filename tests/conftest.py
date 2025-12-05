"""Shared fixtures for integration tests."""

import pytest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
from unittest.mock import MagicMock, AsyncMock, patch

from reddit_monitor import (
    MonitorConfig,
    SubredditConfig,
    RedditPost,
    RedditComment,
    StateManager,
)
from reddit_monitor.config.loader import PollingConfig


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_config(temp_dir):
    """Create a sample MonitorConfig."""
    return MonitorConfig(
        subreddits=[
            SubredditConfig(
                name="python",
                criteria_file="python.md",
                github_labels=["python"],
                enabled=True,
            ),
            SubredditConfig(
                name="rust",
                criteria_file="rust.md",
                github_labels=["rust"],
                enabled=False,
            ),
        ],
        default_labels=["auto-generated"],
        value_threshold=0.7,
        polling=PollingConfig(posts=60, comments=300),
        state_file=temp_dir / "state.json",
    )


@pytest.fixture
def sample_criteria_dir(temp_dir):
    """Create a directory with sample criteria files."""
    criteria_dir = temp_dir / "criteria"
    criteria_dir.mkdir()

    (criteria_dir / "python.md").write_text("""
# Python Criteria

## Value Indicators
- Technical content
- New libraries

## Exclusion
- Memes
""")

    (criteria_dir / "rust.md").write_text("""
# Rust Criteria

## Value Indicators
- Systems programming
""")

    return criteria_dir


@pytest.fixture
def sample_post():
    """Create a sample RedditPost."""
    return RedditPost(
        id="abc123",
        subreddit="python",
        title="New async library announcement",
        author="pythondev",
        url="https://reddit.com/r/python/comments/abc123",
        selftext="I've been working on a new async library...",
        created_utc=datetime(2024, 1, 15, 12, 0, 0),
        score=150,
        num_comments=30,
        permalink="/r/python/comments/abc123/new_async_library/",
    )


@pytest.fixture
def sample_comments():
    """Create sample RedditComments."""
    return [
        RedditComment(
            id="comment1",
            post_id="abc123",
            subreddit="python",
            author="reviewer1",
            body="This looks great! Have you benchmarked against asyncio?",
            created_utc=datetime(2024, 1, 15, 13, 0, 0),
            score=25,
            parent_id="t3_abc123",
            permalink="/r/python/comments/abc123/new_async_library/comment1/",
        ),
        RedditComment(
            id="comment2",
            post_id="abc123",
            subreddit="python",
            author="reviewer2",
            body="Would love to see documentation.",
            created_utc=datetime(2024, 1, 15, 14, 0, 0),
            score=15,
            parent_id="t3_abc123",
            permalink="/r/python/comments/abc123/new_async_library/comment2/",
        ),
    ]


@pytest.fixture
def state_manager(temp_dir):
    """Create a StateManager with temp file."""
    return StateManager(temp_dir / "state.json")


@pytest.fixture
def mock_reddit_client():
    """Create a mock Reddit client."""
    client = AsyncMock()
    client.connect = AsyncMock()
    client.close = AsyncMock()
    client.__aenter__ = AsyncMock(return_value=client)
    client.__aexit__ = AsyncMock()
    return client


@pytest.fixture
def mock_github_client():
    """Create a mock GitHub client."""
    client = AsyncMock()
    client.create_issue = AsyncMock(return_value=42)
    client.update_issue_valuable = AsyncMock()
    client.close_issue_not_valuable = AsyncMock()
    client.add_changelog_update = AsyncMock()
    return client


@pytest.fixture
def mock_evaluator():
    """Create a mock Claude evaluator."""
    from reddit_monitor.core.events import EvaluationResult

    evaluator = AsyncMock()
    evaluator.evaluate_post = AsyncMock(
        return_value=EvaluationResult(
            is_valuable=True,
            score=0.85,
            summary="Great technical post",
            insights=["Insight 1", "Insight 2"],
            research_plan="Look into benchmarks",
        )
    )
    evaluator.evaluate_comments_batch = AsyncMock()
    return evaluator


@pytest.fixture
def mock_env_vars():
    """Mock all required environment variables."""
    env = {
        "REDDIT_CLIENT_ID": "test_client_id",
        "REDDIT_CLIENT_SECRET": "test_client_secret",
        "REDDIT_USER_AGENT": "test_agent",
        "GITHUB_TOKEN": "ghp_test_token",
        "GITHUB_REPOSITORY": "owner/repo",
    }
    with patch.dict("os.environ", env):
        yield env
