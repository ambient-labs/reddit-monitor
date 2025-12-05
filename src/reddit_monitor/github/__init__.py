"""GitHub API integration module."""

from .client import GitHubIssueManager
from .templates import (
    CHANGELOG_TEMPLATE,
    ISSUE_TEMPLATE,
    NOT_VALUABLE_TEMPLATE,
    VALUABLE_UPDATE_TEMPLATE,
)

__all__ = [
    "CHANGELOG_TEMPLATE",
    "ISSUE_TEMPLATE",
    "NOT_VALUABLE_TEMPLATE",
    "VALUABLE_UPDATE_TEMPLATE",
    "GitHubIssueManager",
]
