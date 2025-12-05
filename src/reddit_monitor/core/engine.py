"""Main monitoring engine that orchestrates all components."""

import contextlib
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path

import anyio
import structlog

from ..config.loader import MonitorConfig, SubredditConfig, load_criteria
from ..config.settings import ClaudeSettings, GitHubSettings
from ..evaluation.evaluator import ClaudeEvaluator
from ..github.client import GitHubIssueManager
from ..reddit.client import RedditClient
from ..reddit.models import RedditComment
from .events import Event, EventType
from .state import StateManager

log = structlog.get_logger()


class MonitorEngine:
    """Main orchestration engine for Reddit monitoring."""

    def __init__(
        self,
        config: MonitorConfig,
        criteria_dir: Path,
        reddit_client: RedditClient,
        github_client: GitHubIssueManager,
        evaluator: ClaudeEvaluator,
        state: StateManager,
    ):
        """Initialize the monitoring engine.

        Args:
            config: Monitor configuration
            criteria_dir: Directory containing criteria markdown files
            reddit_client: Reddit scraper client
            github_client: GitHub issue manager
            evaluator: Claude evaluator
            state: State manager for persistence
        """
        self.config = config
        self.criteria_dir = criteria_dir
        self.reddit = reddit_client
        self.github = github_client
        self.evaluator = evaluator
        self.state = state
        self._running = False
        self._event_handlers: dict[EventType, list[Callable[[Event], Awaitable[None]]]] = {}

    @classmethod
    def from_config(
        cls,
        config: MonitorConfig,
        criteria_dir: Path,
        github_settings: GitHubSettings | None = None,
        claude_settings: ClaudeSettings | None = None,
    ) -> "MonitorEngine":
        """Create a MonitorEngine from configuration.

        Args:
            config: Monitor configuration
            criteria_dir: Directory containing criteria files
            github_settings: GitHub API settings (loaded from env if None)
            claude_settings: Claude API settings (loaded from env if None)

        Returns:
            Configured MonitorEngine instance
        """
        github_settings = github_settings or GitHubSettings()
        claude_settings = claude_settings or ClaudeSettings()

        return cls(
            config=config,
            criteria_dir=criteria_dir,
            reddit_client=RedditClient(),
            github_client=GitHubIssueManager(github_settings),
            evaluator=ClaudeEvaluator(claude_settings),
            state=StateManager(config.state_file),
        )

    def on_event(
        self, event_type: EventType, handler: Callable[[Event], Awaitable[None]]
    ) -> None:
        """Register an event handler.

        Args:
            event_type: Type of event to handle
            handler: Async function to call when event occurs
        """
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)

    async def emit_event(self, event: Event) -> None:
        """Emit an event to registered handlers.

        Args:
            event: Event to emit
        """
        handlers = self._event_handlers.get(event.type, [])
        for handler in handlers:
            try:
                await handler(event)
            except Exception as e:
                log.error("Event handler failed", handler=handler.__name__, error=str(e))

    async def run(self) -> None:
        """Start the monitoring daemon."""
        self._running = True
        log.info("Starting monitor engine")

        async with self.reddit, anyio.create_task_group() as tg:
            # Start post polling for each enabled subreddit
            for sub_config in self.config.subreddits:
                if sub_config.enabled:
                    log.info("Starting poller for subreddit", subreddit=sub_config.name)
                    tg.start_soon(self._poll_subreddit_posts, sub_config)

            # Start comment batch processor
            tg.start_soon(self._process_comment_batches)

            # Start periodic state persistence
            tg.start_soon(self._persist_state_loop)

    async def run_once(self) -> None:
        """Run a single polling cycle (useful for testing)."""
        log.info("Running single poll cycle")

        async with self.reddit:
            for sub_config in self.config.subreddits:
                if sub_config.enabled:
                    await self._poll_subreddit_once(sub_config)

            # Process any pending comment batches
            await self._process_all_pending_comments()

        self.state.save()
        log.info("Single poll cycle complete")

    async def stop(self) -> None:
        """Stop the monitoring daemon gracefully."""
        log.info("Stopping monitor engine")
        self._running = False
        self.state.save()

    async def _poll_subreddit_posts(self, sub_config: SubredditConfig) -> None:
        """Continuously poll a subreddit for new posts."""
        while self._running:
            try:
                await self._poll_subreddit_once(sub_config)
            except Exception as e:
                log.error(
                    "Error polling subreddit",
                    subreddit=sub_config.name,
                    error=str(e),
                )
                await self.emit_event(
                    Event.error(e, "poll_posts", subreddit=sub_config.name)
                )

            await anyio.sleep(self.config.polling.posts)

    async def _poll_subreddit_once(self, sub_config: SubredditConfig) -> None:
        """Poll a subreddit once for new posts."""
        log.debug("Polling subreddit", subreddit=sub_config.name)

        async for post in self.reddit.get_new_posts(
            sub_config.name, limit=sub_config.post_limit
        ):
            if not self.state.is_post_processed(sub_config.name, post.id):
                log.info(
                    "Found new post",
                    subreddit=sub_config.name,
                    post_id=post.id,
                    title=post.title[:50],
                )

                # Fetch full post content if it's a self post
                if not post.selftext:
                    with contextlib.suppress(Exception):
                        post = await self.reddit.get_post_with_content(
                            post.id, sub_config.name
                        )

                await self._handle_new_post(post, sub_config)

    async def _handle_new_post(self, post, sub_config: SubredditConfig) -> None:
        """Process a new post: create issue, evaluate, update."""
        try:
            # 1. Create GitHub issue immediately with post URL
            labels = sub_config.github_labels + self.config.default_labels
            issue_number = await self.github.create_issue(post, labels)
            log.info(
                "Created GitHub issue",
                issue_number=issue_number,
                post_id=post.id,
            )

            # Register in state
            self.state.register_issue(post.id, issue_number, sub_config.name)
            await self.emit_event(
                Event(
                    type=EventType.ISSUE_CREATED,
                    timestamp=datetime.now(),
                    payload={"issue_number": issue_number, "post_id": post.id},
                    metadata={"subreddit": sub_config.name},
                )
            )

            # 2. Load criteria and evaluate with Claude
            criteria = load_criteria(self.criteria_dir, sub_config.criteria_file)
            result = await self.evaluator.evaluate_post(post, criteria)

            log.info(
                "Post evaluated",
                post_id=post.id,
                is_valuable=result.is_valuable,
                score=result.score,
            )

            # 3. Update issue based on evaluation
            if result.is_valuable:
                await self.github.update_issue_valuable(
                    issue_number,
                    result.summary,
                    result.insights,
                    result.research_plan or "No specific research plan suggested.",
                )
                self.state.update_issue_mapping(
                    post.id, is_open=True, current_summary=result.summary
                )
            else:
                await self.github.close_issue_not_valuable(
                    issue_number,
                    result.close_reason or "Post did not meet value criteria.",
                )
                self.state.update_issue_mapping(post.id, is_open=False)

            # Mark post as processed
            self.state.mark_post_processed(sub_config.name, post.id)

            await self.emit_event(
                Event(
                    type=EventType.POST_EVALUATED,
                    timestamp=datetime.now(),
                    payload=result,
                    metadata={"subreddit": sub_config.name, "post_id": post.id},
                )
            )

        except Exception as e:
            log.error(
                "Error handling new post",
                post_id=post.id,
                error=str(e),
            )
            await self.emit_event(
                Event.error(e, "handle_new_post", post_id=post.id)
            )

    async def _process_comment_batches(self) -> None:
        """Periodically process batched comments for open issues."""
        while self._running:
            await anyio.sleep(self.config.polling.comments)

            try:
                await self._process_all_pending_comments()
            except Exception as e:
                log.error("Error processing comment batches", error=str(e))
                await self.emit_event(Event.error(e, "process_comments"))

    async def _process_all_pending_comments(self) -> None:
        """Process pending comments for all open issues."""
        open_issues = self.state.get_open_issues()

        for mapping in open_issues:
            # Get subreddit config for criteria
            sub_config = next(
                (s for s in self.config.subreddits if s.name == mapping.subreddit),
                None,
            )
            if not sub_config:
                continue

            # Fetch new comments for this post
            new_comments: list[RedditComment] = []
            async for comment in self.reddit.get_post_comments(
                mapping.post_id, depth=sub_config.comment_depth
            ):
                if not self.state.is_comment_processed(mapping.subreddit, comment.id):
                    new_comments.append(comment)
                    self.state.mark_comment_processed(mapping.subreddit, comment.id)

            if not new_comments:
                continue

            log.info(
                "Processing new comments",
                post_id=mapping.post_id,
                count=len(new_comments),
            )

            # Get the post for context
            post = await self.reddit.get_post_with_content(
                mapping.post_id, mapping.subreddit
            )

            # Evaluate the comment batch
            criteria = load_criteria(self.criteria_dir, sub_config.criteria_file)
            result = await self.evaluator.evaluate_comments_batch(
                post, new_comments, criteria, mapping.current_summary
            )

            if result.should_update:
                await self.github.add_changelog_update(
                    mapping.issue_number,
                    result.triggering_comment_url or "Multiple comments",
                    result.summary,
                    result.changes,
                )
                log.info(
                    "Updated issue from comments",
                    issue_number=mapping.issue_number,
                    summary=result.summary,
                )

            # Update comment count
            self.state.update_issue_mapping(
                mapping.post_id,
                comment_count=mapping.comment_count + len(new_comments),
            )

    async def _persist_state_loop(self) -> None:
        """Periodically save state to disk."""
        while self._running:
            await anyio.sleep(60)  # Save every minute
            self.state.save()
            log.debug("State persisted")

    async def __aenter__(self) -> "MonitorEngine":
        """Async context manager entry."""
        return self

    async def __aexit__(self, *args) -> None:
        """Async context manager exit."""
        await self.stop()
