"""Claude evaluation module for reddit-monitor."""

from .evaluator import ClaudeEvaluator
from .prompts import POST_EVALUATION_PROMPT, COMMENT_BATCH_PROMPT

__all__ = [
    "ClaudeEvaluator",
    "POST_EVALUATION_PROMPT",
    "COMMENT_BATCH_PROMPT",
]
