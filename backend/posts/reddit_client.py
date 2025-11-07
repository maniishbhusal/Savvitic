"""
Reddit API client for fetching saved posts.
Handles rate limiting, pagination, and error handling.
"""

import logging
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class RedditAPIError(Exception):
    """Custom exception for Reddit API errors"""

    pass


class RedditAPIClient:
    """
    Client for interacting with Reddit API to fetch saved posts.
    Implements rate limiting and exponential backoff.
    """

    BASE_URL = "https://oauth.reddit.com"
    USER_AGENT = "Savvitic/1.0.0"
    RATE_LIMIT_DELAY = 1.0  # Delay between requests in seconds (60 req/min)
    MAX_RETRIES = 3
    INITIAL_BACKOFF = 2  # Initial backoff delay in seconds

    def __init__(self, access_token: str):
        """
        Initialize Reddit API client.

        Args:
            access_token: Reddit OAuth access token
        """
        self.access_token = access_token
        self.headers = {
            "Authorization": f"Bearer {access_token}",
            "User-Agent": self.USER_AGENT,
        }
        self.last_request_time = 0

    def _rate_limit(self):
        """Implement rate limiting between requests"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.RATE_LIMIT_DELAY:
            sleep_time = self.RATE_LIMIT_DELAY - elapsed
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        self.last_request_time = time.time()

    def _make_request(
        self, endpoint: str, params: Optional[Dict] = None, retry_count: int = 0
    ) -> Dict:
        """
        Make a request to Reddit API with exponential backoff.

        Args:
            endpoint: API endpoint (e.g., '/user/username/saved')
            params: Query parameters
            retry_count: Current retry attempt

        Returns:
            JSON response data

        Raises:
            RedditAPIError: If request fails after all retries
        """
        self._rate_limit()

        url = f"{self.BASE_URL}{endpoint}"

        try:
            logger.debug(f"Making request to {endpoint} with params: {params}")
            response = requests.get(
                url, headers=self.headers, params=params, timeout=30
            )

            # Handle rate limiting (429)
            if response.status_code == 429:
                if retry_count >= self.MAX_RETRIES:
                    raise RedditAPIError(
                        f"Rate limit exceeded after {self.MAX_RETRIES} retries"
                    )

                # Exponential backoff
                backoff_time = self.INITIAL_BACKOFF * (2**retry_count)
                logger.warning(
                    f"Rate limited by Reddit. Retrying in {backoff_time} seconds..."
                )
                time.sleep(backoff_time)
                return self._make_request(endpoint, params, retry_count + 1)

            # Handle unauthorized (401)
            if response.status_code == 401:
                raise RedditAPIError(
                    "Unauthorized: Access token may be expired or invalid"
                )

            # Handle other errors
            if response.status_code != 200:
                logger.error(
                    f"Reddit API error: {response.status_code} - {response.text}"
                )
                raise RedditAPIError(
                    f"Reddit API returned status {response.status_code}"
                )

            return response.json()

        except requests.exceptions.Timeout:
            if retry_count >= self.MAX_RETRIES:
                raise RedditAPIError("Request timeout after retries")

            backoff_time = self.INITIAL_BACKOFF * (2**retry_count)
            logger.warning(f"Request timeout. Retrying in {backoff_time} seconds...")
            time.sleep(backoff_time)
            return self._make_request(endpoint, params, retry_count + 1)

        except requests.exceptions.RequestException as e:
            logger.error(f"Request exception: {str(e)}", exc_info=True)
            raise RedditAPIError(f"Network error: {str(e)}")

    def fetch_saved_posts(
        self, username: str, limit: int = 100, after: Optional[str] = None
    ) -> Dict:
        """
        Fetch saved posts for a user.

        Args:
            username: Reddit username
            limit: Number of posts to fetch (max 100 per request)
            after: Pagination cursor (fullname of last item)

        Returns:
            Dict containing:
                - items: List of parsed post data
                - after: Pagination cursor for next page
                - has_more: Boolean indicating if more posts exist

        Raises:
            RedditAPIError: If request fails
        """
        endpoint = f"/user/{username}/saved"
        params = {"limit": min(limit, 100), "raw_json": 1}

        if after:
            params["after"] = after

        try:
            data = self._make_request(endpoint, params)

            # Parse response
            posts_data = data.get("data", {})
            children = posts_data.get("children", [])
            after_cursor = posts_data.get("after")

            # Parse each post
            parsed_posts = []
            for child in children:
                try:
                    parsed_post = self.parse_reddit_post_data(child)
                    if parsed_post:
                        parsed_posts.append(parsed_post)
                except Exception as e:
                    logger.warning(f"Failed to parse post: {str(e)}", exc_info=True)
                    continue

            logger.info(
                f"Fetched {len(parsed_posts)} saved posts for user {username}"
            )

            return {
                "items": parsed_posts,
                "after": after_cursor,
                "has_more": after_cursor is not None,
            }

        except RedditAPIError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error fetching saved posts: {str(e)}", exc_info=True)
            raise RedditAPIError(f"Failed to fetch saved posts: {str(e)}")

    def get_post_details(self, post_id: str) -> Optional[Dict]:
        """
        Get details for a single post.

        Args:
            post_id: Reddit post ID (without t3_ prefix)

        Returns:
            Parsed post data or None if not found

        Raises:
            RedditAPIError: If request fails
        """
        # Ensure post_id has t3_ prefix
        if not post_id.startswith("t3_"):
            post_id = f"t3_{post_id}"

        endpoint = f"/api/info"
        params = {"id": post_id}

        try:
            data = self._make_request(endpoint, params)
            children = data.get("data", {}).get("children", [])

            if not children:
                logger.warning(f"Post {post_id} not found")
                return None

            return self.parse_reddit_post_data(children[0])

        except RedditAPIError:
            raise
        except Exception as e:
            logger.error(f"Error fetching post details: {str(e)}", exc_info=True)
            raise RedditAPIError(f"Failed to fetch post details: {str(e)}")

    @staticmethod
    def parse_reddit_post_data(reddit_json: Dict) -> Optional[Dict]:
        """
        Parse Reddit API JSON response into our format.

        Args:
            reddit_json: Raw Reddit API post data

        Returns:
            Dict with parsed post data or None if invalid
        """
        try:
            post_data = reddit_json.get("data", {})
            kind = reddit_json.get("kind", "")

            # Only process posts (t3_), not comments (t1_)
            if kind != "t3":
                logger.debug(f"Skipping non-post item: {kind}")
                return None

            # Determine post type
            post_type = "text"
            if post_data.get("is_video"):
                post_type = "video"
            elif post_data.get("is_gallery"):
                post_type = "gallery"
            elif post_data.get("post_hint") == "image":
                post_type = "image"
            elif post_data.get("url") and not post_data.get("is_self"):
                post_type = "link"

            # Get thumbnail (filter out default icons)
            thumbnail = post_data.get("thumbnail", "")
            if thumbnail in ["self", "default", "nsfw", "spoiler", ""]:
                thumbnail = ""

            # Parse created timestamp
            created_utc = post_data.get("created_utc", 0)
            reddit_created_at = datetime.fromtimestamp(created_utc, tz=timezone.utc)

            parsed = {
                "reddit_post_id": post_data.get("name", ""),  # Full ID like 't3_abc123'
                "title": post_data.get("title", ""),
                "content": post_data.get("selftext", ""),
                "author": post_data.get("author", "[deleted]"),
                "subreddit": post_data.get("subreddit", ""),
                "post_type": post_type,
                "url": post_data.get("url", ""),
                "thumbnail": thumbnail,
                "score": post_data.get("score", 0),
                "num_comments": post_data.get("num_comments", 0),
                "reddit_created_at": reddit_created_at,
            }

            # Validate required fields
            if not parsed["reddit_post_id"] or not parsed["title"]:
                logger.warning("Post missing required fields, skipping")
                return None

            return parsed

        except Exception as e:
            logger.error(f"Error parsing post data: {str(e)}", exc_info=True)
            return None
