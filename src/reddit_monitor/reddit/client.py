"""Reddit scraper client using Playwright."""

import re
from collections.abc import AsyncIterator
from datetime import datetime

from playwright.async_api import Browser, Page, async_playwright

from .models import RedditComment, RedditPost


class RedditClient:
    """Reddit scraper using Playwright (no API credentials needed)."""

    def __init__(self):
        """Initialize the Reddit client."""
        self._browser: Browser | None = None
        self._page: Page | None = None

    async def connect(self) -> None:
        """Initialize the browser."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=True)
        self._page = await self._browser.new_page()
        # Set a reasonable user agent
        await self._page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })

    async def close(self) -> None:
        """Close the browser."""
        if self._page:
            await self._page.close()
            self._page = None
        if self._browser:
            await self._browser.close()
            self._browser = None
        if hasattr(self, "_playwright"):
            await self._playwright.stop()

    async def get_new_posts(
        self,
        subreddit_name: str,
        limit: int = 25,
    ) -> AsyncIterator[RedditPost]:
        """Fetch new posts from a subreddit.

        Args:
            subreddit_name: Name of the subreddit (without r/)
            limit: Maximum number of posts to fetch

        Yields:
            RedditPost instances for each new post
        """
        if not self._page:
            raise RuntimeError("Reddit client not connected. Call connect() first.")

        # Use old.reddit.com for easier parsing
        url = f"https://old.reddit.com/r/{subreddit_name}/new/"
        await self._page.goto(url, wait_until="domcontentloaded")

        # Wait for posts to load
        await self._page.wait_for_selector("div.thing", timeout=10000)

        # Get all post elements
        posts = await self._page.query_selector_all("div.thing.link")

        count = 0
        for post_el in posts:
            if count >= limit:
                break

            try:
                post = await self._parse_post_element(post_el, subreddit_name)
                if post:
                    yield post
                    count += 1
            except Exception:
                # Skip posts that fail to parse
                continue

    async def get_post(self, post_id: str, subreddit_name: str = "") -> RedditPost:
        """Fetch a specific post by ID.

        Args:
            post_id: The Reddit post ID
            subreddit_name: Optional subreddit name (will be detected if not provided)

        Returns:
            RedditPost instance
        """
        if not self._page:
            raise RuntimeError("Reddit client not connected. Call connect() first.")

        # Navigate to the post
        url = f"https://old.reddit.com/comments/{post_id}"
        await self._page.goto(url, wait_until="domcontentloaded")

        # Get the post element
        post_el = await self._page.query_selector("div.thing.link")
        if not post_el:
            raise ValueError(f"Post not found: {post_id}")

        # Detect subreddit from page if not provided
        if not subreddit_name:
            subreddit_el = await self._page.query_selector("span.subreddit")
            if subreddit_el:
                subreddit_text = await subreddit_el.inner_text()
                subreddit_name = subreddit_text.replace("r/", "").strip()

        post = await self._parse_post_element(post_el, subreddit_name)
        if not post:
            raise ValueError(f"Failed to parse post: {post_id}")

        return post

    async def get_post_comments(
        self,
        post_id: str,
        depth: int = 3,
    ) -> AsyncIterator[RedditComment]:
        """Fetch comments for a specific post.

        Args:
            post_id: The Reddit post ID
            depth: Not used in scraper (scrapes visible comments)

        Yields:
            RedditComment instances for each comment
        """
        if not self._page:
            raise RuntimeError("Reddit client not connected. Call connect() first.")

        # Navigate to the post comments
        url = f"https://old.reddit.com/comments/{post_id}"
        await self._page.goto(url, wait_until="domcontentloaded")

        # Get subreddit name from page
        subreddit_name = ""
        subreddit_el = await self._page.query_selector("span.subreddit")
        if subreddit_el:
            subreddit_text = await subreddit_el.inner_text()
            subreddit_name = subreddit_text.replace("r/", "").strip()

        # Get all comment elements
        comments = await self._page.query_selector_all("div.thing.comment")

        for comment_el in comments:
            try:
                comment = await self._parse_comment_element(
                    comment_el, post_id, subreddit_name
                )
                if comment:
                    yield comment
            except Exception:
                # Skip comments that fail to parse
                continue

    async def _parse_post_element(
        self, element, subreddit_name: str
    ) -> RedditPost | None:
        """Parse a post element into a RedditPost model."""
        try:
            # Get post ID from data-fullname attribute (format: t3_xxxxx)
            fullname = await element.get_attribute("data-fullname")
            post_id = fullname.replace("t3_", "") if fullname else ""

            if not post_id:
                return None

            # Get title
            title_el = await element.query_selector("a.title")
            title = await title_el.inner_text() if title_el else ""

            # Get author
            author_el = await element.query_selector("a.author")
            author = await author_el.inner_text() if author_el else "[deleted]"

            # Get URL (the link, not permalink)
            url = await title_el.get_attribute("href") if title_el else ""
            if url and url.startswith("/"):
                url = f"https://reddit.com{url}"

            # Get permalink
            permalink_el = await element.query_selector("a.comments")
            permalink = ""
            if permalink_el:
                permalink = await permalink_el.get_attribute("href") or ""
                if permalink.startswith("https://old.reddit.com"):
                    permalink = permalink.replace("https://old.reddit.com", "")
                elif permalink.startswith("https://reddit.com"):
                    permalink = permalink.replace("https://reddit.com", "")

            # Get score
            score_el = await element.query_selector("div.score.unvoted")
            score_text = await score_el.get_attribute("title") if score_el else "0"
            try:
                score = int(score_text) if score_text else 0
            except ValueError:
                score = 0

            # Get comment count
            comments_el = await element.query_selector("a.comments")
            comments_text = await comments_el.inner_text() if comments_el else "0"
            num_match = re.search(r"(\d+)", comments_text)
            num_comments = int(num_match.group(1)) if num_match else 0

            # Get timestamp
            time_el = await element.query_selector("time")
            timestamp_str = await time_el.get_attribute("datetime") if time_el else None
            if timestamp_str:
                # Parse ISO format datetime
                created_utc = datetime.fromisoformat(
                    timestamp_str.replace("Z", "+00:00")
                ).replace(tzinfo=None)
            else:
                created_utc = datetime.now()

            # Check if it's a self post and get selftext
            selftext = ""
            is_self = await element.get_attribute("data-domain")
            if is_self and is_self.startswith("self."):
                # Need to fetch the full post to get selftext
                # For now, leave empty - will be fetched when needed
                pass

            return RedditPost(
                id=post_id,
                subreddit=subreddit_name,
                title=title,
                author=author,
                url=url,
                selftext=selftext,
                created_utc=created_utc,
                score=score,
                num_comments=num_comments,
                permalink=permalink,
            )

        except Exception:
            return None

    async def _parse_comment_element(
        self, element, post_id: str, subreddit_name: str
    ) -> RedditComment | None:
        """Parse a comment element into a RedditComment model."""
        try:
            # Get comment ID from data-fullname attribute (format: t1_xxxxx)
            fullname = await element.get_attribute("data-fullname")
            comment_id = fullname.replace("t1_", "") if fullname else ""

            if not comment_id:
                return None

            # Get author
            author_el = await element.query_selector("a.author")
            author = await author_el.inner_text() if author_el else "[deleted]"

            # Get body
            body_el = await element.query_selector("div.md")
            body = await body_el.inner_text() if body_el else ""

            # Get score
            score_el = await element.query_selector("span.score.unvoted")
            score_text = await score_el.inner_text() if score_el else "0"
            score_match = re.search(r"(-?\d+)", score_text)
            score = int(score_match.group(1)) if score_match else 0

            # Get parent ID
            parent_id = await element.get_attribute("data-parent-fullname") or f"t3_{post_id}"

            # Get timestamp
            time_el = await element.query_selector("time")
            timestamp_str = await time_el.get_attribute("datetime") if time_el else None
            if timestamp_str:
                created_utc = datetime.fromisoformat(
                    timestamp_str.replace("Z", "+00:00")
                ).replace(tzinfo=None)
            else:
                created_utc = datetime.now()

            # Get permalink
            permalink_el = await element.query_selector("a.bylink")
            permalink = ""
            if permalink_el:
                permalink = await permalink_el.get_attribute("href") or ""
                if permalink.startswith("https://old.reddit.com"):
                    permalink = permalink.replace("https://old.reddit.com", "")

            return RedditComment(
                id=comment_id,
                post_id=post_id,
                subreddit=subreddit_name,
                author=author,
                body=body,
                created_utc=created_utc,
                score=score,
                parent_id=parent_id,
                permalink=permalink,
            )

        except Exception:
            return None

    async def get_post_with_content(
        self, post_id: str, subreddit_name: str = ""
    ) -> RedditPost:
        """Fetch a post with its full selftext content.

        Args:
            post_id: The Reddit post ID
            subreddit_name: Optional subreddit name

        Returns:
            RedditPost with selftext populated
        """
        if not self._page:
            raise RuntimeError("Reddit client not connected. Call connect() first.")

        url = f"https://old.reddit.com/comments/{post_id}"
        await self._page.goto(url, wait_until="domcontentloaded")

        # Get subreddit from page
        if not subreddit_name:
            subreddit_el = await self._page.query_selector("span.subreddit")
            if subreddit_el:
                subreddit_text = await subreddit_el.inner_text()
                subreddit_name = subreddit_text.replace("r/", "").strip()

        # Get post info from the page
        post_el = await self._page.query_selector("div.thing.link")
        if not post_el:
            raise ValueError(f"Post not found: {post_id}")

        post = await self._parse_post_element(post_el, subreddit_name)
        if not post:
            raise ValueError(f"Failed to parse post: {post_id}")

        # Get selftext from the expando
        selftext_el = await self._page.query_selector("div.expando div.md")
        if selftext_el:
            post.selftext = await selftext_el.inner_text()

        return post

    async def __aenter__(self) -> "RedditClient":
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, *args) -> None:
        """Async context manager exit."""
        await self.close()
