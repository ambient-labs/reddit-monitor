# Claude Code Subreddit Evaluation Criteria

## Purpose
Identify posts about Claude Code (Anthropic's CLI tool for Claude) that contain valuable technical content, feature requests, bug reports, or community insights worth tracking.

## Value Indicators
Posts are considered valuable if they meet ANY of:

### Bug Reports & Issues
- Reproducible bugs with clear steps
- Error messages or stack traces
- Platform-specific issues (macOS, Linux, Windows)
- Integration problems with editors (VS Code, etc.)

### Feature Requests & Ideas
- Well-thought-out feature proposals
- Use cases that reveal gaps in functionality
- Integration ideas (MCP servers, hooks, etc.)
- Workflow improvements

### Technical Content
- Tips and tricks for using Claude Code effectively
- Configuration guides or tutorials
- Performance optimization advice
- Security best practices

### Discussion Quality
- Thoughtful comparisons with other AI coding tools
- Experience reports from production use
- Interesting use cases or applications
- Community building discussions

## Exclusion Criteria
Automatically mark as NOT valuable if:

- Simple "how do I install" questions with obvious answers
- Memes or low-effort content
- Pure rants without constructive feedback
- Duplicate questions that have been answered many times
- Off-topic posts not related to Claude Code
- Self-promotion without substance

## Evaluation Instructions
1. Consider title and content together
2. Look for actionable information (bug reports, feature ideas)
3. Check for technical depth and clarity
4. Assess if this would be useful for the Claude Code team
5. Consider if this represents a common pain point or unique insight

## Output Fields
When evaluating, provide:
- **is_valuable**: Whether this post is worth tracking
- **score**: Confidence score (0.0-1.0)
- **summary**: Brief description of the post's value
- **insights**: Key takeaways (for valuable posts)
- **research_plan**: Suggested follow-up actions (for valuable posts)
- **close_reason**: Why it's not valuable (for non-valuable posts)
