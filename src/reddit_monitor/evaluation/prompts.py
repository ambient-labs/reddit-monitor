"""Prompt templates for Claude evaluation."""

POST_EVALUATION_PROMPT = """You are evaluating a Reddit post to determine if it is valuable and worth tracking.

## Evaluation Criteria
{criteria}

## Post Details
- **Subreddit:** r/{subreddit}
- **Title:** {title}
- **Author:** u/{author}
- **Score:** {score} upvotes
- **Comments:** {num_comments}
- **URL:** {url}

### Post Content
{content}

## Your Task
Evaluate this post according to the criteria above. Respond with a JSON object containing:

```json
{{
  "is_valuable": true/false,
  "score": 0.0-1.0,
  "summary": "2-3 sentence summary of the post",
  "insights": ["insight 1", "insight 2", ...],
  "research_plan": "suggested follow-up research (only if valuable)",
  "close_reason": "reason for closing (only if not valuable)"
}}
```

If the post IS valuable (score >= 0.7):
- Provide a clear summary
- List 3-5 key insights
- Suggest a research plan for follow-up

If the post is NOT valuable (score < 0.7):
- Provide a brief summary
- Explain why it's not valuable in close_reason
- insights and research_plan can be empty

Respond ONLY with the JSON object, no additional text."""

COMMENT_BATCH_PROMPT = """You are evaluating new comments on a Reddit post to determine if they add significant value that warrants updating the associated GitHub issue.

## Original Post
- **Title:** {title}
- **Author:** u/{author}
- **URL:** {url}

### Original Content
{content}

## Current Issue Summary
{current_summary}

## Evaluation Criteria
{criteria}

## New Comments to Evaluate
{comments}

## Your Task
Determine if these comments add significant new information that should be reflected in the GitHub issue. Consider:
- Do comments provide new insights not in the original post?
- Do comments correct or clarify important points?
- Do comments add valuable resources or references?
- Do comments reveal important counterarguments?

Respond with a JSON object:

```json
{{
  "should_update": true/false,
  "summary": "one sentence summary of why update is/isn't needed",
  "changes": "detailed description of what should be added to the issue (if should_update is true)",
  "triggering_comment_id": "id of the most relevant comment triggering the update"
}}
```

Respond ONLY with the JSON object, no additional text."""
