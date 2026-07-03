import json
import tempfile
import unittest
from pathlib import Path

from medium_publisher.article import Article
from medium_publisher.publisher import publish_or_draft, slugify


class FakeMediumClient:
    """Stands in for MediumClient so publisher tests never touch the network."""

    created_posts: list[tuple[str, Article]] = []

    def __init__(self, token: str) -> None:
        self.token = token

    def get_authenticated_user(self) -> dict[str, str]:
        return {"id": "user-42", "username": "ama"}

    def create_post(self, author_id: str, article: Article) -> dict[str, str]:
        FakeMediumClient.created_posts.append((author_id, article))
        return {"id": "post-99", "url": "https://medium.com/@ama/post-99", "publishStatus": article.publish_status}


class SlugifyTests(unittest.TestCase):
    def test_lowercases_and_hyphenates(self) -> None:
        self.assertEqual(slugify("How DupeSweep Hashes Files!"), "how-dupesweep-hashes-files")

    def test_falls_back_to_untitled_when_nothing_survives(self) -> None:
        self.assertEqual(slugify("!!!"), "untitled")


class PublishOrDraftTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.drafts_dir = Path(self._tmp.name)
        FakeMediumClient.created_posts = []

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_no_token_writes_local_draft_and_touches_no_network(self) -> None:
        article = Article(title="Untokened Article", body="Body text.")

        result = publish_or_draft(article, drafts_dir=self.drafts_dir, token=None)

        self.assertEqual(result.mode, "drafted_locally")
        draft_path = Path(result.location)
        self.assertTrue(draft_path.exists())
        staged = json.loads(draft_path.read_text(encoding="utf-8"))
        self.assertEqual(staged["payload"]["title"], "Untokened Article")
        self.assertEqual(FakeMediumClient.created_posts, [])

    def test_token_present_publishes_through_client_and_writes_receipt(self) -> None:
        article = Article(title="Tokened Article", body="Body text.", publish_status="draft")

        result = publish_or_draft(
            article,
            drafts_dir=self.drafts_dir,
            token="secret-token",
            client_factory=FakeMediumClient,
        )

        self.assertEqual(result.mode, "published_remotely")
        self.assertEqual(result.location, "https://medium.com/@ama/post-99")
        self.assertEqual(len(FakeMediumClient.created_posts), 1)
        author_id, submitted_article = FakeMediumClient.created_posts[0]
        self.assertEqual(author_id, "user-42")
        self.assertEqual(submitted_article.title, "Tokened Article")

        receipt_path = self.drafts_dir / "published" / "tokened-article.receipt.json"
        self.assertTrue(receipt_path.exists())


if __name__ == "__main__":
    unittest.main()
