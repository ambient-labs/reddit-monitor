"""Claude SDK integration for post and comment evaluation."""

import json
import re

from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock

from ..config.settings import ClaudeSettings
from ..core.events import EvaluationResult, CommentBatchResult
from ..reddit.models import RedditPost, RedditComment
from .prompts import POST_EVALUATION_PROMPT, COMMENT_BATCH_PROMPT


class ClaudeEvaluator:
    """Evaluate Reddit content using Claude Agent SDK."""

    def __init__(self, settings: ClaudeSettings):
        """Initialize the evaluator.

        Args:
            settings: Claude API settings
        """
        self.settings = settings
        self.options = ClaudeAgentOptions(
            max_turns=1,  # Single evaluation, no tool use needed
        )

    async def evaluate_post(
        self,
        post: RedditPost,
        criteria: str,
    ) -> EvaluationResult:
        """Evaluate a Reddit post against criteria.

        Args:
            post: The Reddit post to evaluate
            criteria: Markdown criteria content

        Returns:
            EvaluationResult with score, summary, and insights
        """
        prompt = POST_EVALUATION_PROMPT.format(
            criteria=criteria,
            subreddit=post.subreddit,
            title=post.title,
            author=post.author,
            score=post.score,
            num_comments=post.num_comments,
            url=post.full_url,
            content=post.selftext or "*Link post - no text content*",
        )

        response_text = await self._query_claude(prompt)
        return self._parse_post_evaluation(response_text)

    async def evaluate_comments_batch(
        self,
        post: RedditPost,
        comments: list[RedditComment],
        criteria: str,
        current_summary: str,
    ) -> CommentBatchResult:
        """Evaluate a batch of comments for potential issue update.

        Args:
            post: The original Reddit post
            comments: List of new comments to evaluate
            criteria: Markdown criteria content
            current_summary: Current summary in the GitHub issue

        Returns:
            CommentBatchResult indicating if update is needed
        """
        # Format comments for the prompt
        comments_text = "\n\n".join(
            f"**Comment by u/{c.author}** (score: {c.score}):\n{c.body}"
            for c in comments
        )

        prompt = COMMENT_BATCH_PROMPT.format(
            title=post.title,
            author=post.author,
            url=post.full_url,
            content=post.selftext or "*Link post*",
            current_summary=current_summary or "*No summary yet*",
            criteria=criteria,
            comments=comments_text,
        )

        response_text = await self._query_claude(prompt)
        return self._parse_comment_batch(response_text, comments)

    async def _query_claude(self, prompt: str) -> str:
        """Send a query to Claude and get the response text.

        Args:
            prompt: The prompt to send

        Returns:
            The response text from Claude
        """
        response_text = ""
        async for message in query(prompt=prompt, options=self.options):
            if isinstance(message, AssistantMessage):
                for block in message.content:
                    if isinstance(block, TextBlock):
                        response_text += block.text

        return response_text

    def _parse_post_evaluation(self, response: str) -> EvaluationResult:
        """Parse Claude's post evaluation response.

        Args:
            response: Raw response text from Claude

        Returns:
            Parsed EvaluationResult
        """
        try:
            # Try to extract JSON from the response
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(response)

            return EvaluationResult(
                is_valuable=data.get("is_valuable", False),
                score=float(data.get("score", 0.0)),
                summary=data.get("summary", ""),
                insights=data.get("insights", []),
                research_plan=data.get("research_plan"),
                close_reason=data.get("close_reason"),
                raw_response=response,
            )
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            # If parsing fails, return a conservative result
            return EvaluationResult(
                is_valuable=False,
                score=0.0,
                summary=f"Failed to parse evaluation: {e}",
                close_reason="Evaluation parsing error",
                raw_response=response,
            )

    def _parse_comment_batch(
        self, response: str, comments: list[RedditComment]
    ) -> CommentBatchResult:
        """Parse Claude's comment batch evaluation response.

        Args:
            response: Raw response text from Claude
            comments: The original comments for reference

        Returns:
            Parsed CommentBatchResult
        """
        try:
            json_match = re.search(r"\{.*\}", response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(response)

            # Find the triggering comment URL if we have a comment ID
            triggering_id = data.get("triggering_comment_id")
            triggering_url = None
            if triggering_id:
                for comment in comments:
                    if comment.id == triggering_id:
                        triggering_url = comment.full_url
                        break

            return CommentBatchResult(
                should_update=data.get("should_update", False),
                summary=data.get("summary", ""),
                changes=data.get("changes", ""),
                triggering_comment_url=triggering_url,
            )
        except (json.JSONDecodeError, KeyError, ValueError):
            return CommentBatchResult(
                should_update=False,
                summary="Failed to parse comment evaluation",
                changes="",
            )
