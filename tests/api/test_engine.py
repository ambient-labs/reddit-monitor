"""Integration tests for the MonitorEngine."""

import pytest
from unittest.mock import AsyncMock, patch
from pathlib import Path

from reddit_monitor import MonitorEngine, EventType
from reddit_monitor.core.events import EvaluationResult


def describe_MonitorEngine():
    """Integration tests for MonitorEngine."""

    def describe_from_config():
        """Tests for from_config factory method."""

        def it_creates_engine_from_config(
            sample_config, sample_criteria_dir, mock_env_vars
        ):
            """Should create engine with all components from config."""
            with patch("reddit_monitor.core.engine.RedditClient"):
                with patch("reddit_monitor.core.engine.GitHubIssueManager"):
                    with patch("reddit_monitor.core.engine.ClaudeEvaluator"):
                        engine = MonitorEngine.from_config(
                            sample_config, sample_criteria_dir
                        )

                        assert engine.config == sample_config
                        assert engine.criteria_dir == sample_criteria_dir

    def describe_event_handlers():
        """Tests for event handler registration."""

        def it_registers_and_calls_handlers(
            sample_config,
            sample_criteria_dir,
            mock_reddit_client,
            mock_github_client,
            mock_evaluator,
            state_manager,
        ):
            """Should register and call event handlers."""
            engine = MonitorEngine(
                config=sample_config,
                criteria_dir=sample_criteria_dir,
                reddit_client=mock_reddit_client,
                github_client=mock_github_client,
                evaluator=mock_evaluator,
                state=state_manager,
            )

            handler_called = []

            async def test_handler(event):
                handler_called.append(event)

            engine.on_event(EventType.NEW_POST, test_handler)

            # Emit an event
            import anyio
            from reddit_monitor.core.events import Event
            from datetime import datetime

            async def run_test():
                await engine.emit_event(
                    Event(
                        type=EventType.NEW_POST,
                        timestamp=datetime.now(),
                        payload={"test": True},
                    )
                )

            anyio.run(run_test)

            assert len(handler_called) == 1
            assert handler_called[0].type == EventType.NEW_POST

    def describe_run_once():
        """Tests for run_once method."""

        async def it_processes_new_posts(
            sample_config,
            sample_criteria_dir,
            sample_post,
            mock_reddit_client,
            mock_github_client,
            mock_evaluator,
            state_manager,
        ):
            """Should process new posts in a single cycle."""
            # Setup mock to return sample post
            async def mock_get_posts(subreddit, limit):
                if subreddit == "python":
                    yield sample_post

            mock_reddit_client.get_new_posts = mock_get_posts

            engine = MonitorEngine(
                config=sample_config,
                criteria_dir=sample_criteria_dir,
                reddit_client=mock_reddit_client,
                github_client=mock_github_client,
                evaluator=mock_evaluator,
                state=state_manager,
            )

            await engine.run_once()

            # Verify issue was created
            mock_github_client.create_issue.assert_called_once()

            # Verify evaluation was performed
            mock_evaluator.evaluate_post.assert_called_once()

            # Verify post was marked as processed
            assert state_manager.is_post_processed("python", sample_post.id)

        async def it_skips_already_processed_posts(
            sample_config,
            sample_criteria_dir,
            sample_post,
            mock_reddit_client,
            mock_github_client,
            mock_evaluator,
            state_manager,
        ):
            """Should skip posts that have already been processed."""
            # Mark post as already processed
            state_manager.mark_post_processed("python", sample_post.id)

            async def mock_get_posts(subreddit, limit):
                if subreddit == "python":
                    yield sample_post

            mock_reddit_client.get_new_posts = mock_get_posts

            engine = MonitorEngine(
                config=sample_config,
                criteria_dir=sample_criteria_dir,
                reddit_client=mock_reddit_client,
                github_client=mock_github_client,
                evaluator=mock_evaluator,
                state=state_manager,
            )

            await engine.run_once()

            # Should not create issue for already processed post
            mock_github_client.create_issue.assert_not_called()

        async def it_handles_valuable_posts_correctly(
            sample_config,
            sample_criteria_dir,
            sample_post,
            mock_reddit_client,
            mock_github_client,
            mock_evaluator,
            state_manager,
        ):
            """Should update issue with evaluation for valuable posts."""
            async def mock_get_posts(subreddit, limit):
                if subreddit == "python":
                    yield sample_post

            mock_reddit_client.get_new_posts = mock_get_posts

            # Evaluator returns valuable result (default in fixture)
            engine = MonitorEngine(
                config=sample_config,
                criteria_dir=sample_criteria_dir,
                reddit_client=mock_reddit_client,
                github_client=mock_github_client,
                evaluator=mock_evaluator,
                state=state_manager,
            )

            await engine.run_once()

            # Should call update_issue_valuable
            mock_github_client.update_issue_valuable.assert_called_once()
            mock_github_client.close_issue_not_valuable.assert_not_called()

        async def it_handles_not_valuable_posts_correctly(
            sample_config,
            sample_criteria_dir,
            sample_post,
            mock_reddit_client,
            mock_github_client,
            mock_evaluator,
            state_manager,
        ):
            """Should close issue for not valuable posts."""
            async def mock_get_posts(subreddit, limit):
                if subreddit == "python":
                    yield sample_post

            mock_reddit_client.get_new_posts = mock_get_posts

            # Override evaluator to return not valuable
            mock_evaluator.evaluate_post = AsyncMock(
                return_value=EvaluationResult(
                    is_valuable=False,
                    score=0.3,
                    summary="Low quality",
                    close_reason="Meme post",
                )
            )

            engine = MonitorEngine(
                config=sample_config,
                criteria_dir=sample_criteria_dir,
                reddit_client=mock_reddit_client,
                github_client=mock_github_client,
                evaluator=mock_evaluator,
                state=state_manager,
            )

            await engine.run_once()

            # Should call close_issue_not_valuable
            mock_github_client.close_issue_not_valuable.assert_called_once()
            mock_github_client.update_issue_valuable.assert_not_called()

    def describe_state_persistence():
        """Tests for state persistence."""

        async def it_persists_state_after_run_once(
            sample_config,
            sample_criteria_dir,
            sample_post,
            mock_reddit_client,
            mock_github_client,
            mock_evaluator,
            state_manager,
            temp_dir,
        ):
            """Should save state after run_once completes."""
            async def mock_get_posts(subreddit, limit):
                if subreddit == "python":
                    yield sample_post

            mock_reddit_client.get_new_posts = mock_get_posts

            engine = MonitorEngine(
                config=sample_config,
                criteria_dir=sample_criteria_dir,
                reddit_client=mock_reddit_client,
                github_client=mock_github_client,
                evaluator=mock_evaluator,
                state=state_manager,
            )

            await engine.run_once()

            # Verify state file exists
            assert state_manager.state_file.exists()

            # Load a new state manager and verify data persisted
            from reddit_monitor import StateManager

            new_manager = StateManager(state_manager.state_file)
            assert new_manager.is_post_processed("python", sample_post.id)
            assert new_manager.get_issue_for_post(sample_post.id) is not None
