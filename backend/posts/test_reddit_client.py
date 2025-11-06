"""
Tests for Reddit API client.
"""

import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch
from posts.reddit_client import RedditAPIClient, RedditAPIError


class TestRedditAPIClient:
    """Tests for RedditAPIClient"""

    def test_client_initialization(self):
        """Test client initialization with access token"""
        client = RedditAPIClient("test_access_token")
        assert client.access_token == "test_access_token"
        assert "Bearer test_access_token" in client.headers["Authorization"]

    def test_parse_reddit_post_data_text_post(self):
        """Test parsing a text post"""
        reddit_data = {
            "kind": "t3",
            "data": {
                "name": "t3_abc123",
                "title": "Test Post Title",
                "selftext": "This is the post content",
                "author": "test_user",
                "subreddit": "python",
                "is_self": True,
                "url": "https://reddit.com/r/python/comments/abc123",
                "thumbnail": "",
                "score": 100,
                "num_comments": 25,
                "created_utc": 1640000000,
                "is_video": False,
                "is_gallery": False,
            },
        }

        parsed = RedditAPIClient.parse_reddit_post_data(reddit_data)

        assert parsed is not None
        assert parsed["reddit_post_id"] == "t3_abc123"
        assert parsed["title"] == "Test Post Title"
        assert parsed["content"] == "This is the post content"
        assert parsed["author"] == "test_user"
        assert parsed["subreddit"] == "python"
        assert parsed["post_type"] == "text"
        assert parsed["score"] == 100
        assert parsed["num_comments"] == 25

    def test_parse_reddit_post_data_link_post(self):
        """Test parsing a link post"""
        reddit_data = {
            "kind": "t3",
            "data": {
                "name": "t3_link123",
                "title": "Interesting Article",
                "selftext": "",
                "author": "link_user",
                "subreddit": "news",
                "is_self": False,
                "url": "https://example.com/article",
                "thumbnail": "https://example.com/thumb.jpg",
                "score": 500,
                "num_comments": 150,
                "created_utc": 1640000000,
                "is_video": False,
                "is_gallery": False,
            },
        }

        parsed = RedditAPIClient.parse_reddit_post_data(reddit_data)

        assert parsed is not None
        assert parsed["post_type"] == "link"
        assert parsed["url"] == "https://example.com/article"
        assert parsed["thumbnail"] == "https://example.com/thumb.jpg"

    def test_parse_reddit_post_data_video_post(self):
        """Test parsing a video post"""
        reddit_data = {
            "kind": "t3",
            "data": {
                "name": "t3_video123",
                "title": "Cool Video",
                "selftext": "",
                "author": "video_user",
                "subreddit": "videos",
                "is_self": False,
                "url": "https://v.redd.it/abc123",
                "thumbnail": "",
                "score": 1000,
                "num_comments": 200,
                "created_utc": 1640000000,
                "is_video": True,
                "is_gallery": False,
            },
        }

        parsed = RedditAPIClient.parse_reddit_post_data(reddit_data)

        assert parsed is not None
        assert parsed["post_type"] == "video"

    def test_parse_reddit_post_data_image_post(self):
        """Test parsing an image post"""
        reddit_data = {
            "kind": "t3",
            "data": {
                "name": "t3_image123",
                "title": "Cute Cat Picture",
                "selftext": "",
                "author": "image_user",
                "subreddit": "aww",
                "is_self": False,
                "url": "https://i.redd.it/image.jpg",
                "post_hint": "image",
                "thumbnail": "https://i.redd.it/thumb.jpg",
                "score": 5000,
                "num_comments": 300,
                "created_utc": 1640000000,
                "is_video": False,
                "is_gallery": False,
            },
        }

        parsed = RedditAPIClient.parse_reddit_post_data(reddit_data)

        assert parsed is not None
        assert parsed["post_type"] == "image"

    def test_parse_reddit_post_data_filters_default_thumbnails(self):
        """Test that default thumbnails are filtered out"""
        for thumb in ["self", "default", "nsfw", "spoiler", ""]:
            reddit_data = {
                "kind": "t3",
                "data": {
                    "name": "t3_test",
                    "title": "Test",
                    "selftext": "",
                    "author": "test",
                    "subreddit": "test",
                    "is_self": True,
                    "url": "",
                    "thumbnail": thumb,
                    "score": 0,
                    "num_comments": 0,
                    "created_utc": 1640000000,
                    "is_video": False,
                    "is_gallery": False,
                },
            }

            parsed = RedditAPIClient.parse_reddit_post_data(reddit_data)
            assert parsed["thumbnail"] == ""

    def test_parse_reddit_post_data_skips_comments(self):
        """Test that comments (t1) are skipped"""
        comment_data = {
            "kind": "t1",
            "data": {
                "name": "t1_comment123",
                "body": "This is a comment",
                "author": "commenter",
            },
        }

        parsed = RedditAPIClient.parse_reddit_post_data(comment_data)
        assert parsed is None

    def test_parse_reddit_post_data_handles_deleted_author(self):
        """Test handling deleted author"""
        reddit_data = {
            "kind": "t3",
            "data": {
                "name": "t3_deleted",
                "title": "Deleted Post",
                "selftext": "",
                "author": "[deleted]",
                "subreddit": "test",
                "is_self": True,
                "url": "",
                "thumbnail": "",
                "score": 0,
                "num_comments": 0,
                "created_utc": 1640000000,
                "is_video": False,
                "is_gallery": False,
            },
        }

        parsed = RedditAPIClient.parse_reddit_post_data(reddit_data)
        assert parsed is not None
        assert parsed["author"] == "[deleted]"

    def test_parse_reddit_post_data_missing_required_fields(self):
        """Test handling missing required fields"""
        # Missing title
        reddit_data = {
            "kind": "t3",
            "data": {
                "name": "t3_notitle",
                "selftext": "",
                "author": "test",
                "subreddit": "test",
                "created_utc": 1640000000,
            },
        }

        parsed = RedditAPIClient.parse_reddit_post_data(reddit_data)
        assert parsed is None

    @patch("posts.reddit_client.requests.get")
    def test_fetch_saved_posts_success(self, mock_get):
        """Test fetching saved posts successfully"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "children": [
                    {
                        "kind": "t3",
                        "data": {
                            "name": "t3_post1",
                            "title": "Post 1",
                            "selftext": "Content 1",
                            "author": "user1",
                            "subreddit": "test",
                            "is_self": True,
                            "url": "",
                            "thumbnail": "",
                            "score": 10,
                            "num_comments": 5,
                            "created_utc": 1640000000,
                            "is_video": False,
                            "is_gallery": False,
                        },
                    }
                ],
                "after": "t3_next",
            }
        }
        mock_get.return_value = mock_response

        client = RedditAPIClient("test_token")
        result = client.fetch_saved_posts("testuser", limit=100)

        assert result is not None
        assert len(result["items"]) == 1
        assert result["after"] == "t3_next"
        assert result["has_more"] is True
        assert result["items"][0]["title"] == "Post 1"

    @patch("posts.reddit_client.requests.get")
    def test_fetch_saved_posts_with_pagination(self, mock_get):
        """Test fetching saved posts with pagination cursor"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {"children": [], "after": None}
        }
        mock_get.return_value = mock_response

        client = RedditAPIClient("test_token")
        result = client.fetch_saved_posts("testuser", limit=100, after="t3_cursor")

        # Verify pagination cursor was passed
        call_args = mock_get.call_args
        assert call_args[1]["params"]["after"] == "t3_cursor"

    @patch("posts.reddit_client.requests.get")
    def test_fetch_saved_posts_no_more_pages(self, mock_get):
        """Test fetching when no more pages exist"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {"children": [], "after": None}
        }
        mock_get.return_value = mock_response

        client = RedditAPIClient("test_token")
        result = client.fetch_saved_posts("testuser")

        assert result["has_more"] is False
        assert result["after"] is None
        assert len(result["items"]) == 0

    @patch("posts.reddit_client.requests.get")
    def test_fetch_saved_posts_unauthorized(self, mock_get):
        """Test handling 401 unauthorized"""
        mock_response = Mock()
        mock_response.status_code = 401
        mock_get.return_value = mock_response

        client = RedditAPIClient("invalid_token")

        with pytest.raises(RedditAPIError, match="Unauthorized"):
            client.fetch_saved_posts("testuser")

    @patch("posts.reddit_client.requests.get")
    @patch("posts.reddit_client.time.sleep")
    def test_fetch_saved_posts_rate_limited_with_retry(self, mock_sleep, mock_get):
        """Test handling rate limiting with retry"""
        # First request returns 429, second succeeds
        mock_response_429 = Mock()
        mock_response_429.status_code = 429

        mock_response_200 = Mock()
        mock_response_200.status_code = 200
        mock_response_200.json.return_value = {
            "data": {"children": [], "after": None}
        }

        mock_get.side_effect = [mock_response_429, mock_response_200]

        client = RedditAPIClient("test_token")
        result = client.fetch_saved_posts("testuser")

        assert result is not None
        assert mock_get.call_count == 2
        assert mock_sleep.called

    @patch("posts.reddit_client.requests.get")
    def test_fetch_saved_posts_max_retries_exceeded(self, mock_get):
        """Test failing after max retries"""
        mock_response = Mock()
        mock_response.status_code = 429
        mock_get.return_value = mock_response

        client = RedditAPIClient("test_token")

        with pytest.raises(RedditAPIError, match="Rate limit exceeded"):
            client.fetch_saved_posts("testuser")

    @patch("posts.reddit_client.requests.get")
    def test_get_post_details_success(self, mock_get):
        """Test getting single post details"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "children": [
                    {
                        "kind": "t3",
                        "data": {
                            "name": "t3_abc123",
                            "title": "Test Post",
                            "selftext": "Content",
                            "author": "user",
                            "subreddit": "test",
                            "is_self": True,
                            "url": "",
                            "thumbnail": "",
                            "score": 10,
                            "num_comments": 5,
                            "created_utc": 1640000000,
                            "is_video": False,
                            "is_gallery": False,
                        },
                    }
                ]
            }
        }
        mock_get.return_value = mock_response

        client = RedditAPIClient("test_token")
        result = client.get_post_details("abc123")

        assert result is not None
        assert result["title"] == "Test Post"

    @patch("posts.reddit_client.requests.get")
    def test_get_post_details_not_found(self, mock_get):
        """Test getting post that doesn't exist"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {"children": []}}
        mock_get.return_value = mock_response

        client = RedditAPIClient("test_token")
        result = client.get_post_details("nonexistent")

        assert result is None
