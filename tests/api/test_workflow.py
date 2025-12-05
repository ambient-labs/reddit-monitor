"""Integration tests for complete workflows."""

import pytest
from unittest.mock import AsyncMock, patch
from datetime import datetime

from reddit_monitor import (
    MonitorEngine,
    MonitorConfig,
    SubredditConfig,
    RedditPost,
    RedditComment,
    StateManager,
    load_criteria,
)
from reddit_monitor.config.loader import PollingConfig
from reddit_monitor.core.events import EvaluationResult, CommentBatchResult


def describe_post_to_issue_workflow():
    """Integration tests for the complete post-to-issue workflow."""

    async def it_creates_issue_evaluates_and_updates(
        temp_dir,
        sample_criteria_dir,
        mock_reddit_client,
        mock_github_client,
        mock_evaluator,
    ):
        """Should complete the full workflow: create issue -> evaluate -> update."""
        config = MonitorConfig(
            subreddits=[
                SubredditConfig(
                    name="python",
                    criteria_file="python.md",
                    github_labels=["python", "test"],
                )
            ],
            default_labels=["auto"],
            state_file=temp_dir / "state.json",
        )

        post = RedditPost(
            id="workflow_test",
            subreddit="python",
            title="Complete Workflow Test",
            author="tester",
            url="https://reddit.com/...",
            selftext="Testing the complete workflow",
            created_utc=datetime.now(),
            score=200,
            num_comments=50,
            permalink="/r/python/comments/workflow_test/",
        )

        async def mock_get_posts(subreddit, limit):
            yield post

        mock_reddit_client.get_new_posts = mock_get_posts
        mock_github_client.create_issue.return_value = 100

        state = StateManager(temp_dir / "state.json")

        engine = MonitorEngine(
            config=config,
            criteria_dir=sample_criteria_dir,
            reddit_client=mock_reddit_client,
            github_client=mock_github_client,
            evaluator=mock_evaluator,
            state=state,
        )

        await engine.run_once()

        # Verify complete workflow
        # 1. Issue created with correct labels
        mock_github_client.create_issue.assert_called_once()
        call_args = mock_github_client.create_issue.call_args
        assert call_args[0][0] == post
        assert "python" in call_args[0][1]
        assert "auto" in call_args[0][1]

        # 2. Post evaluated with criteria
        mock_evaluator.evaluate_post.assert_called_once()

        # 3. Issue updated (valuable post)
        mock_github_client.update_issue_valuable.assert_called_once()
        update_args = mock_github_client.update_issue_valuable.call_args
        # First positional arg is issue_number
        assert update_args[0][0] == 100

        # 4. State updated
        assert state.is_post_processed("python", "workflow_test")
        mapping = state.get_issue_for_post("workflow_test")
        assert mapping is not None
        assert mapping.issue_number == 100
        assert mapping.is_open is True


def describe_comment_update_workflow():
    """Integration tests for comment processing workflow."""

    async def it_processes_comments_and_updates_issue(
        temp_dir,
        sample_criteria_dir,
        sample_post,
        sample_comments,
        mock_reddit_client,
        mock_github_client,
        mock_evaluator,
    ):
        """Should process new comments and update issue if needed."""
        config = MonitorConfig(
            subreddits=[
                SubredditConfig(
                    name="python",
                    criteria_file="python.md",
                )
            ],
            state_file=temp_dir / "state.json",
        )

        state = StateManager(temp_dir / "state.json")

        # Pre-register the post and issue
        state.mark_post_processed("python", sample_post.id)
        state.register_issue(sample_post.id, 42, "python", is_open=True)
        state.update_issue_mapping(
            sample_post.id, current_summary="Original summary"
        )

        # Setup mocks
        async def mock_get_comments(post_id, depth):
            for comment in sample_comments:
                yield comment

        mock_reddit_client.get_post = AsyncMock(return_value=sample_post)
        mock_reddit_client.get_post_comments = mock_get_comments

        # Evaluator says update is needed
        mock_evaluator.evaluate_comments_batch = AsyncMock(
            return_value=CommentBatchResult(
                should_update=True,
                summary="Found new benchmarking insights",
                changes="Added performance comparison section",
                triggering_comment_url="https://reddit.com/.../comment1",
            )
        )

        engine = MonitorEngine(
            config=config,
            criteria_dir=sample_criteria_dir,
            reddit_client=mock_reddit_client,
            github_client=mock_github_client,
            evaluator=mock_evaluator,
            state=state,
        )

        # Process pending comments
        await engine._process_all_pending_comments()

        # Verify changelog was added
        mock_github_client.add_changelog_update.assert_called_once()

        # Verify comments were marked as processed
        for comment in sample_comments:
            assert state.is_comment_processed("python", comment.id)


def describe_multiple_subreddits():
    """Integration tests for monitoring multiple subreddits."""

    async def it_processes_posts_from_multiple_subreddits(
        temp_dir,
        sample_criteria_dir,
        mock_reddit_client,
        mock_github_client,
        mock_evaluator,
    ):
        """Should process posts from all enabled subreddits."""
        config = MonitorConfig(
            subreddits=[
                SubredditConfig(
                    name="python",
                    criteria_file="python.md",
                    enabled=True,
                ),
                SubredditConfig(
                    name="rust",
                    criteria_file="rust.md",
                    enabled=True,
                ),
                SubredditConfig(
                    name="golang",
                    criteria_file="python.md",  # Reuse python criteria
                    enabled=False,  # Disabled
                ),
            ],
            state_file=temp_dir / "state.json",
        )

        python_post = RedditPost(
            id="py_post",
            subreddit="python",
            title="Python Post",
            author="pydev",
            url="https://reddit.com/...",
            selftext="Python content",
            created_utc=datetime.now(),
            score=100,
            num_comments=10,
            permalink="/r/python/...",
        )

        rust_post = RedditPost(
            id="rs_post",
            subreddit="rust",
            title="Rust Post",
            author="rustdev",
            url="https://reddit.com/...",
            selftext="Rust content",
            created_utc=datetime.now(),
            score=100,
            num_comments=10,
            permalink="/r/rust/...",
        )

        golang_post = RedditPost(
            id="go_post",
            subreddit="golang",
            title="Go Post",
            author="godev",
            url="https://reddit.com/...",
            selftext="Go content",
            created_utc=datetime.now(),
            score=100,
            num_comments=10,
            permalink="/r/golang/...",
        )

        async def mock_get_posts(subreddit, limit):
            if subreddit == "python":
                yield python_post
            elif subreddit == "rust":
                yield rust_post
            elif subreddit == "golang":
                yield golang_post

        mock_reddit_client.get_new_posts = mock_get_posts

        state = StateManager(temp_dir / "state.json")

        engine = MonitorEngine(
            config=config,
            criteria_dir=sample_criteria_dir,
            reddit_client=mock_reddit_client,
            github_client=mock_github_client,
            evaluator=mock_evaluator,
            state=state,
        )

        await engine.run_once()

        # Python and Rust posts should be processed
        assert state.is_post_processed("python", "py_post")
        assert state.is_post_processed("rust", "rs_post")

        # Golang post should NOT be processed (subreddit disabled)
        assert not state.is_post_processed("golang", "go_post")

        # Should have created 2 issues
        assert mock_github_client.create_issue.call_count == 2
