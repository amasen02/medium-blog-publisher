"""Article model and the Markdown-with-frontmatter format this tool reads."""

from __future__ import annotations

from dataclasses import dataclass, field

from medium_publisher.exceptions import ArticleParseError

FRONTMATTER_DELIMITER = "---"
MAX_TAGS = 5  # Medium's API rejects more than 5 tags per post.

VALID_CONTENT_FORMATS = frozenset({"markdown", "html"})
VALID_PUBLISH_STATUSES = frozenset({"public", "draft", "unlisted"})
VALID_LICENSES = frozenset(
    {"all-rights-reserved", "cc-40-by", "cc-40-by-sa", "cc-40-by-nd", "cc-40-by-nc",
     "cc-40-by-nc-nd", "cc-40-by-nc-sa", "cc-40-zero", "public-domain"}
)


@dataclass(frozen=True, slots=True)
class Article:
    """A single post, parsed from a Markdown file with a frontmatter header.

    Mirrors the fields Medium's ``POST /v1/users/{authorId}/posts`` endpoint accepts
    (see https://github.com/Medium/medium-api-docs#creating-a-post).
    """

    title: str
    body: str
    subtitle: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)
    canonical_url: str = ""
    content_format: str = "markdown"
    publish_status: str = "draft"
    license: str = "all-rights-reserved"
    notify_followers: bool = False

    def to_api_payload(self) -> dict[str, object]:
        """Build the JSON body for Medium's create-post endpoint."""
        content = self.body
        if self.content_format == "markdown" and self.subtitle:
            content = f"## {self.subtitle}\n\n{self.body}"
        payload: dict[str, object] = {
            "title": self.title,
            "contentFormat": self.content_format,
            "content": content,
            "publishStatus": self.publish_status,
            "license": self.license,
            "notifyFollowers": self.notify_followers,
        }
        if self.tags:
            payload["tags"] = list(self.tags)
        if self.canonical_url:
            payload["canonicalUrl"] = self.canonical_url
        return payload


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split ``text`` into a flat key/value frontmatter block and the remaining body.

    Supports a deliberately small subset of YAML — scalar ``key: value`` lines only,
    between two ``---`` delimiter lines. This is not a general YAML parser; nested
    structures and multi-line scalars are not supported. Empty lines and lines
    starting with ``#`` inside the frontmatter block are ignored.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != FRONTMATTER_DELIMITER:
        raise ArticleParseError(
            f"article must start with a '{FRONTMATTER_DELIMITER}' frontmatter block"
        )

    closing_index = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == FRONTMATTER_DELIMITER:
            closing_index = index
            break
    if closing_index is None:
        raise ArticleParseError(
            f"frontmatter block is not closed with a second '{FRONTMATTER_DELIMITER}' line"
        )

    frontmatter: dict[str, str] = {}
    for line in lines[1:closing_index]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            raise ArticleParseError(f"malformed frontmatter line (expected 'key: value'): {line!r}")
        key, _, value = stripped.partition(":")
        frontmatter[key.strip()] = value.strip()

    body = "\n".join(lines[closing_index + 1 :]).strip("\n")
    return frontmatter, body


def _parse_tags(raw: str) -> tuple[str, ...]:
    tags = tuple(tag.strip() for tag in raw.split(",") if tag.strip())
    if len(tags) > MAX_TAGS:
        raise ArticleParseError(
            f"Medium accepts at most {MAX_TAGS} tags per post, got {len(tags)}: {tags}"
        )
    return tags


def _parse_bool(raw: str) -> bool:
    return raw.strip().lower() in {"true", "yes", "1"}


def parse_article(text: str) -> Article:
    """Parse the full contents of a ``.md`` file into an :class:`Article`."""
    frontmatter, body = _parse_frontmatter(text)

    title = frontmatter.get("title", "").strip()
    if not title:
        raise ArticleParseError("frontmatter is missing required key 'title'")
    if not body:
        raise ArticleParseError("article body is empty")

    content_format = frontmatter.get("content_format", "markdown").strip().lower()
    if content_format not in VALID_CONTENT_FORMATS:
        raise ArticleParseError(
            f"content_format must be one of {sorted(VALID_CONTENT_FORMATS)}, got {content_format!r}"
        )

    publish_status = frontmatter.get("publish_status", "draft").strip().lower()
    if publish_status not in VALID_PUBLISH_STATUSES:
        raise ArticleParseError(
            f"publish_status must be one of {sorted(VALID_PUBLISH_STATUSES)}, got {publish_status!r}"
        )

    license_ = frontmatter.get("license", "all-rights-reserved").strip().lower()
    if license_ not in VALID_LICENSES:
        raise ArticleParseError(f"license must be one of {sorted(VALID_LICENSES)}, got {license_!r}")

    return Article(
        title=title,
        body=body,
        subtitle=frontmatter.get("subtitle", "").strip(),
        tags=_parse_tags(frontmatter.get("tags", "")),
        canonical_url=frontmatter.get("canonical_url", "").strip(),
        content_format=content_format,
        publish_status=publish_status,
        license=license_,
        notify_followers=_parse_bool(frontmatter.get("notify_followers", "false")),
    )


def parse_article_file(path: str) -> Article:
    """Read and parse an article file at ``path``."""
    with open(path, encoding="utf-8") as handle:
        return parse_article(handle.read())
