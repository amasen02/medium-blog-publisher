"""Command-line entry point: ``python -m medium_publisher <command> ...``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from medium_publisher.article import parse_article_file
from medium_publisher.config import DEFAULT_DRAFTS_DIR, get_integration_token
from medium_publisher.exceptions import MediumPublisherError
from medium_publisher.publisher import publish_or_draft


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="medium_publisher")
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser(
        "validate", help="parse an article file and report errors without sending anything"
    )
    validate_parser.add_argument("article", help="path to a Markdown article file")

    publish_parser = subparsers.add_parser(
        "publish",
        help="publish an article to Medium (requires MEDIUM_INTEGRATION_TOKEN), "
        "or stage a local draft if no token is set",
    )
    publish_parser.add_argument("article", help="path to a Markdown article file")
    publish_parser.add_argument(
        "--drafts-dir",
        default=DEFAULT_DRAFTS_DIR,
        help=f"directory for local draft/receipt artifacts (default: {DEFAULT_DRAFTS_DIR})",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        article = parse_article_file(args.article)
    except (MediumPublisherError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if args.command == "validate":
        print(f"OK: '{article.title}' ({len(article.body)} body characters, tags={list(article.tags)})")
        return 0

    token = get_integration_token()
    try:
        result = publish_or_draft(article, drafts_dir=Path(args.drafts_dir), token=token)
    except MediumPublisherError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if result.mode == "published_remotely":
        print(f"published to Medium: {result.location}")
    else:
        print(f"no MEDIUM_INTEGRATION_TOKEN set - drafted locally at {result.location}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
