"""GitHub API integration module."""

from .client import GitHubIssueManager
from .templates import ISSUE_TEMPLATE, VALUABLE_UPDATE_TEMPLATE, NOT_VALUABLE_TEMPLATE, CHANGELOG_TEMPLATE

__all__ = [
    "GitHubIssueManager",
    "ISSUE_TEMPLATE",
    "VALUABLE_UPDATE_TEMPLATE",
    "NOT_VALUABLE_TEMPLATE",
    "CHANGELOG_TEMPLATE",
]
