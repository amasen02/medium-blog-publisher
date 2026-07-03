"""Environment-derived configuration.

The Medium integration token is a secret and is only ever read from the
environment — it is never accepted as a CLI argument (which would leak it into
shell history and process listings) and never written to disk or logged.
"""

from __future__ import annotations

import os

TOKEN_ENV_VAR = "MEDIUM_INTEGRATION_TOKEN"
DEFAULT_DRAFTS_DIR = "drafts"


def get_integration_token() -> str | None:
    """Return the configured Medium integration token, or ``None`` if unset."""
    token = os.environ.get(TOKEN_ENV_VAR, "").strip()
    return token or None
