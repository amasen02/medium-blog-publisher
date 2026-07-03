import unittest
from unittest.mock import patch

from medium_publisher.config import get_integration_token


class GetIntegrationTokenTests(unittest.TestCase):
    @patch.dict("os.environ", {"MEDIUM_INTEGRATION_TOKEN": "abc123"}, clear=True)
    def test_returns_token_when_set(self) -> None:
        self.assertEqual(get_integration_token(), "abc123")

    @patch.dict("os.environ", {}, clear=True)
    def test_returns_none_when_unset(self) -> None:
        self.assertIsNone(get_integration_token())

    @patch.dict("os.environ", {"MEDIUM_INTEGRATION_TOKEN": "   "}, clear=True)
    def test_returns_none_when_blank(self) -> None:
        self.assertIsNone(get_integration_token())


if __name__ == "__main__":
    unittest.main()
