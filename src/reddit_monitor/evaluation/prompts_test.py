"""Unit tests for prompts module."""

from .prompts import POST_EVALUATION_PROMPT, COMMENT_BATCH_PROMPT


def describe_POST_EVALUATION_PROMPT():
    """Tests for POST_EVALUATION_PROMPT."""

    def it_contains_required_placeholders():
        """Should contain all required format placeholders."""
        assert "{criteria}" in POST_EVALUATION_PROMPT
        assert "{subreddit}" in POST_EVALUATION_PROMPT
        assert "{title}" in POST_EVALUATION_PROMPT
        assert "{author}" in POST_EVALUATION_PROMPT
        assert "{score}" in POST_EVALUATION_PROMPT
        assert "{num_comments}" in POST_EVALUATION_PROMPT
        assert "{url}" in POST_EVALUATION_PROMPT
        assert "{content}" in POST_EVALUATION_PROMPT

    def it_formats_correctly():
        """Should format with provided values."""
        result = POST_EVALUATION_PROMPT.format(
            criteria="# Test Criteria\n- Value indicator",
            subreddit="python",
            title="Test Title",
            author="testuser",
            score=100,
            num_comments=25,
            url="https://reddit.com/...",
            content="Post content here",
        )

        assert "r/python" in result
        assert "Test Title" in result
        assert "testuser" in result
        assert "100" in result
        assert "Post content here" in result
        assert "Test Criteria" in result

    def it_requests_json_response():
        """Should instruct Claude to respond with JSON."""
        assert "json" in POST_EVALUATION_PROMPT.lower()
        assert "is_valuable" in POST_EVALUATION_PROMPT
        assert "score" in POST_EVALUATION_PROMPT
        assert "summary" in POST_EVALUATION_PROMPT

    def it_specifies_output_fields():
        """Should specify all expected output fields."""
        assert "insights" in POST_EVALUATION_PROMPT
        assert "research_plan" in POST_EVALUATION_PROMPT
        assert "close_reason" in POST_EVALUATION_PROMPT


def describe_COMMENT_BATCH_PROMPT():
    """Tests for COMMENT_BATCH_PROMPT."""

    def it_contains_required_placeholders():
        """Should contain all required format placeholders."""
        assert "{title}" in COMMENT_BATCH_PROMPT
        assert "{author}" in COMMENT_BATCH_PROMPT
        assert "{url}" in COMMENT_BATCH_PROMPT
        assert "{content}" in COMMENT_BATCH_PROMPT
        assert "{current_summary}" in COMMENT_BATCH_PROMPT
        assert "{criteria}" in COMMENT_BATCH_PROMPT
        assert "{comments}" in COMMENT_BATCH_PROMPT

    def it_formats_correctly():
        """Should format with provided values."""
        result = COMMENT_BATCH_PROMPT.format(
            title="Test Title",
            author="testuser",
            url="https://reddit.com/...",
            content="Original post content",
            current_summary="Current summary of the post",
            criteria="# Criteria",
            comments="Comment 1\n\nComment 2",
        )

        assert "Test Title" in result
        assert "Original post content" in result
        assert "Current summary" in result
        assert "Comment 1" in result

    def it_requests_json_response():
        """Should instruct Claude to respond with JSON."""
        assert "json" in COMMENT_BATCH_PROMPT.lower()
        assert "should_update" in COMMENT_BATCH_PROMPT
        assert "summary" in COMMENT_BATCH_PROMPT
        assert "changes" in COMMENT_BATCH_PROMPT
