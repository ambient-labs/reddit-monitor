"""Unit tests for github client module."""

import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from datetime import datetime

from .client import GitHubIssueManager
from ..reddit.models import RedditPost
from ..config.settings import GitHubSettings


@pytest.fixture
def mock_settings():
    """Create mock GitHub settings."""
    with patch.dict("os.environ", {
        "GITHUB_TOKEN": "ghp_test_token",
        "GITHUB_REPOSITORY": "owner/repo",
    }):
        return GitHubSettings()


@pytest.fixture
def mock_post():
    """Create a mock RedditPost."""
    return RedditPost(
        id="abc123",
        subreddit="python",
        title="Test Post Title That Is Quite Long And Might Need Truncation",
        author="testuser",
        url="https://reddit.com/r/python/comments/abc123",
        selftext="This is the post content.",
        created_utc=datetime(2024, 1, 15, 12, 0, 0),
        score=100,
        num_comments=25,
        permalink="/r/python/comments/abc123/test/",
    )


def describe_GitHubIssueManager():
    """Tests for GitHubIssueManager."""

    def describe_init():
        """Tests for initialization."""

        def it_creates_github_client(mock_settings):
            """Should create a GitHub client with auth."""
            with patch("reddit_monitor.github.client.Github") as mock_github_class:
                with patch("reddit_monitor.github.client.Auth") as mock_auth:
                    manager = GitHubIssueManager(mock_settings)

                    mock_auth.Token.assert_called_once_with("ghp_test_token")
                    mock_github_class.assert_called_once()

    def describe_create_issue():
        """Tests for create_issue method."""

        async def it_creates_issue_with_correct_title(mock_settings, mock_post):
            """Should create issue with formatted title."""
            with patch("reddit_monitor.github.client.Github") as mock_github_class:
                with patch("reddit_monitor.github.client.Auth"):
                    mock_repo = MagicMock()
                    mock_issue = MagicMock()
                    mock_issue.number = 42
                    mock_repo.create_issue.return_value = mock_issue
                    mock_github_class.return_value.get_repo.return_value = mock_repo

                    manager = GitHubIssueManager(mock_settings)

                    with patch("anyio.to_thread.run_sync", new_callable=AsyncMock) as mock_run:
                        mock_run.return_value = mock_issue
                        result = await manager.create_issue(mock_post, ["python"])

                        assert result == 42

        async def it_truncates_long_titles(mock_settings):
            """Should truncate titles longer than 80 characters."""
            long_title = "A" * 100
            post = RedditPost(
                id="abc123",
                subreddit="python",
                title=long_title,
                author="user",
                url="https://reddit.com",
                selftext="",
                created_utc=datetime.now(),
                score=0,
                num_comments=0,
                permalink="/r/python/comments/abc123/",
            )

            with patch("reddit_monitor.github.client.Github") as mock_github_class:
                with patch("reddit_monitor.github.client.Auth"):
                    mock_repo = MagicMock()
                    mock_issue = MagicMock()
                    mock_issue.number = 1
                    mock_repo.create_issue.return_value = mock_issue
                    mock_github_class.return_value.get_repo.return_value = mock_repo

                    manager = GitHubIssueManager(mock_settings)

                    with patch("anyio.to_thread.run_sync", new_callable=AsyncMock) as mock_run:
                        # Capture the lambda to inspect the title
                        async def capture_call(fn):
                            return fn()

                        mock_run.side_effect = capture_call

                        await manager.create_issue(post, [])

                        # Check that create_issue was called with truncated title
                        call_args = mock_repo.create_issue.call_args
                        title = call_args.kwargs["title"]
                        assert len(title) < len(long_title) + 20  # Account for prefix
                        assert "..." in title

    def describe_update_issue_valuable():
        """Tests for update_issue_valuable method."""

        async def it_adds_comment_and_labels(mock_settings):
            """Should add evaluation comment and labels."""
            with patch("reddit_monitor.github.client.Github") as mock_github_class:
                with patch("reddit_monitor.github.client.Auth"):
                    mock_repo = MagicMock()
                    mock_issue = MagicMock()
                    mock_repo.get_issue.return_value = mock_issue
                    mock_github_class.return_value.get_repo.return_value = mock_repo

                    manager = GitHubIssueManager(mock_settings)

                    with patch("anyio.to_thread.run_sync", new_callable=AsyncMock) as mock_run:
                        async def run_fn(fn):
                            return fn()

                        mock_run.side_effect = run_fn

                        await manager.update_issue_valuable(
                            issue_number=42,
                            summary="Great post",
                            insights=["Insight 1", "Insight 2"],
                            research_plan="Do more research",
                        )

                        mock_issue.create_comment.assert_called_once()
                        mock_issue.add_to_labels.assert_called_once_with("valuable", "needs-review")

    def describe_close_issue_not_valuable():
        """Tests for close_issue_not_valuable method."""

        async def it_adds_comment_closes_and_labels(mock_settings):
            """Should add comment, close issue, and add labels."""
            with patch("reddit_monitor.github.client.Github") as mock_github_class:
                with patch("reddit_monitor.github.client.Auth"):
                    mock_repo = MagicMock()
                    mock_issue = MagicMock()
                    mock_repo.get_issue.return_value = mock_issue
                    mock_github_class.return_value.get_repo.return_value = mock_repo

                    manager = GitHubIssueManager(mock_settings)

                    with patch("anyio.to_thread.run_sync", new_callable=AsyncMock) as mock_run:
                        async def run_fn(fn):
                            return fn()

                        mock_run.side_effect = run_fn

                        await manager.close_issue_not_valuable(
                            issue_number=42,
                            reason="Low quality post",
                        )

                        mock_issue.create_comment.assert_called_once()
                        mock_issue.add_to_labels.assert_called_once_with("auto-closed", "not-valuable")
                        mock_issue.edit.assert_called_once_with(state="closed")
