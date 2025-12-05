"""Async Reddit API client using asyncpraw."""

from collections.abc import AsyncIterator
from datetime import datetime

import asyncpraw
from asyncpraw.models import Comment, Submission

from ..config.settings import RedditSettings
from .models import RedditComment, RedditPost


class RedditClient:
    """Async Reddit API client wrapper."""

    def __init__(self, settings: RedditSettings):
        """Initialize the Reddit client.

        Args:
            settings: Reddit API credentials and settings
        """
        self.settings = settings
        self._reddit: asyncpraw.Reddit | None = None

    async def connect(self) -> None:
        """Initialize the Reddit connection."""
        self._reddit = asyncpraw.Reddit(
            client_id=self.settings.client_id,
            client_secret=self.settings.client_secret,
            user_agent=self.settings.user_agent,
            username=self.settings.username,
            password=self.settings.password,
        )

    async def close(self) -> None:
        """Close the Reddit connection."""
        if self._reddit:
            await self._reddit.close()
            self._reddit = None

    async def get_new_posts(
        self,
        subreddit_name: str,
        limit: int = 25,
    ) -> AsyncIterator[RedditPost]:
        """Fetch new posts from a subreddit.

        Args:
            subreddit_name: Name of the subreddit (without r/)
            limit: Maximum number of posts to fetch

        Yields:
            RedditPost instances for each new post
        """
        if not self._reddit:
            raise RuntimeError("Reddit client not connected. Call connect() first.")

        subreddit = await self._reddit.subreddit(subreddit_name)
        async for submission in subreddit.new(limit=limit):
            yield self._submission_to_post(submission, subreddit_name)

    async def get_post(self, post_id: str) -> RedditPost:
        """Fetch a specific post by ID.

        Args:
            post_id: The Reddit post ID

        Returns:
            RedditPost instance
        """
        if not self._reddit:
            raise RuntimeError("Reddit client not connected. Call connect() first.")

        submission = await self._reddit.submission(id=post_id)
        return self._submission_to_post(submission, str(submission.subreddit))

    async def get_post_comments(
        self,
        post_id: str,
        depth: int = 3,
    ) -> AsyncIterator[RedditComment]:
        """Fetch comments for a specific post.

        Args:
            post_id: The Reddit post ID
            depth: How deep to fetch nested comments (limits "more comments" expansion)

        Yields:
            RedditComment instances for each comment
        """
        if not self._reddit:
            raise RuntimeError("Reddit client not connected. Call connect() first.")

        submission = await self._reddit.submission(id=post_id)
        await submission.comments.replace_more(limit=depth)

        for comment in submission.comments.list():
            if isinstance(comment, Comment) and hasattr(comment, "body"):
                yield self._comment_to_model(comment, post_id, str(submission.subreddit))

    def _submission_to_post(self, submission: Submission, subreddit_name: str) -> RedditPost:
        """Convert asyncpraw Submission to RedditPost model."""
        return RedditPost(
            id=submission.id,
            subreddit=subreddit_name,
            title=submission.title,
            author=str(submission.author) if submission.author else "[deleted]",
            url=submission.url,
            selftext=submission.selftext or "",
            created_utc=datetime.fromtimestamp(submission.created_utc),
            score=submission.score,
            num_comments=submission.num_comments,
            permalink=submission.permalink,
        )

    def _comment_to_model(
        self, comment: Comment, post_id: str, subreddit_name: str
    ) -> RedditComment:
        """Convert asyncpraw Comment to RedditComment model."""
        return RedditComment(
            id=comment.id,
            post_id=post_id,
            subreddit=subreddit_name,
            author=str(comment.author) if comment.author else "[deleted]",
            body=comment.body,
            created_utc=datetime.fromtimestamp(comment.created_utc),
            score=comment.score,
            parent_id=comment.parent_id,
            permalink=comment.permalink,
        )

    async def __aenter__(self) -> "RedditClient":
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, *args) -> None:
        """Async context manager exit."""
        await self.close()
