"""Unit tests for github templates module."""

from .templates import (
    ISSUE_TEMPLATE,
    VALUABLE_UPDATE_TEMPLATE,
    NOT_VALUABLE_TEMPLATE,
    CHANGELOG_TEMPLATE,
)


def describe_ISSUE_TEMPLATE():
    """Tests for ISSUE_TEMPLATE."""

    def it_contains_required_placeholders():
        """Should contain all required format placeholders."""
        assert "{subreddit}" in ISSUE_TEMPLATE
        assert "{author}" in ISSUE_TEMPLATE
        assert "{title}" in ISSUE_TEMPLATE
        assert "{url}" in ISSUE_TEMPLATE
        assert "{score}" in ISSUE_TEMPLATE
        assert "{comments}" in ISSUE_TEMPLATE
        assert "{created}" in ISSUE_TEMPLATE
        assert "{content}" in ISSUE_TEMPLATE

    def it_formats_correctly():
        """Should format with provided values."""
        result = ISSUE_TEMPLATE.format(
            subreddit="python",
            author="testuser",
            title="Test Title",
            url="https://reddit.com/r/python/...",
            score=100,
            comments=25,
            created="2024-01-15T12:00:00",
            content="Post content here",
        )

        assert "r/python" in result
        assert "u/testuser" in result
        assert "Test Title" in result
        assert "100" in result
        assert "25" in result
        assert "Post content here" in result


def describe_VALUABLE_UPDATE_TEMPLATE():
    """Tests for VALUABLE_UPDATE_TEMPLATE."""

    def it_contains_required_placeholders():
        """Should contain all required format placeholders."""
        assert "{summary}" in VALUABLE_UPDATE_TEMPLATE
        assert "{insights}" in VALUABLE_UPDATE_TEMPLATE
        assert "{research_plan}" in VALUABLE_UPDATE_TEMPLATE
        assert "{timestamp}" in VALUABLE_UPDATE_TEMPLATE

    def it_formats_correctly():
        """Should format with provided values."""
        result = VALUABLE_UPDATE_TEMPLATE.format(
            summary="This is a valuable post about X.",
            insights="- Insight 1\n- Insight 2",
            research_plan="Investigate X further",
            timestamp="2024-01-15T12:00:00",
        )

        assert "Valuable Post" in result
        assert "This is a valuable post about X." in result
        assert "Insight 1" in result
        assert "Investigate X further" in result


def describe_NOT_VALUABLE_TEMPLATE():
    """Tests for NOT_VALUABLE_TEMPLATE."""

    def it_contains_required_placeholders():
        """Should contain all required format placeholders."""
        assert "{reason}" in NOT_VALUABLE_TEMPLATE
        assert "{timestamp}" in NOT_VALUABLE_TEMPLATE

    def it_formats_correctly():
        """Should format with provided values."""
        result = NOT_VALUABLE_TEMPLATE.format(
            reason="Low-effort meme post",
            timestamp="2024-01-15T12:00:00",
        )

        assert "Not Valuable" in result
        assert "Low-effort meme post" in result


def describe_CHANGELOG_TEMPLATE():
    """Tests for CHANGELOG_TEMPLATE."""

    def it_contains_required_placeholders():
        """Should contain all required format placeholders."""
        assert "{comment_url}" in CHANGELOG_TEMPLATE
        assert "{summary}" in CHANGELOG_TEMPLATE
        assert "{changes}" in CHANGELOG_TEMPLATE
        assert "{timestamp}" in CHANGELOG_TEMPLATE

    def it_formats_correctly():
        """Should format with provided values."""
        result = CHANGELOG_TEMPLATE.format(
            comment_url="https://reddit.com/r/python/.../comment123",
            summary="Added new insight from comment",
            changes="- Added section on performance\n- Updated research plan",
            timestamp="2024-01-15T12:00:00",
        )

        assert "Changelog" in result
        assert "comment123" in result
        assert "Added new insight" in result
        assert "performance" in result
