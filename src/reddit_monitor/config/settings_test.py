"""Unit tests for settings module."""

import os
from unittest.mock import patch

import pytest

from .settings import ClaudeSettings, GitHubSettings, MonitorSettings, RedditSettings


def describe_RedditSettings():
    """Tests for RedditSettings."""

    def it_loads_from_environment_variables():
        """Should load settings from REDDIT_ prefixed env vars."""
        env = {
            "REDDIT_CLIENT_ID": "test_client_id",
            "REDDIT_CLIENT_SECRET": "test_secret",
            "REDDIT_USER_AGENT": "test_agent",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = RedditSettings()
            assert settings.client_id == "test_client_id"
            assert settings.client_secret == "test_secret"
            assert settings.user_agent == "test_agent"

    def it_has_default_user_agent():
        """Should have a default user agent if not specified."""
        env = {
            "REDDIT_CLIENT_ID": "test_id",
            "REDDIT_CLIENT_SECRET": "test_secret",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = RedditSettings()
            assert "reddit-monitor" in settings.user_agent

    def it_raises_when_required_fields_missing():
        """Should raise validation error when required fields are missing."""
        from pydantic import ValidationError
        with patch.dict(os.environ, {}, clear=True), pytest.raises(ValidationError):
            RedditSettings()

    def it_allows_optional_username_and_password():
        """Should allow optional username and password."""
        env = {
            "REDDIT_CLIENT_ID": "test_id",
            "REDDIT_CLIENT_SECRET": "test_secret",
            "REDDIT_USERNAME": "testuser",
            "REDDIT_PASSWORD": "testpass",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = RedditSettings()
            assert settings.username == "testuser"
            assert settings.password == "testpass"


def describe_GitHubSettings():
    """Tests for GitHubSettings."""

    def it_loads_from_environment_variables():
        """Should load settings from GITHUB_ prefixed env vars."""
        env = {
            "GITHUB_TOKEN": "ghp_test_token",
            "GITHUB_REPOSITORY": "owner/repo",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = GitHubSettings()
            assert settings.token == "ghp_test_token"
            assert settings.repository == "owner/repo"

    def it_raises_when_required_fields_missing():
        """Should raise validation error when required fields are missing."""
        from pydantic import ValidationError
        with patch.dict(os.environ, {}, clear=True), pytest.raises(ValidationError):
            GitHubSettings()


def describe_ClaudeSettings():
    """Tests for ClaudeSettings."""

    def it_has_sensible_defaults():
        """Should have default model and max_turns."""
        with patch.dict(os.environ, {}, clear=True):
            settings = ClaudeSettings()
            assert "claude" in settings.model.lower()
            assert settings.max_turns == 1

    def it_allows_custom_model():
        """Should allow overriding the model."""
        env = {"CLAUDE_MODEL": "claude-opus-4-20250514"}
        with patch.dict(os.environ, env, clear=True):
            settings = ClaudeSettings()
            assert settings.model == "claude-opus-4-20250514"


def describe_MonitorSettings():
    """Tests for MonitorSettings."""

    def it_has_sensible_defaults():
        """Should have default paths and intervals."""
        with patch.dict(os.environ, {}, clear=True):
            settings = MonitorSettings()
            assert settings.poll_interval_seconds == 60
            assert settings.comment_batch_interval_seconds == 300
            assert settings.log_level == "INFO"

    def it_allows_custom_intervals():
        """Should allow overriding intervals via env vars."""
        env = {
            "MONITOR_POLL_INTERVAL_SECONDS": "120",
            "MONITOR_LOG_LEVEL": "DEBUG",
        }
        with patch.dict(os.environ, env, clear=True):
            settings = MonitorSettings()
            assert settings.poll_interval_seconds == 120
            assert settings.log_level == "DEBUG"
