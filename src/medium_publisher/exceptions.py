"""Exceptions raised by medium_publisher."""

from __future__ import annotations


class MediumPublisherError(Exception):
    """Base class for every error this package raises."""


class ArticleParseError(MediumPublisherError):
    """The source Markdown file could not be parsed into an Article."""


class MediumAPIError(MediumPublisherError):
    """The Medium API rejected a request or returned an unexpected response."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        self.message = message
        super().__init__(f"Medium API error {status_code}: {message}")
