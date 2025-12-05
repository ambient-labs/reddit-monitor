# Reddit Monitor

Event-driven Reddit monitoring bot with Claude evaluation. Monitors subreddits for new posts and comments, evaluates them using Claude AI against user-defined criteria, and creates/manages GitHub issues for tracking.

## Features

- **Subreddit Monitoring**: Polls subreddits for new posts and comments
- **Claude Evaluation**: Uses Claude AI to evaluate post quality against custom criteria
- **GitHub Integration**: Automatically creates and manages issues for valuable posts
- **Customizable Criteria**: Define what makes a post "valuable" using markdown files
- **Changelog Tracking**: Updates issues when significant new comments arrive

## Installation

```bash
pip install reddit-monitor
# or with uv
uv add reddit-monitor
```

## Quick Start

1. Initialize a new project:
```bash
reddit-monitor init ./my-monitor
cd my-monitor
```

2. Configure your credentials:
```bash
cp .env.example .env
# Edit .env with your Reddit API and GitHub credentials
```

3. Customize your criteria:
```bash
# Edit criteria/python.md to define what makes a post valuable
```

4. Run the monitor:
```bash
reddit-monitor run --config config.yaml --criteria ./criteria
```

## Configuration

### Environment Variables

```bash
# Reddit API (required)
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=reddit-monitor:v0.1.0

# GitHub (required)
GITHUB_TOKEN=ghp_your_token
GITHUB_REPOSITORY=owner/repo
```

### config.yaml

```yaml
subreddits:
  - name: python
    criteria_file: python.md
    github_labels: [python]
    post_limit: 25

polling:
  posts: 60      # seconds
  comments: 300  # seconds
```

### Criteria Files

Criteria files are markdown documents that define what makes a post valuable:

```markdown
# Python Subreddit Criteria

## Value Indicators
- Novel library announcements
- Performance optimization techniques
- Architecture patterns

## Exclusion Criteria
- Simple how-to questions
- Memes or low-effort content
```

## CLI Commands

```bash
# Start the monitoring daemon
reddit-monitor run --config ./config.yaml --criteria ./criteria

# Run once and exit (useful for testing)
reddit-monitor run --once --verbose

# Validate configuration
reddit-monitor validate

# Initialize new project
reddit-monitor init ./my-project

# Check monitoring status
reddit-monitor status
```

## Python API

```python
import anyio
from reddit_monitor import MonitorEngine, load_config

async def main():
    config = load_config("./config.yaml")
    engine = MonitorEngine.from_config(config, criteria_dir="./criteria")

    async with engine:
        await engine.run()

anyio.run(main)
```

## How It Works

1. **New Post Detected**: When a new post appears in a monitored subreddit
2. **Issue Created**: A GitHub issue is immediately created with the post URL
3. **Claude Evaluation**: The post is evaluated against your criteria
4. **Issue Updated**:
   - Valuable posts get a summary, insights, and research plan
   - Non-valuable posts are closed with a reason
5. **Comment Monitoring**: New comments are batched and evaluated
6. **Changelog Updates**: Significant comments trigger issue updates

## License

MIT
