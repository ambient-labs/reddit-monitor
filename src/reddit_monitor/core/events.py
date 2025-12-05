"""Event types for the monitoring system."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from typing import Any


class EventType(Enum):
    """Types of events that can occur during monitoring."""

    NEW_POST = auto()
    NEW_COMMENT = auto()
    POST_EVALUATED = auto()
    COMMENT_BATCH_READY = auto()
    ISSUE_CREATED = auto()
    ISSUE_UPDATED = auto()
    ISSUE_CLOSED = auto()
    ERROR = auto()


@dataclass
class EvaluationResult:
    """Result of Claude's evaluation of a post or comments."""

    is_valuable: bool
    score: float  # 0.0 - 1.0
    summary: str
    insights: list[str] = field(default_factory=list)
    research_plan: str | None = None
    close_reason: str | None = None
    raw_response: str = ""


@dataclass
class CommentBatchResult:
    """Result of evaluating a batch of comments."""

    should_update: bool
    summary: str
    changes: str
    triggering_comment_url: str | None = None


@dataclass
class Event:
    """An event in the monitoring system."""

    type: EventType
    timestamp: datetime
    payload: Any  # RedditPost | RedditComment | EvaluationResult | Exception
    metadata: dict = field(default_factory=dict)

    @classmethod
    def new_post(cls, post: Any, subreddit: str) -> "Event":
        """Create a new post event."""
        return cls(
            type=EventType.NEW_POST,
            timestamp=datetime.now(),
            payload=post,
            metadata={"subreddit": subreddit},
        )

    @classmethod
    def error(cls, error: Exception, operation: str, **extra_metadata) -> "Event":
        """Create an error event."""
        return cls(
            type=EventType.ERROR,
            timestamp=datetime.now(),
            payload=error,
            metadata={"operation": operation, **extra_metadata},
        )
