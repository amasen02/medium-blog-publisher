# medium-blog-publisher

[![CI](https://github.com/amasen02/medium-blog-publisher/actions/workflows/ci.yml/badge.svg)](https://github.com/amasen02/medium-blog-publisher/actions/workflows/ci.yml)
[![CodeQL](https://github.com/amasen02/medium-blog-publisher/actions/workflows/codeql.yml/badge.svg)](https://github.com/amasen02/medium-blog-publisher/actions/workflows/codeql.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-brightgreen)](CONTRIBUTING.md)
[![Contributor Covenant](https://img.shields.io/badge/Contributor%20Covenant-2.1-blue)](CODE_OF_CONDUCT.md)

A small, zero-dependency CLI that publishes Markdown articles to
[Medium](https://medium.com) through its official REST API — or, if you haven't
configured a Medium integration token yet, stages a local draft instead so you
can review exactly what would be sent.

## Why another Medium publisher

Most "publish to Medium" scripts either require a heavyweight SDK for two HTTP
endpoints, or fail unpredictably the moment a token is missing. This tool does
neither:

- **Zero runtime dependencies.** The whole client is ~60 lines of `urllib` —
  no SDK, no `requirements.txt` to audit.
- **Never sends anything without a token.** Without `MEDIUM_INTEGRATION_TOKEN`
  set, the article is rendered to a local JSON file under `drafts/pending/`
  instead of contacting Medium at all. This is the default, not an opt-in flag.
- **Never silently goes public.** Even with a token configured, the post is
  submitted with whatever `publish_status` the article's frontmatter declares
  (default `draft`, which Medium keeps private to the author). You choose
  `public` explicitly in the article itself — the tool will not do it for you.

## Install

Requires **Python 3.11+**. No third-party packages are needed to run it.

```bash
git clone https://github.com/amasen02/medium-blog-publisher.git
cd medium-blog-publisher
pip install -e .
```

Or run it directly from source without installing:

```bash
PYTHONPATH=src python -m medium_publisher --help
```

## Article format

Articles are Markdown files with a small frontmatter header:

```markdown
---
title: How DupeSweep Hashes Only the Files Worth Hashing
subtitle: A three-stage funnel for fast, safe duplicate detection
tags: dotnet, cli, performance, software-engineering, open-source
canonical_url: https://github.com/amasen02/dupesweep
publish_status: draft
---
Your article body goes here, in Markdown.
```

| Field | Required | Default | Notes |
|---|---|---|---|
| `title` | yes | — | |
| `subtitle` | no | `""` | Rendered as a leading `##` heading when `content_format` is `markdown`. |
| `tags` | no | none | Comma-separated; Medium accepts at most 5. |
| `canonical_url` | no | none | Set this when cross-posting content whose canonical home is elsewhere. |
| `content_format` | no | `markdown` | `markdown` or `html`. |
| `publish_status` | no | `draft` | `draft`, `public`, or `unlisted`. |
| `license` | no | `all-rights-reserved` | Any value Medium's API accepts (`cc-40-by`, `public-domain`, ...). |
| `notify_followers` | no | `false` | `true`/`false`. |

This is a deliberately small subset of YAML — flat `key: value` pairs only, no
nested structures. See [`article.py`](src/medium_publisher/article.py) for the
exact grammar.

## Usage

```bash
# Check an article parses correctly without sending anything anywhere:
python -m medium_publisher validate content/my-article.md

# Publish (or, without a token, stage a local draft):
python -m medium_publisher publish content/my-article.md
```

### Without a token (default)

```
$ python -m medium_publisher publish content/my-article.md
no MEDIUM_INTEGRATION_TOKEN set — drafted locally at drafts/pending/my-article.json
```

### With a token

Generate an integration token at <https://medium.com/me/settings/security> (Medium →
Settings → Security and apps → Integration tokens), then:

```bash
export MEDIUM_INTEGRATION_TOKEN=your-token-here
python -m medium_publisher publish content/my-article.md
```

```
published to Medium: https://medium.com/@ama/how-dupesweep-hashes-...
```

A receipt of the exact API response is written to `drafts/published/` for your records.

## Docker

```bash
docker build -t medium-blog-publisher .
docker run --rm -v "$(pwd)/content:/app/content" medium-blog-publisher \
  validate content/example-article.md

# To actually publish, pass the token through as an environment variable:
docker run --rm -e MEDIUM_INTEGRATION_TOKEN -v "$(pwd)/content:/app/content" \
  -v "$(pwd)/drafts:/app/drafts" medium-blog-publisher publish content/example-article.md
```

## Tests

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Every test that would otherwise touch the network mocks `urllib.request.urlopen` or
substitutes a fake client via `publish_or_draft`'s `client_factory` parameter — the
suite never makes a real HTTP call.

## Architecture (separation of concerns)

```
src/medium_publisher/
  article.py       Article dataclass + frontmatter parser + Medium API payload builder
  api_client.py     MediumClient — the only module that talks to api.medium.com
  publisher.py       Orchestrates: token present -> publish; absent -> local draft
  config.py            Reads MEDIUM_INTEGRATION_TOKEN from the environment (never a CLI flag)
  exceptions.py         ArticleParseError, MediumAPIError
  __main__.py             argparse CLI: validate, publish
tests/                 unittest suite, one file per module, all network calls mocked
```

## Contributing

Contributions are welcome — bug fixes, new frontmatter fields, better docs. See
[`CONTRIBUTING.md`](CONTRIBUTING.md) for the workflow and coding bar, and please be mindful of
the [Code of Conduct](CODE_OF_CONDUCT.md). Use the issue templates; green CI is required on
every pull request. Report security issues privately per [`SECURITY.md`](SECURITY.md) — never
as a public issue.

## Open source commitments

This project is, and will remain, free and open source. As maintainer I commit to:

- **A permissive licence, kept stable.** [MIT](LICENSE) — use it commercially, fork it, build on
  it. No relicensing of accepted contributions.
- **No CLA.** Contributions are accepted under the MIT licence; you keep the copyright to your work.
- **An honest history.** Real, walkable commits — no fabricated activity, no rewritten releases.
- **Best-effort, transparent triage.** Issues and pull requests are read and answered; security
  reports are acknowledged within 72 hours.
- **A welcoming community** governed by the [Code of Conduct](CODE_OF_CONDUCT.md).
- **Reproducible builds.** Green CI — tests on two OSes and CodeQL security analysis — on every change.

## License

MIT — see [`LICENSE`](LICENSE). You are free to use, modify, and distribute this software,
including for commercial purposes, provided the copyright notice is retained.

## Author

**Ama Senevirathne** — [GitHub](https://github.com/amasen02)
