"""Data models for Reddit content."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class RedditPost:
    """Represents a Reddit submission/post."""

    id: str
    subreddit: str
    title: str
    author: str
    url: str
    selftext: str
    created_utc: datetime
    score: int
    num_comments: int
    permalink: str

    @property
    def full_url(self) -> str:
        """Get the full Reddit URL for this post."""
        return f"https://reddit.com{self.permalink}"

    @property
    def is_self_post(self) -> bool:
        """Check if this is a self/text post vs a link post."""
        return self.url.startswith("https://www.reddit.com/r/")


@dataclass
class RedditComment:
    """Represents a Reddit comment."""

    id: str
    post_id: str
    subreddit: str
    author: str
    body: str
    created_utc: datetime
    score: int
    parent_id: str
    permalink: str

    @property
    def full_url(self) -> str:
        """Get the full Reddit URL for this comment."""
        return f"https://reddit.com{self.permalink}"

    @property
    def is_top_level(self) -> bool:
        """Check if this is a top-level comment (reply to post, not another comment)."""
        return self.parent_id.startswith("t3_")
