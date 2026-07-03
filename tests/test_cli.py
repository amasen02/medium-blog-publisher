import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from medium_publisher.__main__ import main

VALID_ARTICLE = "---\ntitle: CLI Test Article\ntags: testing\n---\nBody content.\n"
INVALID_ARTICLE = "no frontmatter here\n"


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write_article(self, text: str) -> str:
        path = self.tmp_path / "article.md"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_validate_valid_article_prints_ok_and_returns_zero(self) -> None:
        article_path = self._write_article(VALID_ARTICLE)
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            exit_code = main(["validate", article_path])

        self.assertEqual(exit_code, 0)
        self.assertIn("OK: 'CLI Test Article'", stdout.getvalue())

    def test_validate_invalid_article_prints_error_and_returns_one(self) -> None:
        article_path = self._write_article(INVALID_ARTICLE)
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            exit_code = main(["validate", article_path])

        self.assertEqual(exit_code, 1)
        self.assertIn("error:", stderr.getvalue())

    @patch.dict("os.environ", {}, clear=True)
    def test_publish_without_token_drafts_locally(self) -> None:
        article_path = self._write_article(VALID_ARTICLE)
        drafts_dir = self.tmp_path / "drafts"
        stdout = io.StringIO()

        with redirect_stdout(stdout):
            exit_code = main(["publish", article_path, "--drafts-dir", str(drafts_dir)])

        self.assertEqual(exit_code, 0)
        self.assertIn("no MEDIUM_INTEGRATION_TOKEN set", stdout.getvalue())
        self.assertTrue((drafts_dir / "pending" / "cli-test-article.json").exists())

    def test_missing_article_file_returns_one(self) -> None:
        stderr = io.StringIO()

        with redirect_stderr(stderr):
            exit_code = main(["validate", str(self.tmp_path / "does-not-exist.md")])

        self.assertEqual(exit_code, 1)
        self.assertIn("error:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
