# Security policy

medium-blog-publisher makes exactly two kinds of outbound network calls, both to
`api.medium.com`, and only when you have set `MEDIUM_INTEGRATION_TOKEN`. The notes below
document what to know before running it against a real Medium account.

## Security-relevant behaviour

| Area | Behaviour |
|---|---|
| Token handling | The integration token is read only from the `MEDIUM_INTEGRATION_TOKEN` environment variable. It is never accepted as a CLI argument, never logged, and never written to a draft or receipt file. |
| No token set | Nothing is sent to Medium. The article is rendered to a local JSON file under `drafts/pending/` for review. |
| Token set | The article is really submitted to the Medium API with whatever `publish_status` its frontmatter declares (default `draft`, which Medium keeps private to the author). This tool never silently promotes a post to `public`. |
| Transport | All API calls use HTTPS via Python's standard `urllib`. |
| File I/O | Reads only the article file path you pass on the command line. Writes only under the configured `--drafts-dir`. |

## Reporting a vulnerability

Email `amasen02@gmail.com` with the subject prefix `[SECURITY]`, or open a private
[GitHub security advisory](https://github.com/amasen02/medium-blog-publisher/security/advisories/new).
**Do not open a public issue.** Expect acknowledgement within 72 hours.

## Coordinated disclosure window

90 days from acknowledgement, unless mutually extended.
