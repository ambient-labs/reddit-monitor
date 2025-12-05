"""GitHub issue body templates."""

ISSUE_TEMPLATE = """## Reddit Post

| Field | Value |
|-------|-------|
| **Subreddit** | r/{subreddit} |
| **Author** | u/{author} |
| **Score** | {score} |
| **Comments** | {comments} |
| **Posted** | {created} |

### Title
{title}

### URL
{url}

### Content
{content}

---
*Issue created by reddit-monitor. Awaiting evaluation...*
"""

VALUABLE_UPDATE_TEMPLATE = """## Evaluation: Valuable Post

### Summary
{summary}

### Key Insights
{insights}

### Research Plan
{research_plan}

---
*Evaluated at {timestamp}*
"""

NOT_VALUABLE_TEMPLATE = """## Evaluation: Not Valuable

### Reason
{reason}

---
*Evaluated and closed at {timestamp}*
"""

CHANGELOG_TEMPLATE = """## Changelog Update

**Triggered by comment:** {comment_url}

**Summary:** {summary}

### Changes Made
{changes}

---
*Updated at {timestamp}*
"""
