# Python Subreddit Evaluation Criteria

## Purpose
Identify posts that contain valuable technical content, interesting discussions,
or emerging trends in the Python ecosystem that warrant deeper investigation.

## Value Indicators
Posts are considered valuable if they meet ANY of the following criteria:

### Technical Content
- Novel library announcements or major version releases
- Performance optimization techniques with benchmarks
- Architecture patterns for large-scale Python applications
- Security vulnerabilities or best practices
- Integration patterns (Python + other technologies)
- Async/concurrency patterns and implementations

### Discussion Quality
- Thoughtful debates about language features or PEPs
- Experience reports from production deployments
- Comparisons with other languages (with substance, not just opinions)
- Career advice with specific, actionable insights
- Deep dives into standard library modules

### Emerging Trends
- New tools or frameworks gaining traction
- Changes in the Python ecosystem (packaging, typing, etc.)
- AI/ML tooling specific to Python
- WebAssembly, mobile, or embedded Python developments
- New testing or debugging tools

## Exclusion Criteria
Automatically mark as NOT valuable if:

- Simple "how do I..." questions with obvious answers
- Beginner code review requests without novel aspects
- Memes, jokes, or low-effort content
- Duplicate discussions of well-covered topics
- Self-promotion without technical substance
- Questions better suited for Stack Overflow
- Homework or assignment help requests

## Evaluation Instructions
When evaluating a post:

1. **Consider the title and content together** - sometimes titles undersell good content
2. **Check engagement signals** - high upvotes + many comments often indicate value
3. **Look for expertise indicators** - author credentials, detailed explanations
4. **Consider timeliness** - breaking news about Python has higher value
5. **Assess actionability** - can readers learn or do something from this?

## Output Format
For valuable posts, provide:
- A 2-3 sentence summary of the key points
- 3-5 specific insights or takeaways
- A brief research plan (what to explore further, tools to try, etc.)

For non-valuable posts, provide:
- A brief reason for rejection (1 sentence)
