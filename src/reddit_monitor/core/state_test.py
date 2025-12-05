"""Unit tests for state module."""

import json
import pytest
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime

from .state import StateManager, IssueMapping


def describe_IssueMapping():
    """Tests for IssueMapping dataclass."""

    def it_creates_with_all_fields():
        """Should create mapping with all fields."""
        mapping = IssueMapping(
            post_id="abc123",
            issue_number=42,
            subreddit="python",
            is_open=True,
            created_at="2024-01-15T12:00:00",
            last_updated="2024-01-15T12:00:00",
            comment_count=5,
            current_summary="Test summary",
        )

        assert mapping.post_id == "abc123"
        assert mapping.issue_number == 42
        assert mapping.is_open is True
        assert mapping.comment_count == 5

    def it_has_default_values():
        """Should have default values for optional fields."""
        mapping = IssueMapping(
            post_id="abc123",
            issue_number=42,
            subreddit="python",
            is_open=True,
            created_at="2024-01-15T12:00:00",
            last_updated="2024-01-15T12:00:00",
        )

        assert mapping.comment_count == 0
        assert mapping.current_summary == ""


def describe_StateManager():
    """Tests for StateManager."""

    def describe_init():
        """Tests for initialization."""

        def it_creates_empty_state_for_new_file():
            """Should create empty state when file doesn't exist."""
            with TemporaryDirectory() as tmpdir:
                state_file = Path(tmpdir) / "state.json"
                manager = StateManager(state_file)

                assert manager._subreddit_states == {}
                assert manager._issue_mappings == {}

        def it_loads_existing_state():
            """Should load state from existing file."""
            with TemporaryDirectory() as tmpdir:
                state_file = Path(tmpdir) / "state.json"
                state_file.write_text(json.dumps({
                    "subreddits": {
                        "python": {
                            "processed_post_ids": ["abc", "def"],
                            "processed_comment_ids": ["123"],
                            "pending_comments": {},
                        }
                    },
                    "issue_mappings": {
                        "abc": {
                            "post_id": "abc",
                            "issue_number": 42,
                            "subreddit": "python",
                            "is_open": True,
                            "created_at": "2024-01-15T12:00:00",
                            "last_updated": "2024-01-15T12:00:00",
                            "comment_count": 0,
                            "current_summary": "",
                        }
                    },
                }))

                manager = StateManager(state_file)

                assert "python" in manager._subreddit_states
                assert "abc" in manager._subreddit_states["python"].processed_post_ids
                assert "abc" in manager._issue_mappings

    def describe_is_post_processed():
        """Tests for is_post_processed method."""

        def it_returns_false_for_new_post():
            """Should return False for unprocessed post."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                assert manager.is_post_processed("python", "abc123") is False

        def it_returns_true_for_processed_post():
            """Should return True for processed post."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")
                manager.mark_post_processed("python", "abc123")

                assert manager.is_post_processed("python", "abc123") is True

    def describe_mark_post_processed():
        """Tests for mark_post_processed method."""

        def it_marks_post_as_processed():
            """Should mark post as processed."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                manager.mark_post_processed("python", "abc123")

                assert "abc123" in manager._subreddit_states["python"].processed_post_ids

        def it_creates_subreddit_state_if_needed():
            """Should create subreddit state if it doesn't exist."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                manager.mark_post_processed("newsubreddit", "abc123")

                assert "newsubreddit" in manager._subreddit_states

    def describe_register_issue():
        """Tests for register_issue method."""

        def it_registers_new_issue():
            """Should register a new issue mapping."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                manager.register_issue("abc123", 42, "python")

                mapping = manager.get_issue_for_post("abc123")
                assert mapping is not None
                assert mapping.issue_number == 42
                assert mapping.subreddit == "python"
                assert mapping.is_open is True

    def describe_get_issue_for_post():
        """Tests for get_issue_for_post method."""

        def it_returns_none_for_unknown_post():
            """Should return None for unknown post."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                assert manager.get_issue_for_post("unknown") is None

        def it_returns_mapping_for_known_post():
            """Should return mapping for known post."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")
                manager.register_issue("abc123", 42, "python")

                mapping = manager.get_issue_for_post("abc123")

                assert mapping is not None
                assert mapping.post_id == "abc123"

    def describe_update_issue_mapping():
        """Tests for update_issue_mapping method."""

        def it_updates_existing_mapping():
            """Should update existing mapping fields."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")
                manager.register_issue("abc123", 42, "python")

                manager.update_issue_mapping(
                    "abc123",
                    is_open=False,
                    comment_count=10,
                    current_summary="Updated summary",
                )

                mapping = manager.get_issue_for_post("abc123")
                assert mapping.is_open is False
                assert mapping.comment_count == 10
                assert mapping.current_summary == "Updated summary"

        def it_ignores_unknown_post():
            """Should do nothing for unknown post."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                # Should not raise
                manager.update_issue_mapping("unknown", is_open=False)

    def describe_get_open_issues():
        """Tests for get_open_issues method."""

        def it_returns_only_open_issues():
            """Should return only open issues."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")
                manager.register_issue("abc", 1, "python", is_open=True)
                manager.register_issue("def", 2, "python", is_open=False)
                manager.register_issue("ghi", 3, "rust", is_open=True)

                open_issues = manager.get_open_issues()

                assert len(open_issues) == 2
                post_ids = [m.post_id for m in open_issues]
                assert "abc" in post_ids
                assert "ghi" in post_ids
                assert "def" not in post_ids

    def describe_save():
        """Tests for save method."""

        def it_persists_state_to_file():
            """Should persist state to JSON file."""
            with TemporaryDirectory() as tmpdir:
                state_file = Path(tmpdir) / "state.json"
                manager = StateManager(state_file)
                manager.mark_post_processed("python", "abc123")
                manager.register_issue("abc123", 42, "python")

                manager.save()

                # Verify file exists and contains data
                assert state_file.exists()
                data = json.loads(state_file.read_text())
                assert "abc123" in data["subreddits"]["python"]["processed_post_ids"]
                assert "abc123" in data["issue_mappings"]

    def describe_pending_comments():
        """Tests for pending comment methods."""

        def it_adds_pending_comments():
            """Should add comments to pending list."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                manager.add_pending_comment("python", "post1", "comment1")
                manager.add_pending_comment("python", "post1", "comment2")

                pending = manager.get_pending_comments("python", "post1")
                assert len(pending) == 2
                assert "comment1" in pending
                assert "comment2" in pending

        def it_clears_pending_comments():
            """Should clear pending comments for a post."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")
                manager.add_pending_comment("python", "post1", "comment1")

                manager.clear_pending_comments("python", "post1")

                pending = manager.get_pending_comments("python", "post1")
                assert pending == []

        def it_does_not_duplicate_comments():
            """Should not add duplicate comments."""
            with TemporaryDirectory() as tmpdir:
                manager = StateManager(Path(tmpdir) / "state.json")

                manager.add_pending_comment("python", "post1", "comment1")
                manager.add_pending_comment("python", "post1", "comment1")

                pending = manager.get_pending_comments("python", "post1")
                assert len(pending) == 1
