# DocumentCloud Cache Buster

This add-on purges or invalidates that Cloudflare cache for a set of documents. It can run on a set of document IDs or a search query.

It will purge or invalidate using cache tags -- `doc-{id}` -- that will clear all forms of a document's URL, including the main viewer, embed viewer, document modes, static assets and PDF file.

## Usage

Run it on selected documents or a search, e.g. `+project:218378` for a whole project.

By default, documents are invalidated, not purged. This means Cloudflare will make them as stale and re-cache them on the next request. This prevents a flood of uncached traffic to our API.

Purging clears a document from the cache immediately, so the next request will hit our backend.

### Running locally

```bash
uv sync
uv run python main.py --query "+project:218378"
uv run python main.py --query "+project:218378" --data '{"purge": true}'
```

## DocumentCloud Add-On

[Please see the Add-On documentation](https://github.com/MuckRock/documentcloud-hello-world-addon/wiki/)
