# Contributing to medium-blog-publisher

Pull requests are welcome — bug fixes, new frontmatter fields, better docs —
provided they keep the tone and quality of the codebase.

## Ground rules

1. **One concern per pull request.** No drive-by refactors mixed with feature work.
2. **Branch from `master`**, keep the branch short, and squash-merge back.
3. **Conventional commits** (`feat:`, `fix:`, `perf:`, `refactor:`, `test:`, `docs:`, `chore:`).
4. **Green CI is non-negotiable.** The unit test suite must pass on Ubuntu and Windows before review.
5. **The PR template must be filled.** Empty checkboxes block review.

## Coding standards

- **Python 3.11+, standard library only.** No runtime dependencies — that is a deliberate
  design constraint of this project, not an oversight. A PR that adds a `requirements.txt`
  entry needs to justify why the stdlib genuinely cannot do the job.
- **Type hints on every public function.**
- **Intention-revealing names.** Full descriptive identifiers; `c`, `tmp`, `mgr` are rejected.
- **Comments explain *why*, never *what*.** No filler comments.
- **The Medium integration token is a secret.** It is read from `MEDIUM_INTEGRATION_TOKEN` only —
  never accept it as a CLI flag, never log it, never write it to a draft/receipt file.
- **SOLID / KISS / DRY / YAGNI.** One responsibility per module; the simplest correct solution wins.

## Build, test, run

```bash
PYTHONPATH=src python -m unittest discover -s tests -v   # unit tests (all API calls mocked)
python -m medium_publisher validate content/example-article.md
python -m medium_publisher publish content/example-article.md   # drafts locally without a token
```

## Tests

A pull request that ships behaviour without a test is sent back unless it is purely documentation.
Nothing in the test suite may perform a real HTTP request — `MediumClient` is mocked or
substituted via `publish_or_draft`'s `client_factory` parameter.

## Reporting bugs and proposing features

Use the issue templates. For security vulnerabilities, **do not open a public issue** — follow
[`SECURITY.md`](SECURITY.md).
