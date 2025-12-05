"""Unit tests for settings module."""

import os
from unittest.mock import patch

import pytest

from .settings import ClaudeSettings, GitHubSettings, MonitorSettings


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
