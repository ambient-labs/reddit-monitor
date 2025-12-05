"""GitHub issue management using PyGithub."""

from datetime import datetime

import anyio
from github import Auth, Github
from github.Issue import Issue
from github.Repository import Repository

from ..config.settings import GitHubSettings
from ..reddit.models import RedditPost
from .templates import (
    CHANGELOG_TEMPLATE,
    ISSUE_TEMPLATE,
    NOT_VALUABLE_TEMPLATE,
    VALUABLE_UPDATE_TEMPLATE,
)


class GitHubIssueManager:
    """Manage GitHub issues for Reddit posts."""

    def __init__(self, settings: GitHubSettings):
        """Initialize the GitHub issue manager.

        Args:
            settings: GitHub API settings including token and repository
        """
        self.settings = settings
        auth = Auth.Token(settings.token)
        self._github = Github(auth=auth)
        self._repo: Repository = self._github.get_repo(settings.repository)

    async def create_issue(
        self,
        post: RedditPost,
        labels: list[str],
    ) -> int:
        """Create a new GitHub issue for a Reddit post.

        Args:
            post: The Reddit post to create an issue for
            labels: Labels to apply to the issue

        Returns:
            The issue number
        """
        title = f"[r/{post.subreddit}] {post.title[:80]}"
        if len(post.title) > 80:
            title += "..."

        content_preview = post.selftext[:2000] if post.selftext else "*Link post - no text content*"
        if len(post.selftext) > 2000:
            content_preview += "\n\n*[Content truncated]*"

        body = ISSUE_TEMPLATE.format(
            subreddit=post.subreddit,
            title=post.title,
            author=post.author,
            url=post.full_url,
            score=post.score,
            comments=post.num_comments,
            created=post.created_utc.isoformat(),
            content=content_preview,
        )

        # PyGithub is synchronous, run in thread pool
        issue = await anyio.to_thread.run_sync(
            lambda: self._repo.create_issue(title=title, body=body, labels=labels)
        )
        return issue.number

    async def update_issue_valuable(
        self,
        issue_number: int,
        summary: str,
        insights: list[str],
        research_plan: str,
    ) -> None:
        """Update an issue with valuable post evaluation results.

        Args:
            issue_number: The GitHub issue number
            summary: Summary of why the post is valuable
            insights: List of key insights from the post
            research_plan: Suggested research/follow-up plan
        """
        issue = await anyio.to_thread.run_sync(
            lambda: self._repo.get_issue(issue_number)
        )

        insights_formatted = "\n".join(f"- {insight}" for insight in insights)

        comment_body = VALUABLE_UPDATE_TEMPLATE.format(
            summary=summary,
            insights=insights_formatted,
            research_plan=research_plan,
            timestamp=datetime.now().isoformat(),
        )

        await anyio.to_thread.run_sync(lambda: issue.create_comment(comment_body))

        # Add labels indicating valuable post
        await anyio.to_thread.run_sync(
            lambda: issue.add_to_labels("valuable", "needs-review")
        )

    async def close_issue_not_valuable(
        self,
        issue_number: int,
        reason: str,
    ) -> None:
        """Close an issue for a non-valuable post.

        Args:
            issue_number: The GitHub issue number
            reason: Reason why the post was deemed not valuable
        """
        issue = await anyio.to_thread.run_sync(
            lambda: self._repo.get_issue(issue_number)
        )

        comment_body = NOT_VALUABLE_TEMPLATE.format(
            reason=reason,
            timestamp=datetime.now().isoformat(),
        )

        await anyio.to_thread.run_sync(lambda: issue.create_comment(comment_body))
        await anyio.to_thread.run_sync(
            lambda: issue.add_to_labels("auto-closed", "not-valuable")
        )
        await anyio.to_thread.run_sync(lambda: issue.edit(state="closed"))

    async def add_changelog_update(
        self,
        issue_number: int,
        comment_url: str,
        summary: str,
        changes: str,
    ) -> None:
        """Add a changelog update to an issue based on new comments.

        Args:
            issue_number: The GitHub issue number
            comment_url: URL of the triggering Reddit comment
            summary: One-sentence summary of the update
            changes: Detailed description of changes made
        """
        issue = await anyio.to_thread.run_sync(
            lambda: self._repo.get_issue(issue_number)
        )

        comment_body = CHANGELOG_TEMPLATE.format(
            comment_url=comment_url,
            summary=summary,
            changes=changes,
            timestamp=datetime.now().isoformat(),
        )

        await anyio.to_thread.run_sync(lambda: issue.create_comment(comment_body))

    async def get_issue(self, issue_number: int) -> Issue:
        """Get an issue by number.

        Args:
            issue_number: The GitHub issue number

        Returns:
            The GitHub Issue object
        """
        return await anyio.to_thread.run_sync(
            lambda: self._repo.get_issue(issue_number)
        )

    def close(self) -> None:
        """Close the GitHub connection."""
        self._github.close()
