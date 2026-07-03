"""Orchestrates turning an Article into either a real Medium post or a local draft.

Behaviour is deliberately conservative:

* No ``MEDIUM_INTEGRATION_TOKEN`` in the environment -> the article is never sent
  anywhere. A local draft artifact is written under ``drafts_dir`` for review.
* A token is present -> the article is really submitted to the Medium API. It is
  still submitted with whatever ``publish_status`` the article's frontmatter
  declares (default ``draft``, which Medium keeps private to the author) unless
  the caller explicitly overrides it — this tool never silently promotes a post
  to public.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from medium_publisher.api_client import MediumClient
from medium_publisher.article import Article

_SLUG_DISALLOWED = re.compile(r"[^a-z0-9]+")


def slugify(title: str) -> str:
    slug = _SLUG_DISALLOWED.sub("-", title.lower()).strip("-")
    return slug or "untitled"


@dataclass(frozen=True, slots=True)
class PublishResult:
    mode: str  # "published_remotely" | "drafted_locally"
    location: str  # Medium post URL, or local file path
    details: dict[str, object]


def publish_or_draft(
    article: Article,
    drafts_dir: Path,
    token: str | None,
    client_factory: type[MediumClient] = MediumClient,
) -> PublishResult:
    """Publish ``article`` to Medium if ``token`` is supplied, else stage it locally."""
    if token:
        client = client_factory(token)
        user = client.get_authenticated_user()
        response = client.create_post(author_id=user["id"], article=article)
        _write_receipt(drafts_dir / "published", article, response)
        return PublishResult(
            mode="published_remotely",
            location=response.get("url", ""),
            details=response,
        )

    path = _write_local_draft(drafts_dir / "pending", article)
    return PublishResult(
        mode="drafted_locally",
        location=str(path),
        details={"reason": "MEDIUM_INTEGRATION_TOKEN not set — nothing was sent to Medium"},
    )


def _write_local_draft(directory: Path, article: Article) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{slugify(article.title)}.json"
    path.write_text(
        json.dumps(
            {
                "staged_at": datetime.now(timezone.utc).isoformat(),
                "payload": article.to_api_payload(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return path


def _write_receipt(directory: Path, article: Article, response: dict[str, object]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{slugify(article.title)}.receipt.json"
    path.write_text(
        json.dumps(
            {
                "published_at": datetime.now(timezone.utc).isoformat(),
                "medium_response": response,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return path
