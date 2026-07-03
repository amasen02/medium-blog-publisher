import io
import json
import unittest
import urllib.error
import urllib.request
from unittest.mock import patch

from medium_publisher.api_client import MediumClient
from medium_publisher.article import Article
from medium_publisher.exceptions import MediumAPIError


class FakeHTTPResponse(io.BytesIO):
    def __enter__(self) -> "FakeHTTPResponse":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


def fake_response(payload: dict) -> FakeHTTPResponse:
    return FakeHTTPResponse(json.dumps(payload).encode("utf-8"))


class MediumClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = MediumClient(integration_token="secret-token")

    def test_rejects_empty_token(self) -> None:
        with self.assertRaises(ValueError):
            MediumClient(integration_token="")

    @patch("urllib.request.urlopen")
    def test_get_authenticated_user_sends_bearer_auth_and_parses_data(self, mock_urlopen) -> None:
        mock_urlopen.return_value = fake_response({"data": {"id": "user123", "username": "ama"}})

        user = self.client.get_authenticated_user()

        self.assertEqual(user, {"id": "user123", "username": "ama"})
        sent_request: urllib.request.Request = mock_urlopen.call_args.args[0]
        self.assertEqual(sent_request.full_url, "https://api.medium.com/v1/me")
        self.assertEqual(sent_request.get_method(), "GET")
        self.assertEqual(sent_request.get_header("Authorization"), "Bearer secret-token")

    @patch("urllib.request.urlopen")
    def test_create_post_sends_article_payload_to_correct_url(self, mock_urlopen) -> None:
        mock_urlopen.return_value = fake_response(
            {"data": {"id": "post1", "url": "https://medium.com/@ama/post1"}}
        )
        article = Article(title="Hello", body="World", tags=("dotnet",))

        result = self.client.create_post(author_id="user123", article=article)

        self.assertEqual(result["url"], "https://medium.com/@ama/post1")
        sent_request: urllib.request.Request = mock_urlopen.call_args.args[0]
        self.assertEqual(sent_request.full_url, "https://api.medium.com/v1/users/user123/posts")
        self.assertEqual(sent_request.get_method(), "POST")
        sent_body = json.loads(sent_request.data.decode("utf-8"))
        self.assertEqual(sent_body["title"], "Hello")
        self.assertEqual(sent_body["tags"], ["dotnet"])

    @patch("urllib.request.urlopen")
    def test_http_error_is_wrapped_with_medium_error_message(self, mock_urlopen) -> None:
        error_body = json.dumps({"errors": [{"message": "Invalid integration token"}]}).encode()
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://api.medium.com/v1/me",
            code=401,
            msg="Unauthorized",
            hdrs=None,
            fp=io.BytesIO(error_body),
        )

        with self.assertRaises(MediumAPIError) as ctx:
            self.client.get_authenticated_user()

        self.assertEqual(ctx.exception.status_code, 401)
        self.assertIn("Invalid integration token", ctx.exception.message)

    @patch("urllib.request.urlopen")
    def test_http_error_with_non_json_body_falls_back_to_raw_text(self, mock_urlopen) -> None:
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://api.medium.com/v1/me",
            code=500,
            msg="Internal Server Error",
            hdrs=None,
            fp=io.BytesIO(b"<html>gateway error</html>"),
        )

        with self.assertRaises(MediumAPIError) as ctx:
            self.client.get_authenticated_user()

        self.assertEqual(ctx.exception.status_code, 500)
        self.assertIn("gateway error", ctx.exception.message)

    @patch("urllib.request.urlopen")
    def test_url_error_is_wrapped_with_status_zero(self, mock_urlopen) -> None:
        mock_urlopen.side_effect = urllib.error.URLError("connection refused")

        with self.assertRaises(MediumAPIError) as ctx:
            self.client.get_authenticated_user()

        self.assertEqual(ctx.exception.status_code, 0)
        self.assertIn("connection refused", ctx.exception.message)


if __name__ == "__main__":
    unittest.main()
