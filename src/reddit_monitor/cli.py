"""Command-line interface for reddit-monitor."""

from pathlib import Path
from typing import Annotated

import anyio
import structlog
import typer
from rich.console import Console
from rich.table import Table

from .config.loader import load_config, load_criteria
from .config.settings import ClaudeSettings, GitHubSettings, RedditSettings
from .core.engine import MonitorEngine
from .core.state import StateManager

app = typer.Typer(
    name="reddit-monitor",
    help="Event-driven Reddit monitoring bot with Claude evaluation",
    add_completion=True,
)
console = Console()


def setup_logging(verbose: bool) -> None:
    """Configure structured logging."""
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.dev.ConsoleRenderer() if verbose else structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

    import logging
    logging.basicConfig(
        format="%(message)s",
        level=logging.DEBUG if verbose else logging.INFO,
    )


@app.command()
def run(
    config: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to config.yaml"),
    ] = Path("./config.yaml"),
    criteria_dir: Annotated[
        Path,
        typer.Option("--criteria", help="Directory containing criteria markdown files"),
    ] = Path("./criteria"),
    once: Annotated[
        bool,
        typer.Option("--once", help="Run once and exit (don't start daemon)"),
    ] = False,
    verbose: Annotated[
        bool,
        typer.Option("--verbose", "-v", help="Enable verbose logging"),
    ] = False,
) -> None:
    """Start the Reddit monitoring daemon."""
    setup_logging(verbose)

    try:
        monitor_config = load_config(config)
    except FileNotFoundError:
        console.print(f"[red]Config file not found: {config}[/red]")
        raise typer.Exit(1) from None
    except ValueError as e:
        console.print(f"[red]Invalid config: {e}[/red]")
        raise typer.Exit(1) from None

    # Validate criteria files exist
    for sub in monitor_config.subreddits:
        if sub.enabled:
            criteria_path = criteria_dir / sub.criteria_file
            if not criteria_path.exists():
                console.print(f"[red]Criteria file not found: {criteria_path}[/red]")
                raise typer.Exit(1)

    # Validate environment settings
    try:
        RedditSettings()
        GitHubSettings()
        ClaudeSettings()
    except Exception as e:
        console.print(f"[red]Missing environment variables: {e}[/red]")
        console.print("\nRequired environment variables:")
        console.print("  REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET")
        console.print("  GITHUB_TOKEN, GITHUB_REPOSITORY")
        raise typer.Exit(1) from None

    console.print("[green]Starting reddit-monitor[/green]")
    console.print(f"  Config: {config}")
    console.print(f"  Criteria: {criteria_dir}")
    console.print(f"  Subreddits: {[s.name for s in monitor_config.subreddits if s.enabled]}")

    async def async_run():
        engine = MonitorEngine.from_config(monitor_config, criteria_dir)
        if once:
            await engine.run_once()
        else:
            try:
                await engine.run()
            except KeyboardInterrupt:
                await engine.stop()

    anyio.run(async_run)


@app.command()
def validate(
    config: Annotated[
        Path,
        typer.Option("--config", "-c", help="Path to config.yaml"),
    ] = Path("./config.yaml"),
    criteria_dir: Annotated[
        Path,
        typer.Option("--criteria", help="Directory containing criteria markdown files"),
    ] = Path("./criteria"),
) -> None:
    """Validate configuration and criteria files."""
    errors = []
    warnings = []

    # Check config file
    if not config.exists():
        errors.append(f"Config file not found: {config}")
    else:
        try:
            monitor_config = load_config(config)
            console.print(f"[green]✓[/green] Config file valid: {config}")

            # Check criteria files
            for sub in monitor_config.subreddits:
                criteria_path = criteria_dir / sub.criteria_file
                if not criteria_path.exists():
                    if sub.enabled:
                        errors.append(f"Criteria file not found: {criteria_path}")
                    else:
                        warnings.append(f"Criteria file not found (disabled): {criteria_path}")
                else:
                    content = load_criteria(criteria_dir, sub.criteria_file)
                    console.print(f"[green]✓[/green] Criteria file valid: {criteria_path} ({len(content)} chars)")

        except ValueError as e:
            errors.append(f"Config validation error: {e}")

    # Check environment variables
    env_issues = []
    try:
        RedditSettings()
    except Exception as e:
        env_issues.append(f"Reddit settings: {e}")

    try:
        GitHubSettings()
    except Exception as e:
        env_issues.append(f"GitHub settings: {e}")

    if env_issues:
        for issue in env_issues:
            warnings.append(issue)
        console.print("[yellow]![/yellow] Some environment variables not set (required at runtime)")
    else:
        console.print("[green]✓[/green] All environment variables set")

    # Print summary
    if warnings:
        console.print("\n[yellow]Warnings:[/yellow]")
        for w in warnings:
            console.print(f"  - {w}")

    if errors:
        console.print("\n[red]Errors:[/red]")
        for e in errors:
            console.print(f"  - {e}")
        raise typer.Exit(1)
    else:
        console.print("\n[green]Validation passed![/green]")


@app.command()
def init(
    directory: Annotated[
        Path,
        typer.Argument(help="Directory to initialize"),
    ] = Path("."),
) -> None:
    """Initialize a new reddit-monitor project with example files."""
    directory = directory.resolve()
    directory.mkdir(parents=True, exist_ok=True)

    # Create example config
    config_path = directory / "config.yaml"
    if config_path.exists():
        console.print(f"[yellow]Config already exists: {config_path}[/yellow]")
    else:
        config_content = """# Reddit Monitor Configuration

subreddits:
  - name: python
    criteria_file: python.md
    github_labels:
      - python
      - programming
    enabled: true
    post_limit: 25
    comment_depth: 3

default_labels:
  - reddit-monitor
  - auto-generated

value_threshold: 0.7

polling:
  posts: 60
  comments: 300

state_file: ./.reddit_monitor_state.json
"""
        config_path.write_text(config_content)
        console.print(f"[green]Created: {config_path}[/green]")

    # Create criteria directory
    criteria_dir = directory / "criteria"
    criteria_dir.mkdir(exist_ok=True)

    # Create example criteria file
    criteria_path = criteria_dir / "python.md"
    if criteria_path.exists():
        console.print(f"[yellow]Criteria already exists: {criteria_path}[/yellow]")
    else:
        criteria_content = """# Python Subreddit Evaluation Criteria

## Purpose
Identify posts that contain valuable technical content worth tracking.

## Value Indicators
Posts are considered valuable if they meet ANY of:

### Technical Content
- Novel library announcements or major releases
- Performance optimization techniques with benchmarks
- Architecture patterns for Python applications
- Security best practices

### Discussion Quality
- Thoughtful debates about language features
- Experience reports from production
- Career advice with specific insights

## Exclusion Criteria
Automatically mark as NOT valuable if:

- Simple "how do I..." questions with obvious answers
- Beginner code review requests
- Memes or low-effort content
- Self-promotion without substance

## Evaluation Instructions
1. Consider title and content together
2. Check engagement signals (upvotes, comments)
3. Look for expertise indicators
4. Assess actionability
"""
        criteria_path.write_text(criteria_content)
        console.print(f"[green]Created: {criteria_path}[/green]")

    # Create .env.example
    env_example_path = directory / ".env.example"
    if env_example_path.exists():
        console.print("[yellow].env.example already exists[/yellow]")
    else:
        env_content = """# Reddit API credentials
REDDIT_CLIENT_ID=your_client_id
REDDIT_CLIENT_SECRET=your_client_secret
REDDIT_USER_AGENT=reddit-monitor:v0.1.0 (by u/yourusername)

# GitHub settings
GITHUB_TOKEN=ghp_your_token
GITHUB_REPOSITORY=owner/repo

# Optional Claude settings
# CLAUDE_MODEL=claude-sonnet-4-20250514
"""
        env_example_path.write_text(env_content)
        console.print(f"[green]Created: {env_example_path}[/green]")

    console.print(f"\n[green]Initialized reddit-monitor project in {directory}[/green]")
    console.print("\nNext steps:")
    console.print("  1. Copy .env.example to .env and fill in your credentials")
    console.print("  2. Edit config.yaml to configure your subreddits")
    console.print("  3. Edit criteria/*.md to define your evaluation criteria")
    console.print("  4. Run: reddit-monitor validate")
    console.print("  5. Run: reddit-monitor run")


@app.command()
def status(
    state_file: Annotated[
        Path,
        typer.Option("--state", help="Path to state file"),
    ] = Path("./.reddit_monitor_state.json"),
) -> None:
    """Show current monitoring status and statistics."""
    if not state_file.exists():
        console.print("[yellow]No state file found. Has the monitor been run?[/yellow]")
        raise typer.Exit(0)

    state = StateManager(state_file)

    # Show open issues
    open_issues = state.get_open_issues()

    if not open_issues:
        console.print("[yellow]No open issues being tracked.[/yellow]")
    else:
        table = Table(title="Open Issues")
        table.add_column("Issue #", style="cyan")
        table.add_column("Subreddit", style="green")
        table.add_column("Post ID")
        table.add_column("Comments")
        table.add_column("Last Updated")

        for issue in open_issues:
            table.add_row(
                str(issue.issue_number),
                f"r/{issue.subreddit}",
                issue.post_id,
                str(issue.comment_count),
                issue.last_updated[:19],  # Truncate ISO timestamp
            )

        console.print(table)

    # Show summary stats
    console.print("\n[bold]Summary:[/bold]")
    console.print(f"  Open issues: {len(open_issues)}")


def main() -> None:
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
