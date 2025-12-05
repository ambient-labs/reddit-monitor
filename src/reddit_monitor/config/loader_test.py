"""Unit tests for loader module."""

import pytest
from pathlib import Path
from tempfile import TemporaryDirectory

from .loader import load_config, load_criteria, MonitorConfig, SubredditConfig


def describe_load_config():
    """Tests for load_config function."""

    def it_loads_valid_yaml_config():
        """Should load and parse a valid YAML config file."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            config_path.write_text("""
subreddits:
  - name: python
    criteria_file: python.md
    github_labels:
      - python
      - programming
    enabled: true
    post_limit: 50

default_labels:
  - auto-generated

value_threshold: 0.8

polling:
  posts: 120
  comments: 600
""")
            config = load_config(config_path)

            assert isinstance(config, MonitorConfig)
            assert len(config.subreddits) == 1
            assert config.subreddits[0].name == "python"
            assert config.subreddits[0].criteria_file == "python.md"
            assert config.subreddits[0].github_labels == ["python", "programming"]
            assert config.subreddits[0].post_limit == 50
            assert config.default_labels == ["auto-generated"]
            assert config.value_threshold == 0.8
            assert config.polling.posts == 120
            assert config.polling.comments == 600

    def it_uses_defaults_for_optional_fields():
        """Should use sensible defaults for optional fields."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            config_path.write_text("""
subreddits:
  - name: test
    criteria_file: test.md
""")
            config = load_config(config_path)

            assert config.subreddits[0].enabled is True
            assert config.subreddits[0].post_limit == 25
            assert config.subreddits[0].comment_depth == 3
            assert config.subreddits[0].github_labels == []
            assert config.value_threshold == 0.7
            assert config.polling.posts == 60
            assert config.polling.comments == 300

    def it_raises_for_missing_file():
        """Should raise FileNotFoundError for missing config file."""
        with pytest.raises(FileNotFoundError):
            load_config(Path("/nonexistent/config.yaml"))

    def it_raises_for_empty_file():
        """Should raise ValueError for empty config file."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            config_path.write_text("")

            with pytest.raises(ValueError, match="empty"):
                load_config(config_path)

    def it_raises_for_missing_subreddits():
        """Should raise ValueError when subreddits key is missing."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            config_path.write_text("default_labels: []")

            with pytest.raises(ValueError, match="subreddits"):
                load_config(config_path)

    def it_handles_multiple_subreddits():
        """Should load config with multiple subreddits."""
        with TemporaryDirectory() as tmpdir:
            config_path = Path(tmpdir) / "config.yaml"
            config_path.write_text("""
subreddits:
  - name: python
    criteria_file: python.md
  - name: rust
    criteria_file: rust.md
    enabled: false
  - name: golang
    criteria_file: go.md
""")
            config = load_config(config_path)

            assert len(config.subreddits) == 3
            assert config.subreddits[0].name == "python"
            assert config.subreddits[1].name == "rust"
            assert config.subreddits[1].enabled is False
            assert config.subreddits[2].name == "golang"


def describe_load_criteria():
    """Tests for load_criteria function."""

    def it_loads_markdown_content():
        """Should load raw markdown content from criteria file."""
        with TemporaryDirectory() as tmpdir:
            criteria_dir = Path(tmpdir)
            criteria_file = criteria_dir / "test.md"
            content = "# Test Criteria\n\n## Value Indicators\n- Point 1\n- Point 2"
            criteria_file.write_text(content)

            result = load_criteria(criteria_dir, "test.md")

            assert result == content

    def it_raises_for_missing_file():
        """Should raise FileNotFoundError for missing criteria file."""
        with TemporaryDirectory() as tmpdir:
            with pytest.raises(FileNotFoundError):
                load_criteria(Path(tmpdir), "nonexistent.md")

    def it_handles_subdirectories():
        """Should work with criteria files in subdirectories."""
        with TemporaryDirectory() as tmpdir:
            criteria_dir = Path(tmpdir)
            subdir = criteria_dir / "subreddits"
            subdir.mkdir()
            criteria_file = subdir / "python.md"
            criteria_file.write_text("# Python")

            # Note: load_criteria expects the subpath in filename
            result = load_criteria(criteria_dir, "subreddits/python.md")
            assert result == "# Python"


def describe_SubredditConfig():
    """Tests for SubredditConfig dataclass."""

    def it_has_correct_defaults():
        """Should have sensible default values."""
        config = SubredditConfig(name="test", criteria_file="test.md")

        assert config.name == "test"
        assert config.criteria_file == "test.md"
        assert config.github_labels == []
        assert config.enabled is True
        assert config.post_limit == 25
        assert config.comment_depth == 3
