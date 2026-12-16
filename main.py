"""Invalidate or purge the Cloudflare cache for a set of DocumentCloud documents."""

import itertools
import os
import sys

import requests
from documentcloud.addon import AddOn
from documentcloud.constants import PER_PAGE_MAX
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

USER_AGENT = "DocumentCloud Cache Buster (MuckRock DocumentCloud Add-On)"
CLOUDFLARE_API = "https://api.cloudflare.com/client/v4"
TIMEOUT = 30

ASSET_PREFIX = "s3.documentcloud.org/documents"

# Cloudflare rejects requests with more tags or prefixes than this.
MAX_ITEMS = 100


class CacheBuster(AddOn):
    def main(self):
        self.client.session.headers["User-Agent"] = USER_AGENT
        purge = self.data.get("purge", False)

        # The shared workflow can only pass secrets through as TOKEN and KEY.
        token = os.environ.get("CLOUDFLARE_API_TOKEN") or os.environ.get("TOKEN")
        zone_id = os.environ.get("CLOUDFLARE_ZONE_ID") or os.environ.get("KEY")
        if not token or not zone_id:
            self.fail("Set CLOUDFLARE_API_TOKEN and CLOUDFLARE_ZONE_ID.")

        cloudflare = cloudflare_session(token)
        verb = "Purged" if purge else "Invalidated"
        count = 0
        for ids in itertools.batched(self.document_ids(), MAX_ITEMS):
            try:
                clear_cache(cloudflare, zone_id, ids, purge)
            except (CloudflareError, requests.RequestException) as exc:
                self.fail(f"Stopped after {count} documents. {exc}")
            count += len(ids)
            self.set_message(f"{verb} {count} documents…")

        self.set_message(f"{verb} the cache for {count} documents.")

    def document_ids(self):
        """IDs of the selected documents, or of every search result.

        Selected IDs are not looked up, so documents that are deleted or
        hidden from the user are still cleared.
        """
        if self.documents:
            yield from self.documents
        elif self.query:
            for doc in self.client.documents.search(self.query, per_page=PER_PAGE_MAX):
                yield doc.id

    def fail(self, message):
        """Report `message` to the user and exit, marking the run as failed."""
        self.set_message(message)
        sys.exit(1)


class CloudflareError(Exception):
    """Cloudflare refused a request."""


def cloudflare_session(token):
    """A session that authenticates with Cloudflare and waits out its rate limit."""
    session = requests.Session()
    session.headers.update(
        {"Authorization": f"Bearer {token}", "User-Agent": USER_AGENT}
    )
    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=[429, 502, 503, 504],
        # urllib3 does not retry POST by default.
        allowed_methods=["POST"],
        raise_on_status=False,
    )
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def clear_cache(session, zone_id, ids, purge):
    """Invalidate, or purge, everything cached for up to `MAX_ITEMS` documents.

    Raises `CloudflareError` if Cloudflare refuses. Success means the request
    was accepted, not that anything was cached.
    """
    action = "purge_cache" if purge else "invalidate_cache"
    url = f"{CLOUDFLARE_API}/zones/{zone_id}/{action}"
    send(session, url, {"tags": [f"doc-{id_}" for id_ in ids]})
    # PDFs, page images and text are served without cache tags.
    send(session, url, {"prefixes": [f"{ASSET_PREFIX}/{id_}/" for id_ in ids]})


def send(session, url, selector):
    """POST to Cloudflare, raising `CloudflareError` if it refuses."""
    response = session.post(url, json=selector, timeout=TIMEOUT)
    try:
        body = response.json()
    except requests.JSONDecodeError:
        body = {}
    if not response.ok or not body.get("success"):
        errors = "; ".join(e.get("message", "") for e in body.get("errors") or [])
        raise CloudflareError(
            f"Cloudflare returned {response.status_code}: {errors or response.reason}"
        )


if __name__ == "__main__":
    CacheBuster().main()
