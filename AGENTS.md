# AGENTS.md

## Project state

This add-on invalidates or purges the Cloudflare cache for a set of documents, as described in `README.md`. `main.py` calls Cloudflare's `invalidate_cache` or `purge_cache` endpoint twice per batch of 100 documents: once with cache tags (`doc-{id}`), and once with URL prefixes (`s3.documentcloud.org/documents/{id}/`), because the PDF and other static assets aren't tagged. Invalidating is the default because it avoids a flood of uncached traffic to the DocumentCloud API; keep purging opt-in (`{"purge": true}`). Add-On docs: https://github.com/MuckRock/documentcloud-hello-world-addon/wiki/

## How a DocumentCloud Add-On works

- **`main.py`** defines a subclass of `documentcloud.addon.AddOn` (from `python-documentcloud`) and calls `.main()` on it. The base class handles argument parsing, authentication, and provides:
  - `self.data` — the user's form input, keyed by the property names in `config.yaml`, validated against it on every run with defaults filled in
  - `self.get_documents()` — iterates the documents the add-on was run against (selected docs or a search query)
  - `self.client` — an authenticated DocumentCloud API client (set a custom `User-Agent` on `self.client.session.headers`)
  - `self.set_message()`, `self.upload_file()`, `self.send_mail()` — report progress/results back to the DocumentCloud UI and user. In local runs the first two only print, but `send_mail()` still sends.
- **`config.yaml`** is a JSON Schema (written as YAML) that DocumentCloud renders as the add-on's activation form. `properties` define form fields; `documents` controls whether the add-on accepts `selected` documents and/or a `query`; `categories` must be from: premium, ai, export, bulk, file, monitor, statistical, extraction. `config.example.yaml` is an annotated reference showing supported options (events/scheduling, defaults, etc.).
- **Execution happens in GitHub Actions**, not on a server:
  - `.github/workflows/run-addon.yml` — triggered by `repository_dispatch` when a user runs the add-on in DocumentCloud; delegates to `MuckRock/documentcloud-addon-workflows` (v2), which installs `requirements.txt` and runs `main.py` with a 15-minute default timeout.
  - `.github/workflows/update-config.yml` — on push to `main` touching `config.yaml`, syncs the form definition to DocumentCloud. So changes to `config.yaml` on `main` go live immediately.
- **Secrets:** the shared workflow exposes only `dc_username`, `dc_password`, `token` and `key` to `main.py`, as `DC_USERNAME`, `DC_PASSWORD`, `TOKEN` and `KEY`. Cloudflare credentials are named `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ZONE_ID` everywhere, but `run-addon.yml` has to pass them as `token` and `key`, so `main.py` falls back to `TOKEN` and `KEY`.

## Development

Dependencies are managed with `uv` (`pyproject.toml` + `uv.lock`, Python 3.13 to match the shared workflow). The GitHub Actions workflow does **not** use uv — it runs `pip install -r requirements.txt` — so `requirements.txt` is a generated file that must be committed and kept in sync with the lockfile:

```bash
uv sync                                  # install into .venv
uv add <package>                         # add a dependency (updates pyproject.toml + uv.lock)
uv export --no-dev --format requirements-txt --no-hashes --no-header --no-annotate -o requirements.txt   # regenerate after any dependency change
```

`--no-dev` keeps `ruff` out of production installs.

There is no test suite. `ruff` is installed as a dev dependency with its default settings (`uv run ruff check`). Local runs clear the real Cloudflare cache; they need `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ZONE_ID`. DocumentCloud credentials aren't needed, because private documents aren't cached:

```bash
uv run python main.py --documents <doc_id> [<doc_id> ...] --data '{"purge": true}'
uv run python main.py --query "+project:<project_id>"
```

## Code comments

Comments say **why**, not what. If the code already says it, delete the comment.

- **One or two short sentences.** If it needs a paragraph, it belongs in a
  doc comment, the PR description, or a doc under `docs/`.
- **Keep the consequence, drop the lead-in.** The clause naming what the
  code does is the half to cut; the clause saying what breaks otherwise is
  the half worth keeping.
- **Never describe code that is not there.** No "this used to...", no
  narrating the change, no explaining why something was removed. `git log`
  and the PR hold that.
- **No reasoning out loud.** Don't walk through scenarios, anticipate
  objections, or record the thought process behind a choice.
- **Do comment the surprising**: a constraint an external system imposes,
  an ordering requirement, a failure that cannot be seen locally. That is
  what a reader cannot get from the code.

```typescript
// Good - a constraint you cannot see from here
// The API rejects a redaction whose page range crosses a document split.

// Bad - narrates the change
// `currentPage` is now derived from the store instead of a prop, so
// this component no longer needs to read it from context.
```

## Docstrings / doc comments

One line on what it does. Add more only for a contract a caller needs: what it rejects/throws, what it returns in the edge case, ordering it requires, side effects it has, a cost worth avoiding.

Two tests before you keep a second paragraph:

- Does it restate the first line in more words? Delete it.
- Would a caller behave differently for knowing it? Keep it, in one or two sentences.

```typescript
// Good - the whole contract, one line
/** Does the document still have pages pending OCR? */

// Good - a second paragraph a caller acts on
/**
 * The document's current processing status, or "error" if any page failed.
 *
 * Read from the cached store value; the document list renders one row
 * per document and cannot afford an API call each.
 */
```

## Pull request descriptions

Open with one sentence on what changes. Then:

- **Behaviour changes** — name them, or say "none".
- **Migrations** — what they do, whether they reverse.
- **What to check** — the QA steps, as a checklist.

Bullets, not prose. Don't recount how the change came about or what was tried first.

## Tests

Name the behaviour, not the mechanism: `renders the error state when OCR fails`, not `test handle error`. A test whose assertion would pass against the unfixed code is not a test.
