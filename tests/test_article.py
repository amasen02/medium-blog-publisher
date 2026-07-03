import unittest

from medium_publisher.article import Article, parse_article
from medium_publisher.exceptions import ArticleParseError

VALID_ARTICLE = """---
title: How DupeSweep Hashes Only What's Worth Hashing
subtitle: A three-stage funnel for fast duplicate detection
tags: dotnet, cli, performance
canonical_url: https://github.com/amasen02/dupesweep
publish_status: draft
---
This is the body of the article.

It has multiple paragraphs.
"""


class ParseArticleTests(unittest.TestCase):
    def test_parses_all_frontmatter_fields(self) -> None:
        article = parse_article(VALID_ARTICLE)

        self.assertEqual(article.title, "How DupeSweep Hashes Only What's Worth Hashing")
        self.assertEqual(article.subtitle, "A three-stage funnel for fast duplicate detection")
        self.assertEqual(article.tags, ("dotnet", "cli", "performance"))
        self.assertEqual(article.canonical_url, "https://github.com/amasen02/dupesweep")
        self.assertEqual(article.publish_status, "draft")
        self.assertIn("multiple paragraphs", article.body)

    def test_defaults_when_optional_fields_absent(self) -> None:
        text = "---\ntitle: Minimal Article\n---\nJust a body.\n"

        article = parse_article(text)

        self.assertEqual(article.subtitle, "")
        self.assertEqual(article.tags, ())
        self.assertEqual(article.content_format, "markdown")
        self.assertEqual(article.publish_status, "draft")
        self.assertEqual(article.license, "all-rights-reserved")
        self.assertFalse(article.notify_followers)

    def test_missing_opening_delimiter_raises(self) -> None:
        with self.assertRaises(ArticleParseError):
            parse_article("title: no leading delimiter\n---\nbody\n")

    def test_unclosed_frontmatter_raises(self) -> None:
        with self.assertRaises(ArticleParseError):
            parse_article("---\ntitle: unclosed\nbody without closing delimiter\n")

    def test_missing_title_raises(self) -> None:
        with self.assertRaises(ArticleParseError):
            parse_article("---\nsubtitle: no title here\n---\nbody\n")

    def test_empty_body_raises(self) -> None:
        with self.assertRaises(ArticleParseError):
            parse_article("---\ntitle: Has Title\n---\n\n")

    def test_too_many_tags_raises(self) -> None:
        text = "---\ntitle: T\ntags: a,b,c,d,e,f\n---\nbody\n"

        with self.assertRaises(ArticleParseError):
            parse_article(text)

    def test_invalid_publish_status_raises(self) -> None:
        text = "---\ntitle: T\npublish_status: not-a-status\n---\nbody\n"

        with self.assertRaises(ArticleParseError):
            parse_article(text)

    def test_malformed_line_raises(self) -> None:
        text = "---\nthis line has no colon\n---\nbody\n"

        with self.assertRaises(ArticleParseError):
            parse_article(text)


class ArticlePayloadTests(unittest.TestCase):
    def test_to_api_payload_includes_subtitle_as_heading(self) -> None:
        article = Article(title="T", body="Body text.", subtitle="Sub")

        payload = article.to_api_payload()

        self.assertEqual(payload["content"], "## Sub\n\nBody text.")
        self.assertEqual(payload["title"], "T")
        self.assertEqual(payload["contentFormat"], "markdown")
        self.assertEqual(payload["publishStatus"], "draft")
        self.assertNotIn("tags", payload)
        self.assertNotIn("canonicalUrl", payload)

    def test_to_api_payload_includes_tags_and_canonical_url_when_set(self) -> None:
        article = Article(
            title="T",
            body="Body.",
            tags=("dotnet", "cli"),
            canonical_url="https://example.com/post",
        )

        payload = article.to_api_payload()

        self.assertEqual(payload["tags"], ["dotnet", "cli"])
        self.assertEqual(payload["canonicalUrl"], "https://example.com/post")

    def test_html_content_format_does_not_inject_markdown_heading(self) -> None:
        article = Article(title="T", body="<p>Body</p>", subtitle="Sub", content_format="html")

        payload = article.to_api_payload()

        self.assertEqual(payload["content"], "<p>Body</p>")


if __name__ == "__main__":
    unittest.main()
