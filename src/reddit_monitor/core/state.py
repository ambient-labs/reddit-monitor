"""State management for tracking processed posts and comments."""

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path


@dataclass
class IssueMapping:
    """Maps a Reddit post to its GitHub issue."""

    post_id: str
    issue_number: int
    subreddit: str
    is_open: bool
    created_at: str  # ISO format
    last_updated: str  # ISO format
    comment_count: int = 0
    current_summary: str = ""


@dataclass
class SubredditState:
    """State for a single subreddit."""

    processed_post_ids: set[str] = field(default_factory=set)
    processed_comment_ids: set[str] = field(default_factory=set)
    pending_comments: dict[str, list[str]] = field(default_factory=dict)  # post_id -> comment_ids


class StateManager:
    """Persistent state management for tracking processed items."""

    def __init__(self, state_file: Path):
        """Initialize the state manager.

        Args:
            state_file: Path to the JSON state file
        """
        self.state_file = state_file
        self._subreddit_states: dict[str, SubredditState] = {}
        self._issue_mappings: dict[str, IssueMapping] = {}  # post_id -> IssueMapping
        self._load()

    def _load(self) -> None:
        """Load state from file."""
        if not self.state_file.exists():
            return

        try:
            with open(self.state_file) as f:
                data = json.load(f)

            # Load subreddit states
            for sub_name, sub_data in data.get("subreddits", {}).items():
                self._subreddit_states[sub_name] = SubredditState(
                    processed_post_ids=set(sub_data.get("processed_post_ids", [])),
                    processed_comment_ids=set(sub_data.get("processed_comment_ids", [])),
                    pending_comments=sub_data.get("pending_comments", {}),
                )

            # Load issue mappings
            for post_id, mapping_data in data.get("issue_mappings", {}).items():
                self._issue_mappings[post_id] = IssueMapping(**mapping_data)

        except (json.JSONDecodeError, KeyError) as e:
            # Start fresh if state file is corrupted
            print(f"Warning: Could not load state file, starting fresh: {e}")
            self._subreddit_states = {}
            self._issue_mappings = {}

    def save(self) -> None:
        """Save state to file."""
        data = {
            "subreddits": {
                name: {
                    "processed_post_ids": list(state.processed_post_ids),
                    "processed_comment_ids": list(state.processed_comment_ids),
                    "pending_comments": state.pending_comments,
                }
                for name, state in self._subreddit_states.items()
            },
            "issue_mappings": {
                post_id: asdict(mapping)
                for post_id, mapping in self._issue_mappings.items()
            },
            "last_saved": datetime.now().isoformat(),
        }

        # Ensure parent directory exists
        self.state_file.parent.mkdir(parents=True, exist_ok=True)

        with open(self.state_file, "w") as f:
            json.dump(data, f, indent=2)

    def _get_subreddit_state(self, subreddit: str) -> SubredditState:
        """Get or create state for a subreddit."""
        if subreddit not in self._subreddit_states:
            self._subreddit_states[subreddit] = SubredditState()
        return self._subreddit_states[subreddit]

    def is_post_processed(self, subreddit: str, post_id: str) -> bool:
        """Check if a post has been processed."""
        state = self._get_subreddit_state(subreddit)
        return post_id in state.processed_post_ids

    def mark_post_processed(self, subreddit: str, post_id: str) -> None:
        """Mark a post as processed."""
        state = self._get_subreddit_state(subreddit)
        state.processed_post_ids.add(post_id)

    def is_comment_processed(self, subreddit: str, comment_id: str) -> bool:
        """Check if a comment has been processed."""
        state = self._get_subreddit_state(subreddit)
        return comment_id in state.processed_comment_ids

    def mark_comment_processed(self, subreddit: str, comment_id: str) -> None:
        """Mark a comment as processed."""
        state = self._get_subreddit_state(subreddit)
        state.processed_comment_ids.add(comment_id)

    def add_pending_comment(self, subreddit: str, post_id: str, comment_id: str) -> None:
        """Add a comment to the pending batch for a post."""
        state = self._get_subreddit_state(subreddit)
        if post_id not in state.pending_comments:
            state.pending_comments[post_id] = []
        if comment_id not in state.pending_comments[post_id]:
            state.pending_comments[post_id].append(comment_id)

    def get_pending_comments(self, subreddit: str, post_id: str) -> list[str]:
        """Get pending comments for a post."""
        state = self._get_subreddit_state(subreddit)
        return state.pending_comments.get(post_id, [])

    def clear_pending_comments(self, subreddit: str, post_id: str) -> None:
        """Clear pending comments for a post after processing."""
        state = self._get_subreddit_state(subreddit)
        state.pending_comments.pop(post_id, None)

    def register_issue(
        self,
        post_id: str,
        issue_number: int,
        subreddit: str,
        is_open: bool = True,
    ) -> None:
        """Register a new GitHub issue for a post."""
        now = datetime.now().isoformat()
        self._issue_mappings[post_id] = IssueMapping(
            post_id=post_id,
            issue_number=issue_number,
            subreddit=subreddit,
            is_open=is_open,
            created_at=now,
            last_updated=now,
        )

    def get_issue_for_post(self, post_id: str) -> IssueMapping | None:
        """Get the issue mapping for a post."""
        return self._issue_mappings.get(post_id)

    def update_issue_mapping(
        self,
        post_id: str,
        is_open: bool | None = None,
        comment_count: int | None = None,
        current_summary: str | None = None,
    ) -> None:
        """Update an existing issue mapping."""
        mapping = self._issue_mappings.get(post_id)
        if mapping:
            if is_open is not None:
                mapping.is_open = is_open
            if comment_count is not None:
                mapping.comment_count = comment_count
            if current_summary is not None:
                mapping.current_summary = current_summary
            mapping.last_updated = datetime.now().isoformat()

    def get_open_issues(self) -> list[IssueMapping]:
        """Get all open issue mappings."""
        return [m for m in self._issue_mappings.values() if m.is_open]

    def prune_old_entries(self, max_age_days: int = 30) -> int:
        """Remove entries older than max_age_days.

        Args:
            max_age_days: Maximum age in days for entries

        Returns:
            Number of entries removed
        """
        cutoff = datetime.now().timestamp() - (max_age_days * 24 * 60 * 60)
        removed = 0

        # Prune closed issues
        to_remove = []
        for post_id, mapping in self._issue_mappings.items():
            if not mapping.is_open:
                created = datetime.fromisoformat(mapping.created_at).timestamp()
                if created < cutoff:
                    to_remove.append(post_id)

        for post_id in to_remove:
            del self._issue_mappings[post_id]
            removed += 1

        return removed
