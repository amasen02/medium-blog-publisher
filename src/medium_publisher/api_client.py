"""Thin client for Medium's official REST API.

Reference: https://github.com/Medium/medium-api-docs
Only the two endpoints this tool needs are implemented: fetching the
authenticated user and creating a post under that user. No third-party HTTP
library is used — the standard library's ``urllib`` is sufficient for two
JSON endpoints and keeps this package dependency-free.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from medium_publisher.article import Article
from medium_publisher.exceptions import MediumAPIError

DEFAULT_BASE_URL = "https://api.medium.com/v1"
REQUEST_TIMEOUT_SECONDS = 30


class MediumClient:
    """A minimal, synchronous client for the Medium API."""

    def __init__(self, integration_token: str, base_url: str = DEFAULT_BASE_URL) -> None:
        if not integration_token:
            raise ValueError("integration_token must not be empty")
        self._token = integration_token
        self._base_url = base_url.rstrip("/")

    def get_authenticated_user(self) -> dict[str, Any]:
        """Return the Medium user identified by the integration token.

        See https://github.com/Medium/medium-api-docs#31-users
        """
        return self._request("GET", "/me")

    def create_post(self, author_id: str, article: Article) -> dict[str, Any]:
        """Create a post under ``author_id`` and return Medium's response payload.

        See https://github.com/Medium/medium-api-docs#33-posts
        """
        return self._request(
            "POST",
            f"/users/{author_id}/posts",
            body=article.to_api_payload(),
        )

    def _request(self, method: str, path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        request = urllib.request.Request(
            url=url,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
                "Accept": "application/json",
                "Accept-Charset": "utf-8",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            error_body = error.read().decode("utf-8", errors="replace")
            message = _extract_error_message(error_body)
            raise MediumAPIError(status_code=error.code, message=message) from error
        except urllib.error.URLError as error:
            raise MediumAPIError(status_code=0, message=str(error.reason)) from error

        return payload.get("data", payload)


def _extract_error_message(raw_body: str) -> str:
    try:
        parsed = json.loads(raw_body)
    except json.JSONDecodeError:
        return raw_body or "no error body returned"
    errors = parsed.get("errors")
    if errors:
        return "; ".join(item.get("message", str(item)) for item in errors)
    return raw_body
