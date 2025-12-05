"""Unit tests for reddit models module."""

from datetime import datetime

from .models import RedditComment, RedditPost


def describe_RedditPost():
    """Tests for RedditPost dataclass."""

    def it_creates_with_all_fields():
        """Should create a post with all required fields."""
        post = RedditPost(
            id="abc123",
            subreddit="python",
            title="Test Post",
            author="testuser",
            url="https://reddit.com/r/python/comments/abc123",
            selftext="This is the post content.",
            created_utc=datetime(2024, 1, 15, 12, 0, 0),
            score=100,
            num_comments=25,
            permalink="/r/python/comments/abc123/test_post/",
        )

        assert post.id == "abc123"
        assert post.subreddit == "python"
        assert post.title == "Test Post"
        assert post.author == "testuser"
        assert post.score == 100
        assert post.num_comments == 25

    def describe_full_url():
        """Tests for full_url property."""

        def it_returns_full_reddit_url():
            """Should return the full Reddit URL."""
            post = RedditPost(
                id="abc123",
                subreddit="python",
                title="Test",
                author="user",
                url="https://example.com",
                selftext="",
                created_utc=datetime.now(),
                score=0,
                num_comments=0,
                permalink="/r/python/comments/abc123/test/",
            )

            assert post.full_url == "https://reddit.com/r/python/comments/abc123/test/"

    def describe_is_self_post():
        """Tests for is_self_post property."""

        def it_returns_true_for_self_posts():
            """Should return True for self/text posts."""
            post = RedditPost(
                id="abc123",
                subreddit="python",
                title="Test",
                author="user",
                url="https://www.reddit.com/r/python/comments/abc123/test/",
                selftext="Content here",
                created_utc=datetime.now(),
                score=0,
                num_comments=0,
                permalink="/r/python/comments/abc123/test/",
            )

            assert post.is_self_post is True

        def it_returns_false_for_link_posts():
            """Should return False for link posts."""
            post = RedditPost(
                id="abc123",
                subreddit="python",
                title="Test",
                author="user",
                url="https://example.com/article",
                selftext="",
                created_utc=datetime.now(),
                score=0,
                num_comments=0,
                permalink="/r/python/comments/abc123/test/",
            )

            assert post.is_self_post is False


def describe_RedditComment():
    """Tests for RedditComment dataclass."""

    def it_creates_with_all_fields():
        """Should create a comment with all required fields."""
        comment = RedditComment(
            id="xyz789",
            post_id="abc123",
            subreddit="python",
            author="commenter",
            body="This is a comment.",
            created_utc=datetime(2024, 1, 15, 13, 0, 0),
            score=50,
            parent_id="t3_abc123",
            permalink="/r/python/comments/abc123/test/xyz789/",
        )

        assert comment.id == "xyz789"
        assert comment.post_id == "abc123"
        assert comment.body == "This is a comment."
        assert comment.score == 50

    def describe_full_url():
        """Tests for full_url property."""

        def it_returns_full_reddit_url():
            """Should return the full Reddit URL for the comment."""
            comment = RedditComment(
                id="xyz789",
                post_id="abc123",
                subreddit="python",
                author="user",
                body="Comment",
                created_utc=datetime.now(),
                score=0,
                parent_id="t3_abc123",
                permalink="/r/python/comments/abc123/test/xyz789/",
            )

            assert comment.full_url == "https://reddit.com/r/python/comments/abc123/test/xyz789/"

    def describe_is_top_level():
        """Tests for is_top_level property."""

        def it_returns_true_for_top_level_comments():
            """Should return True for comments replying to the post."""
            comment = RedditComment(
                id="xyz789",
                post_id="abc123",
                subreddit="python",
                author="user",
                body="Top level",
                created_utc=datetime.now(),
                score=0,
                parent_id="t3_abc123",  # t3_ prefix = post
                permalink="/r/python/comments/abc123/test/xyz789/",
            )

            assert comment.is_top_level is True

        def it_returns_false_for_reply_comments():
            """Should return False for comments replying to other comments."""
            comment = RedditComment(
                id="xyz789",
                post_id="abc123",
                subreddit="python",
                author="user",
                body="Reply",
                created_utc=datetime.now(),
                score=0,
                parent_id="t1_def456",  # t1_ prefix = comment
                permalink="/r/python/comments/abc123/test/xyz789/",
            )

            assert comment.is_top_level is False
