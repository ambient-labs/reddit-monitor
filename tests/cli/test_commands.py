"""Integration tests for CLI commands."""

import pytest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, AsyncMock

from typer.testing import CliRunner

from reddit_monitor.cli import app


runner = CliRunner()


def describe_init_command():
    """Tests for the init command."""

    def it_creates_project_structure():
        """Should create config, criteria, and env files."""
        with TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, ["init", tmpdir])

            assert result.exit_code == 0
            assert "Initialized" in result.output

            # Check files were created
            assert (Path(tmpdir) / "config.yaml").exists()
            assert (Path(tmpdir) / "criteria" / "python.md").exists()
            assert (Path(tmpdir) / ".env.example").exists()

    def it_shows_next_steps():
        """Should show next steps after initialization."""
        with TemporaryDirectory() as tmpdir:
            result = runner.invoke(app, ["init", tmpdir])

            assert "Next steps" in result.output
            assert ".env" in result.output
            assert "validate" in result.output

    def it_warns_about_existing_files():
        """Should warn if files already exist."""
        with TemporaryDirectory() as tmpdir:
            # Create config first
            (Path(tmpdir) / "config.yaml").write_text("existing: true")

            result = runner.invoke(app, ["init", tmpdir])

            assert result.exit_code == 0
            assert "already exists" in result.output


def describe_validate_command():
    """Tests for the validate command."""

    def it_validates_correct_config():
        """Should pass validation for correct config."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            criteria_dir = Path(tmpdir) / "criteria"
            criteria_dir.mkdir()

            config_path.write_text("""
subreddits:
  - name: python
    criteria_file: python.md
""")
            (criteria_dir / "python.md").write_text("# Criteria")

            result = runner.invoke(
                app,
                ["validate", "--config", str(config_path), "--criteria", str(criteria_dir)],
            )

            assert result.exit_code == 0
            assert "Config file valid" in result.output
            assert "Criteria file valid" in result.output

    def it_fails_for_missing_config():
        """Should fail if config file is missing."""
        result = runner.invoke(
            app,
            ["validate", "--config", "/nonexistent/config.yaml"],
        )

        assert result.exit_code == 1
        assert "Config file not found" in result.output

    def it_fails_for_missing_criteria():
        """Should fail if criteria file is missing for enabled subreddit."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            criteria_dir = Path(tmpdir) / "criteria"
            criteria_dir.mkdir()

            config_path.write_text("""
subreddits:
  - name: python
    criteria_file: python.md
    enabled: true
""")
            # Don't create the criteria file

            result = runner.invoke(
                app,
                ["validate", "--config", str(config_path), "--criteria", str(criteria_dir)],
            )

            assert result.exit_code == 1
            assert "Criteria file not found" in result.output

    def it_warns_for_disabled_missing_criteria():
        """Should only warn if criteria missing for disabled subreddit."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            criteria_dir = Path(tmpdir) / "criteria"
            criteria_dir.mkdir()

            config_path.write_text("""
subreddits:
  - name: python
    criteria_file: python.md
    enabled: false
""")

            result = runner.invoke(
                app,
                ["validate", "--config", str(config_path), "--criteria", str(criteria_dir)],
            )

            # Should pass but with warning
            assert result.exit_code == 0
            assert "disabled" in result.output.lower()


def describe_status_command():
    """Tests for the status command."""

    def it_handles_no_state_file():
        """Should handle case where no state file exists."""
        result = runner.invoke(
            app,
            ["status", "--state", "/nonexistent/state.json"],
        )

        assert result.exit_code == 0
        assert "No state file found" in result.output

    def it_shows_open_issues():
        """Should show table of open issues."""
        import json
        from datetime import datetime

        with TemporaryDirectory() as tmpdir:
            state_file = Path(tmpdir) / "state.json"
            state_file.write_text(json.dumps({
                "subreddits": {},
                "issue_mappings": {
                    "post1": {
                        "post_id": "post1",
                        "issue_number": 42,
                        "subreddit": "python",
                        "is_open": True,
                        "created_at": datetime.now().isoformat(),
                        "last_updated": datetime.now().isoformat(),
                        "comment_count": 5,
                        "current_summary": "",
                    },
                    "post2": {
                        "post_id": "post2",
                        "issue_number": 43,
                        "subreddit": "rust",
                        "is_open": False,  # Closed
                        "created_at": datetime.now().isoformat(),
                        "last_updated": datetime.now().isoformat(),
                        "comment_count": 0,
                        "current_summary": "",
                    },
                },
            }))

            result = runner.invoke(
                app,
                ["status", "--state", str(state_file)],
            )

            assert result.exit_code == 0
            assert "42" in result.output  # Open issue
            assert "python" in result.output
            # Issue 43 should not appear (closed)


def describe_run_command():
    """Tests for the run command."""

    def it_fails_without_credentials():
        """Should fail if environment variables not set."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            criteria_dir = Path(tmpdir) / "criteria"
            criteria_dir.mkdir()

            config_path.write_text("""
subreddits:
  - name: python
    criteria_file: python.md
""")
            (criteria_dir / "python.md").write_text("# Criteria")

            # Clear environment
            with patch.dict("os.environ", {}, clear=True):
                result = runner.invoke(
                    app,
                    [
                        "run",
                        "--config", str(config_path),
                        "--criteria", str(criteria_dir),
                        "--once",
                    ],
                )

                assert result.exit_code == 1
                assert "environment variables" in result.output.lower()

    def it_runs_once_with_valid_config(mock_env_vars):
        """Should run once and exit with valid config."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            criteria_dir = Path(tmpdir) / "criteria"
            criteria_dir.mkdir()

            config_path.write_text("""
subreddits:
  - name: python
    criteria_file: python.md
""")
            (criteria_dir / "python.md").write_text("# Criteria")

            # Mock the engine
            with patch("reddit_monitor.cli.MonitorEngine") as mock_engine_class:
                mock_engine = AsyncMock()
                mock_engine.run_once = AsyncMock()
                mock_engine_class.from_config.return_value = mock_engine

                result = runner.invoke(
                    app,
                    [
                        "run",
                        "--config", str(config_path),
                        "--criteria", str(criteria_dir),
                        "--once",
                    ],
                )

                # Should start successfully
                assert "Starting" in result.output
