"""Unit tests for evaluator module."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from .evaluator import ClaudeEvaluator
from ..core.events import EvaluationResult, CommentBatchResult
from ..reddit.models import RedditPost, RedditComment
from ..config.settings import ClaudeSettings


@pytest.fixture
def mock_settings():
    """Create mock Claude settings."""
    with patch.dict("os.environ", {}):
        return ClaudeSettings()


@pytest.fixture
def sample_post():
    """Create a sample RedditPost."""
    return RedditPost(
        id="abc123",
        subreddit="python",
        title="Test Post",
        author="testuser",
        url="https://reddit.com/r/python/comments/abc123",
        selftext="This is the post content.",
        created_utc=datetime(2024, 1, 15, 12, 0, 0),
        score=100,
        num_comments=25,
        permalink="/r/python/comments/abc123/test/",
    )


@pytest.fixture
def sample_comments():
    """Create sample RedditComments."""
    return [
        RedditComment(
            id="comment1",
            post_id="abc123",
            subreddit="python",
            author="commenter1",
            body="Great post!",
            created_utc=datetime(2024, 1, 15, 13, 0, 0),
            score=10,
            parent_id="t3_abc123",
            permalink="/r/python/comments/abc123/test/comment1/",
        ),
        RedditComment(
            id="comment2",
            post_id="abc123",
            subreddit="python",
            author="commenter2",
            body="I disagree because...",
            created_utc=datetime(2024, 1, 15, 14, 0, 0),
            score=5,
            parent_id="t3_abc123",
            permalink="/r/python/comments/abc123/test/comment2/",
        ),
    ]


def describe_ClaudeEvaluator():
    """Tests for ClaudeEvaluator."""

    def describe_init():
        """Tests for initialization."""

        def it_creates_with_settings(mock_settings):
            """Should create evaluator with settings."""
            evaluator = ClaudeEvaluator(mock_settings)

            assert evaluator.settings == mock_settings
            assert evaluator.options.max_turns == 1

    def describe_parse_post_evaluation():
        """Tests for _parse_post_evaluation method."""

        def it_parses_valid_json_response(mock_settings):
            """Should parse valid JSON response."""
            evaluator = ClaudeEvaluator(mock_settings)

            response = '''
            {
                "is_valuable": true,
                "score": 0.85,
                "summary": "Great technical post",
                "insights": ["Insight 1", "Insight 2"],
                "research_plan": "Look into X",
                "close_reason": null
            }
            '''

            result = evaluator._parse_post_evaluation(response)

            assert isinstance(result, EvaluationResult)
            assert result.is_valuable is True
            assert result.score == 0.85
            assert result.summary == "Great technical post"
            assert len(result.insights) == 2
            assert result.research_plan == "Look into X"

        def it_extracts_json_from_markdown(mock_settings):
            """Should extract JSON even when wrapped in markdown."""
            evaluator = ClaudeEvaluator(mock_settings)

            response = '''
            Here is my evaluation:

            ```json
            {
                "is_valuable": false,
                "score": 0.3,
                "summary": "Low quality",
                "close_reason": "Meme post"
            }
            ```
            '''

            result = evaluator._parse_post_evaluation(response)

            assert result.is_valuable is False
            assert result.score == 0.3
            assert result.close_reason == "Meme post"

        def it_handles_invalid_json_gracefully(mock_settings):
            """Should return error result for invalid JSON."""
            evaluator = ClaudeEvaluator(mock_settings)

            response = "This is not valid JSON at all"

            result = evaluator._parse_post_evaluation(response)

            assert result.is_valuable is False
            assert result.score == 0.0
            assert "Failed to parse" in result.summary

        def it_handles_missing_fields(mock_settings):
            """Should use defaults for missing fields."""
            evaluator = ClaudeEvaluator(mock_settings)

            response = '{"is_valuable": true, "score": 0.8, "summary": "Good"}'

            result = evaluator._parse_post_evaluation(response)

            assert result.is_valuable is True
            assert result.insights == []
            assert result.research_plan is None

    def describe_parse_comment_batch():
        """Tests for _parse_comment_batch method."""

        def it_parses_valid_response(mock_settings, sample_comments):
            """Should parse valid comment batch response."""
            evaluator = ClaudeEvaluator(mock_settings)

            response = '''
            {
                "should_update": true,
                "summary": "New insights found",
                "changes": "Add section on performance",
                "triggering_comment_id": "comment1"
            }
            '''

            result = evaluator._parse_comment_batch(response, sample_comments)

            assert isinstance(result, CommentBatchResult)
            assert result.should_update is True
            assert "insights" in result.summary
            assert result.triggering_comment_url is not None
            assert "comment1" in result.triggering_comment_url

        def it_handles_no_update_needed(mock_settings, sample_comments):
            """Should handle case where no update needed."""
            evaluator = ClaudeEvaluator(mock_settings)

            response = '''
            {
                "should_update": false,
                "summary": "No new information",
                "changes": ""
            }
            '''

            result = evaluator._parse_comment_batch(response, sample_comments)

            assert result.should_update is False
            assert result.triggering_comment_url is None

        def it_handles_invalid_json_gracefully(mock_settings, sample_comments):
            """Should return no-update result for invalid JSON."""
            evaluator = ClaudeEvaluator(mock_settings)

            response = "Invalid response"

            result = evaluator._parse_comment_batch(response, sample_comments)

            assert result.should_update is False

    def describe_evaluate_post():
        """Tests for evaluate_post method."""

        async def it_queries_claude_and_parses_response(mock_settings, sample_post):
            """Should query Claude and parse the response."""
            evaluator = ClaudeEvaluator(mock_settings)

            mock_response = '{"is_valuable": true, "score": 0.9, "summary": "Great"}'

            with patch.object(
                evaluator, "_query_claude", new_callable=AsyncMock
            ) as mock_query:
                mock_query.return_value = mock_response

                result = await evaluator.evaluate_post(sample_post, "# Test Criteria")

                mock_query.assert_called_once()
                assert result.is_valuable is True
                assert result.score == 0.9

        async def it_includes_criteria_in_prompt(mock_settings, sample_post):
            """Should include criteria in the prompt."""
            evaluator = ClaudeEvaluator(mock_settings)

            criteria = "# Custom Criteria\n- Must be technical"

            with patch.object(
                evaluator, "_query_claude", new_callable=AsyncMock
            ) as mock_query:
                mock_query.return_value = '{"is_valuable": false, "score": 0.1, "summary": "No"}'

                await evaluator.evaluate_post(sample_post, criteria)

                # Check that the prompt includes the criteria
                call_args = mock_query.call_args[0][0]
                assert "Custom Criteria" in call_args
                assert "Must be technical" in call_args

    def describe_evaluate_comments_batch():
        """Tests for evaluate_comments_batch method."""

        async def it_queries_claude_with_comments(
            mock_settings, sample_post, sample_comments
        ):
            """Should query Claude with formatted comments."""
            evaluator = ClaudeEvaluator(mock_settings)

            with patch.object(
                evaluator, "_query_claude", new_callable=AsyncMock
            ) as mock_query:
                mock_query.return_value = (
                    '{"should_update": false, "summary": "No update", "changes": ""}'
                )

                await evaluator.evaluate_comments_batch(
                    sample_post,
                    sample_comments,
                    "# Criteria",
                    "Current summary",
                )

                # Check that comments are included in prompt
                call_args = mock_query.call_args[0][0]
                assert "commenter1" in call_args
                assert "Great post!" in call_args
                assert "commenter2" in call_args
