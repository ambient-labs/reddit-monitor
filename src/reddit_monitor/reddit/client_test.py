"""Unit tests for reddit client module."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from .client import RedditClient
from .models import RedditPost, RedditComment
from ..config.settings import RedditSettings


@pytest.fixture
def mock_settings():
    """Create mock Reddit settings."""
    with patch.dict("os.environ", {
        "REDDIT_CLIENT_ID": "test_id",
        "REDDIT_CLIENT_SECRET": "test_secret",
        "REDDIT_USER_AGENT": "test_agent",
    }):
        return RedditSettings()


def describe_RedditClient():
    """Tests for RedditClient."""

    def describe_init():
        """Tests for initialization."""

        def it_stores_settings(mock_settings):
            """Should store the settings."""
            client = RedditClient(mock_settings)
            assert client.settings == mock_settings
            assert client._reddit is None

    def describe_connect():
        """Tests for connect method."""

        async def it_creates_reddit_instance(mock_settings):
            """Should create an asyncpraw Reddit instance."""
            client = RedditClient(mock_settings)

            with patch("reddit_monitor.reddit.client.asyncpraw.Reddit") as mock_reddit:
                await client.connect()

                mock_reddit.assert_called_once_with(
                    client_id="test_id",
                    client_secret="test_secret",
                    user_agent="test_agent",
                    username=None,
                    password=None,
                )
                assert client._reddit is not None

    def describe_close():
        """Tests for close method."""

        async def it_closes_reddit_connection(mock_settings):
            """Should close the Reddit connection."""
            client = RedditClient(mock_settings)
            mock_reddit = AsyncMock()
            client._reddit = mock_reddit

            await client.close()

            mock_reddit.close.assert_called_once()
            assert client._reddit is None

        async def it_handles_no_connection(mock_settings):
            """Should handle case where not connected."""
            client = RedditClient(mock_settings)
            client._reddit = None

            # Should not raise
            await client.close()

    def describe_get_new_posts():
        """Tests for get_new_posts method."""

        async def it_raises_when_not_connected(mock_settings):
            """Should raise RuntimeError when not connected."""
            client = RedditClient(mock_settings)

            with pytest.raises(RuntimeError, match="not connected"):
                async for _ in client.get_new_posts("python"):
                    pass

        async def it_yields_reddit_posts(mock_settings):
            """Should yield RedditPost instances."""
            client = RedditClient(mock_settings)

            # Create mock submission
            mock_submission = MagicMock()
            mock_submission.id = "abc123"
            mock_submission.title = "Test Post"
            mock_submission.author = MagicMock()
            mock_submission.author.__str__ = lambda self: "testuser"
            mock_submission.url = "https://example.com"
            mock_submission.selftext = "Content"
            mock_submission.created_utc = datetime.now().timestamp()
            mock_submission.score = 100
            mock_submission.num_comments = 10
            mock_submission.permalink = "/r/python/comments/abc123/test/"

            # Create async iterator
            async def mock_new(limit):
                yield mock_submission

            mock_subreddit = AsyncMock()
            mock_subreddit.new = mock_new

            mock_reddit = AsyncMock()
            mock_reddit.subreddit = AsyncMock(return_value=mock_subreddit)
            client._reddit = mock_reddit

            posts = []
            async for post in client.get_new_posts("python", limit=10):
                posts.append(post)

            assert len(posts) == 1
            assert isinstance(posts[0], RedditPost)
            assert posts[0].id == "abc123"
            assert posts[0].title == "Test Post"
            assert posts[0].subreddit == "python"

    def describe_context_manager():
        """Tests for async context manager."""

        async def it_connects_and_closes(mock_settings):
            """Should connect on enter and close on exit."""
            client = RedditClient(mock_settings)

            with patch.object(client, "connect", new_callable=AsyncMock) as mock_connect:
                with patch.object(client, "close", new_callable=AsyncMock) as mock_close:
                    async with client as c:
                        mock_connect.assert_called_once()
                        assert c is client

                    mock_close.assert_called_once()
