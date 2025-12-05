"""Unit tests for reddit client module."""

from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from .client import RedditClient
from .models import RedditPost


def describe_RedditClient():
    """Tests for RedditClient."""

    def describe_init():
        """Tests for initialization."""

        def it_initializes_without_browser():
            """Should initialize with no browser connection."""
            client = RedditClient()
            assert client._browser is None
            assert client._page is None

    def describe_connect():
        """Tests for connect method."""

        async def it_launches_browser():
            """Should launch a Playwright browser."""
            client = RedditClient()

            mock_browser = AsyncMock()
            mock_page = AsyncMock()
            mock_browser.new_page = AsyncMock(return_value=mock_page)

            mock_playwright = MagicMock()
            mock_playwright.chromium.launch = AsyncMock(return_value=mock_browser)

            with patch(
                "reddit_monitor.reddit.client.async_playwright"
            ) as mock_async_pw:
                mock_context = AsyncMock()
                mock_context.start = AsyncMock(return_value=mock_playwright)
                mock_async_pw.return_value = mock_context

                await client.connect()

                mock_playwright.chromium.launch.assert_called_once_with(headless=True)
                mock_browser.new_page.assert_called_once()
                assert client._browser is not None
                assert client._page is not None

    def describe_close():
        """Tests for close method."""

        async def it_closes_browser():
            """Should close the browser connection."""
            client = RedditClient()
            mock_page = AsyncMock()
            mock_browser = AsyncMock()
            mock_playwright = AsyncMock()

            client._page = mock_page
            client._browser = mock_browser
            client._playwright = mock_playwright

            await client.close()

            mock_page.close.assert_called_once()
            mock_browser.close.assert_called_once()
            mock_playwright.stop.assert_called_once()
            assert client._page is None
            assert client._browser is None

        async def it_handles_no_connection():
            """Should handle case where not connected."""
            client = RedditClient()
            client._page = None
            client._browser = None

            # Should not raise
            await client.close()

    def describe_get_new_posts():
        """Tests for get_new_posts method."""

        async def it_raises_when_not_connected():
            """Should raise RuntimeError when not connected."""
            client = RedditClient()

            with pytest.raises(RuntimeError, match="not connected"):
                async for _ in client.get_new_posts("python"):
                    pass

        async def it_navigates_to_subreddit():
            """Should navigate to the subreddit new page."""
            client = RedditClient()
            mock_page = AsyncMock()
            mock_page.query_selector_all = AsyncMock(return_value=[])
            mock_page.wait_for_selector = AsyncMock()
            client._page = mock_page

            posts = []
            async for post in client.get_new_posts("python", limit=10):
                posts.append(post)

            mock_page.goto.assert_called_once()
            call_args = mock_page.goto.call_args[0][0]
            assert "old.reddit.com/r/python/new" in call_args

    def describe_context_manager():
        """Tests for async context manager."""

        async def it_connects_and_closes():
            """Should connect on enter and close on exit."""
            client = RedditClient()

            with (
                patch.object(client, "connect", new_callable=AsyncMock) as mock_connect,
                patch.object(client, "close", new_callable=AsyncMock) as mock_close,
            ):
                async with client as c:
                    mock_connect.assert_called_once()
                    assert c is client

                mock_close.assert_called_once()


def describe_RedditPost_model():
    """Tests for RedditPost model."""

    def it_creates_with_all_fields():
        """Should create a RedditPost with all fields."""
        post = RedditPost(
            id="abc123",
            subreddit="python",
            title="Test Post",
            author="testuser",
            url="https://example.com",
            selftext="Content here",
            created_utc=datetime.now(),
            score=100,
            num_comments=50,
            permalink="/r/python/comments/abc123/test/",
        )

        assert post.id == "abc123"
        assert post.subreddit == "python"
        assert post.title == "Test Post"
        assert post.author == "testuser"
