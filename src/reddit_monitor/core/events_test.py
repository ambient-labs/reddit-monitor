"""Unit tests for events module."""

from datetime import datetime

from .events import Event, EventType, EvaluationResult, CommentBatchResult


def describe_EventType():
    """Tests for EventType enum."""

    def it_has_expected_event_types():
        """Should have all expected event types."""
        assert EventType.NEW_POST
        assert EventType.NEW_COMMENT
        assert EventType.POST_EVALUATED
        assert EventType.COMMENT_BATCH_READY
        assert EventType.ISSUE_CREATED
        assert EventType.ISSUE_UPDATED
        assert EventType.ISSUE_CLOSED
        assert EventType.ERROR


def describe_EvaluationResult():
    """Tests for EvaluationResult dataclass."""

    def it_creates_valuable_result():
        """Should create a valuable evaluation result."""
        result = EvaluationResult(
            is_valuable=True,
            score=0.85,
            summary="Great technical post",
            insights=["Insight 1", "Insight 2"],
            research_plan="Investigate further",
            raw_response='{"is_valuable": true}',
        )

        assert result.is_valuable is True
        assert result.score == 0.85
        assert len(result.insights) == 2
        assert result.research_plan is not None
        assert result.close_reason is None

    def it_creates_not_valuable_result():
        """Should create a not-valuable evaluation result."""
        result = EvaluationResult(
            is_valuable=False,
            score=0.3,
            summary="Low quality post",
            close_reason="Meme content",
            raw_response='{"is_valuable": false}',
        )

        assert result.is_valuable is False
        assert result.score == 0.3
        assert result.close_reason == "Meme content"
        assert result.research_plan is None
        assert result.insights == []

    def it_has_default_empty_lists():
        """Should have empty lists by default."""
        result = EvaluationResult(
            is_valuable=False,
            score=0.0,
            summary="Test",
        )

        assert result.insights == []
        assert result.raw_response == ""


def describe_CommentBatchResult():
    """Tests for CommentBatchResult dataclass."""

    def it_creates_update_needed_result():
        """Should create result indicating update is needed."""
        result = CommentBatchResult(
            should_update=True,
            summary="New insights from comments",
            changes="Added performance section",
            triggering_comment_url="https://reddit.com/...",
        )

        assert result.should_update is True
        assert "insights" in result.summary
        assert result.triggering_comment_url is not None

    def it_creates_no_update_result():
        """Should create result indicating no update needed."""
        result = CommentBatchResult(
            should_update=False,
            summary="No significant new information",
            changes="",
        )

        assert result.should_update is False
        assert result.triggering_comment_url is None


def describe_Event():
    """Tests for Event dataclass."""

    def it_creates_event_with_all_fields():
        """Should create event with all fields."""
        event = Event(
            type=EventType.NEW_POST,
            timestamp=datetime(2024, 1, 15, 12, 0, 0),
            payload={"post_id": "abc123"},
            metadata={"subreddit": "python"},
        )

        assert event.type == EventType.NEW_POST
        assert event.payload == {"post_id": "abc123"}
        assert event.metadata["subreddit"] == "python"

    def it_has_default_empty_metadata():
        """Should have empty metadata by default."""
        event = Event(
            type=EventType.ERROR,
            timestamp=datetime.now(),
            payload=Exception("test"),
        )

        assert event.metadata == {}

    def describe_new_post_factory():
        """Tests for new_post class method."""

        def it_creates_new_post_event():
            """Should create a NEW_POST event."""
            post = {"id": "abc123", "title": "Test"}
            event = Event.new_post(post, "python")

            assert event.type == EventType.NEW_POST
            assert event.payload == post
            assert event.metadata["subreddit"] == "python"
            assert isinstance(event.timestamp, datetime)

    def describe_error_factory():
        """Tests for error class method."""

        def it_creates_error_event():
            """Should create an ERROR event."""
            error = ValueError("Something went wrong")
            event = Event.error(error, "poll_posts", subreddit="python")

            assert event.type == EventType.ERROR
            assert event.payload == error
            assert event.metadata["operation"] == "poll_posts"
            assert event.metadata["subreddit"] == "python"
