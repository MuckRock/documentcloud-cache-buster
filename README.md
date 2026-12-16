# DocumentCloud Cache Buster

This add-on purges or invalidates the Cloudflare cache for a set of documents. It can run on a set of document IDs or a search query.

It clears all forms of a document's URL. The main viewer, embed viewer, document modes and API response are cleared by cache tag, `doc-{id}`. The PDF file and static assets aren't tagged, so they are cleared by URL prefix, `s3.documentcloud.org/documents/{id}/`.

## Usage

Run it on selected documents or a search, e.g. `+project:218378` for a whole project.

By default, documents are invalidated, not purged. This means Cloudflare will make them as stale and re-cache them on the next request. This prevents a flood of uncached traffic to our API.

Purging clears a document from the cache immediately, so the next request will hit our backend.

### Cloudflare credentials

The add-on needs a Cloudflare API token with the Cache Purge permission, and the zone ID. Set them as `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ZONE_ID`: repository secrets in GitHub Actions, environment variables locally.

### Running locally

Local runs clear the real cache. DocumentCloud credentials aren't needed, because private documents aren't cached.

```bash
uv sync
export CLOUDFLARE_API_TOKEN=<token> CLOUDFLARE_ZONE_ID=<zone ID>
uv run python main.py --query "+project:218378"
uv run python main.py --query "+project:218378" --data '{"purge": true}'
```

## DocumentCloud Add-On

[Please see the Add-On documentation](https://github.com/MuckRock/documentcloud-hello-world-addon/wiki/)
