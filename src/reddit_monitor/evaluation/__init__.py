"""Claude evaluation module for reddit-monitor."""

from .evaluator import ClaudeEvaluator
from .prompts import COMMENT_BATCH_PROMPT, POST_EVALUATION_PROMPT

__all__ = [
    "COMMENT_BATCH_PROMPT",
    "POST_EVALUATION_PROMPT",
    "ClaudeEvaluator",
]
