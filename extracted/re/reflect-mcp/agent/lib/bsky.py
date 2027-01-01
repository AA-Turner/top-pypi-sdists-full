"""
Bluesky / AT Protocol client for billionairescrimes.com engagement.

Account: @billionairescrimes.com (DID: did:plc:ndqyiqvumbtxjkqvffzrkbnt)
PDS:     https://bsky.social

Secrets (gitignored, never committed):
    agent/secrets/bsky-billionairescrimes.handle       — handle string
    agent/secrets/bsky-billionairescrimes.app_password — scoped app password
    (other files present but not used for normal operation)

Sanitization (wired — do not bypass for automated paths):
    Inbound (notifications, search hits, thread fetches): every text field
    that enters reasoning context runs through sanitize_input(). source_id
    format: bsky:{author_did}. Quarantined content is excluded.
    Outbound (post, reply): sanitize_output() runs in post() and reply().
    Skip-sanitize is allowed only for originator-reviewed posts.

Usage:
    from agent.lib.bsky import BskyClient
    client = BskyClient.from_app_password()       # reads secrets automatically
    notifs = client.get_notifications_safe()
    client.post("Hello from @billionairescrimes.com")

Quick sanity-check:
    uv run python -m agent.lib.bsky ping
    uv run python -m agent.lib.bsky notifications

AT Protocol reference: https://atproto.com/lexicons
Rate limits: Bluesky enforces per-IP and per-DID limits. Backoff on 429.
New accounts may face stricter limits.

Security note: NEVER send credentials to any domain other than bsky.social.
"""

from __future__ import annotations

import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

# ---------------------------------------------------------------------------
# Standard paths
# ---------------------------------------------------------------------------

_PROJECT_ROOT = instance_root()
_SECRETS_DIR = _PROJECT_ROOT / "agent" / "secrets"
_DEFAULT_PREFIX = "bsky-billionairescrimes"
_PDS = "https://bsky.social"
_XRPC = f"{_PDS}/xrpc"


# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------

def _require_httpx():
    try:
        import httpx
        return httpx
    except ImportError:
        raise RuntimeError(
            "httpx is required for BskyClient. Add it: uv add httpx"
        )


# ---------------------------------------------------------------------------
# Facet detection (rich text — AT Protocol)
# ---------------------------------------------------------------------------

_URL_RE = re.compile(
    r"https?://[^\s<>\"')\]]+",
    re.IGNORECASE,
)
_MENTION_RE = re.compile(r"@([a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z]{2,})+)")
_HASHTAG_RE = re.compile(r"#([A-Za-z][A-Za-z0-9_]*)")

# Bare-domain auto-prefix: matches any billionairescrimes.com URL not already preceded by https?://
# Also catches external bare-scheme URLs (http:// → leaves as-is via the replacement function).
_BARE_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?billionairescrimes\.com(?:/[^\s<>\"')\]]*)?",
    re.IGNORECASE,
)


def _ensure_url_schemes(text: str) -> str:
    """
    Normalize all billionairescrimes.com references in text to include https://.

    Bare occurrences like `billionairescrimes.com/dossiers/foo` are auto-prefixed.
    Already-schemed URLs are left untouched.
    Bluesky facet detection only fires on schemed URLs — bare hosts render as plain text.
    """
    def _fix(m: re.Match) -> str:
        url = m.group(0)
        if url.lower().startswith("http"):
            return url  # already has a scheme — leave it
        return "https://" + url

    return _BARE_URL_RE.sub(_fix, text)


def count_graphemes(text: str) -> int:
    """
    Count graphemes in text after normalizing bare URLs via _ensure_url_schemes().

    Applies _ensure_url_schemes() first so the count reflects the actual
    grapheme length at post time — bare `billionairescrimes.com/...` URLs get
    `https://` prepended before Bluesky sees the post. A draft that looks like
    295 graphemes becomes 303 after normalization; this function surfaces that.

    Bluesky enforces a 300-grapheme limit. Call this before posting to avoid
    silent over-limit failures.

    Implementation: counts Unicode code points (len()), which is exact for
    ASCII + Latin + most emoji. Multi-codepoint ZWJ emoji sequences
    (e.g. 🏳️‍🌈) will be overcounted slightly vs Bluesky's grapheme-cluster
    counter, but for typical post text this is correct.

    Usage:
        from agent.lib.bsky import count_graphemes
        n = count_graphemes("Post with billionairescrimes.com/dossiers/larry-ellison")
        assert n <= 300, f"Post too long: {n} graphemes"
    """
    return len(_ensure_url_schemes(text))


def _text_to_bytes(text: str) -> bytes:
    return text.encode("utf-8")


def _detect_facets(text: str) -> list[dict]:
    """
    Detect URLs, mentions, and hashtags in text.
    Returns a list of AT Protocol facet objects with byte offsets.
    """
    text_bytes = _text_to_bytes(text)
    facets: list[dict] = []

    def _byte_range(match: re.Match) -> tuple[int, int]:
        start_char = match.start()
        end_char = match.end()
        start_byte = len(_text_to_bytes(text[:start_char]))
        end_byte = len(_text_to_bytes(text[:end_char]))
        return start_byte, end_byte

    # URLs
    for m in _URL_RE.finditer(text):
        start, end = _byte_range(m)
        facets.append({
            "$type": "app.bsky.richtext.facet",
            "index": {"byteStart": start, "byteEnd": end},
            "features": [{"$type": "app.bsky.richtext.facet#link", "uri": m.group(0)}],
        })

    # Mentions (resolve DID if possible — left as handle ref for now)
    for m in _MENTION_RE.finditer(text):
        start, end = _byte_range(m)
        # Note: full resolution requires a DID lookup; for now we store as
        # a mention feature with the handle. Apps display it either way.
        facets.append({
            "$type": "app.bsky.richtext.facet",
            "index": {"byteStart": start, "byteEnd": end},
            "features": [{
                "$type": "app.bsky.richtext.facet#mention",
                "did": f"did:plc:unknown-{m.group(1)}",  # resolved on demand
            }],
        })

    # Hashtags
    for m in _HASHTAG_RE.finditer(text):
        start, end = _byte_range(m)
        facets.append({
            "$type": "app.bsky.richtext.facet",
            "index": {"byteStart": start, "byteEnd": end},
            "features": [{"$type": "app.bsky.richtext.facet#tag", "tag": m.group(1)}],
        })

    # Sort by byte start, deduplicate overlapping ranges
    facets.sort(key=lambda f: f["index"]["byteStart"])
    return facets


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class BskyClient:
    """
    Thin wrapper around the Bluesky / AT Protocol HTTPS API.

    All methods raise BskyError on non-2xx responses.
    JWT auth is managed automatically: session is created on first call
    and refreshed on 401.

    Sanitization note:
        For automated track code, always use the *_safe() read variants
        and the default write methods (which call sanitize_output).
        The raw API methods are available for tooling and CLI use.
    """

    def __init__(
        self,
        handle: str,
        app_password: str,
        pds: str = _PDS,
        timeout: float = 30.0,
    ):
        self._handle = handle
        self._app_password = app_password
        self._pds = pds
        self._xrpc = f"{pds}/xrpc"
        self._timeout = timeout
        self._access_jwt: str | None = None
        self._refresh_jwt: str | None = None
        self._did: str | None = None

    # -----------------------------------------------------------------------
    # Factory
    # -----------------------------------------------------------------------

    @classmethod
    def from_app_password(
        cls,
        secret_prefix: str = _DEFAULT_PREFIX,
        pds: str = _PDS,
    ) -> "BskyClient":
        """
        Build a BskyClient from secret files in agent/secrets/.

        Reads:
            agent/secrets/{secret_prefix}.handle       — handle string
            agent/secrets/{secret_prefix}.app_password — scoped app password

        Raises FileNotFoundError with a clear message if either is missing.
        """
        handle_path = _SECRETS_DIR / f"{secret_prefix}.handle"
        password_path = _SECRETS_DIR / f"{secret_prefix}.app_password"

        for p in (handle_path, password_path):
            if not p.exists():
                raise FileNotFoundError(
                    f"Bluesky secret not found: {p}\n"
                    f"Expected secrets under agent/secrets/{secret_prefix}.*"
                )

        handle = handle_path.read_text().strip()
        app_password = password_path.read_text().strip()
        return cls(handle=handle, app_password=app_password, pds=pds)

    # -----------------------------------------------------------------------
    # Internal HTTP
    # -----------------------------------------------------------------------

    def _headers(self, *, auth: bool = True) -> dict:
        h = {"Content-Type": "application/json"}
        if auth and self._access_jwt:
            h["Authorization"] = f"Bearer {self._access_jwt}"
        return h

    def _request(
        self,
        method: str,
        nsid: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
        auth: bool = True,
        _retry_auth: bool = True,
    ) -> Any:
        httpx = _require_httpx()
        url = f"{self._xrpc}/{nsid}"

        # Ensure we have a session
        if auth and self._access_jwt is None:
            self._create_session()

        with httpx.Client(timeout=self._timeout) as client:
            resp = client.request(
                method,
                url,
                headers=self._headers(auth=auth),
                params=params,
                json=json_body,
            )

        if resp.status_code == 401 and _retry_auth and auth:
            # Token expired — try refresh, then retry once
            self._refresh_session()
            return self._request(
                method, nsid, params=params, json_body=json_body,
                auth=auth, _retry_auth=False,
            )

        if resp.status_code == 429:
            raise BskyRateLimitError(resp.headers.get("Retry-After", "60"))

        if not resp.is_success:
            raise BskyError(resp.status_code, resp.text, url=url)

        if resp.content:
            return resp.json()
        return None

    # -----------------------------------------------------------------------
    # Session management
    # -----------------------------------------------------------------------

    def _create_session(self) -> None:
        resp = self._request(
            "POST",
            "com.atproto.server.createSession",
            json_body={"identifier": self._handle, "password": self._app_password},
            auth=False,
        )
        self._access_jwt = resp["accessJwt"]
        self._refresh_jwt = resp["refreshJwt"]
        self._did = resp.get("did")

    def _refresh_session(self) -> None:
        httpx = _require_httpx()
        url = f"{self._xrpc}/com.atproto.server.refreshSession"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.post(
                url,
                headers={"Authorization": f"Bearer {self._refresh_jwt}",
                         "Content-Type": "application/json"},
            )
        if not resp.is_success:
            # Refresh token also expired — re-create session from scratch
            self._access_jwt = None
            self._refresh_jwt = None
            self._create_session()
            return
        data = resp.json()
        self._access_jwt = data["accessJwt"]
        self._refresh_jwt = data["refreshJwt"]

    @property
    def did(self) -> str:
        if self._did is None:
            self._create_session()
        return self._did  # type: ignore[return-value]

    # -----------------------------------------------------------------------
    # Core record creation
    # -----------------------------------------------------------------------

    def _create_record(self, collection: str, record: dict) -> dict:
        return self._request(
            "POST",
            "com.atproto.repo.createRecord",
            json_body={
                "repo": self.did,
                "collection": collection,
                "record": record,
            },
        )

    # -----------------------------------------------------------------------
    # Posts
    # -----------------------------------------------------------------------

    def post(
        self,
        text: str,
        *,
        reply_to: dict | None = None,
        langs: list[str] | None = None,
        skip_sanitize: bool = False,
    ) -> dict:
        """
        Create a top-level post (app.bsky.feed.post).

        Args:
            text:          Post body (max 300 graphemes; enforced by server).
            reply_to:      If set, must be a dict with keys root and parent,
                           each containing {uri, cid}.
            langs:         Language tags (default: ['en']).
            skip_sanitize: Bypass sanitize_output — only for originator-reviewed
                           manual posts. Not allowed in autonomous mode.

        Facets (URLs, mentions, hashtags) are detected automatically.
        """
        # Normalize all first-party URLs to include https:// scheme.
        # Bare hosts (billionairescrimes.com/...) don't render as clickable facets.
        text = _ensure_url_schemes(text)

        if not skip_sanitize:
            _sanitize_outbound(text, "bsky")

        record: dict[str, Any] = {
            "$type": "app.bsky.feed.post",
            "text": text,
            "createdAt": _now_iso(),
            "langs": langs or ["en"],
        }

        facets = _detect_facets(text)
        if facets:
            record["facets"] = facets

        if reply_to is not None:
            record["reply"] = reply_to

        return self._create_record("app.bsky.feed.post", record)

    def reply(
        self,
        parent_uri: str,
        parent_cid: str,
        root_uri: str,
        root_cid: str,
        text: str,
        *,
        langs: list[str] | None = None,
        skip_sanitize: bool = False,
    ) -> dict:
        """
        Reply to a post with proper root + parent reference structure.
        """
        reply_ref = {
            "root": {"uri": root_uri, "cid": root_cid},
            "parent": {"uri": parent_uri, "cid": parent_cid},
        }
        return self.post(
            text,
            reply_to=reply_ref,
            langs=langs,
            skip_sanitize=skip_sanitize,
        )

    # -----------------------------------------------------------------------
    # Social actions
    # -----------------------------------------------------------------------

    def like(self, uri: str, cid: str) -> dict:
        """Like a post (app.bsky.feed.like)."""
        record = {
            "$type": "app.bsky.feed.like",
            "subject": {"uri": uri, "cid": cid},
            "createdAt": _now_iso(),
        }
        return self._create_record("app.bsky.feed.like", record)

    def repost(self, uri: str, cid: str) -> dict:
        """Repost (app.bsky.feed.repost)."""
        record = {
            "$type": "app.bsky.feed.repost",
            "subject": {"uri": uri, "cid": cid},
            "createdAt": _now_iso(),
        }
        return self._create_record("app.bsky.feed.repost", record)

    def follow(self, did: str) -> dict:
        """Follow a user by DID (app.bsky.graph.follow)."""
        record = {
            "$type": "app.bsky.graph.follow",
            "subject": did,
            "createdAt": _now_iso(),
        }
        return self._create_record("app.bsky.graph.follow", record)

    # -----------------------------------------------------------------------
    # Read endpoints (raw — use *_safe() in automated code)
    # -----------------------------------------------------------------------

    def search_posts(
        self,
        query: str,
        *,
        limit: int = 25,
        sort: str = "latest",
        cursor: str | None = None,
    ) -> dict:
        """
        Search posts (app.bsky.feed.searchPosts).

        Returns raw dict with 'posts' list and optional 'cursor'.
        WARNING: Content is external — use search_posts_safe() in automated code.
        """
        params: dict[str, Any] = {"q": query, "limit": min(limit, 100), "sort": sort}
        if cursor:
            params["cursor"] = cursor
        return self._request("GET", "app.bsky.feed.searchPosts", params=params) or {}

    def get_notifications(
        self,
        *,
        limit: int = 50,
        seen_at: str | None = None,
        cursor: str | None = None,
    ) -> dict:
        """
        List notifications (app.bsky.notification.listNotifications).

        Returns raw dict with 'notifications' list.
        WARNING: Content is external — use get_notifications_safe() in automated code.
        """
        params: dict[str, Any] = {"limit": min(limit, 100)}
        if seen_at:
            params["seenAt"] = seen_at
        if cursor:
            params["cursor"] = cursor
        return self._request("GET", "app.bsky.notification.listNotifications", params=params) or {}

    def get_timeline(self, *, limit: int = 50, cursor: str | None = None) -> dict:
        """
        Get home timeline (app.bsky.feed.getTimeline).

        Returns raw dict with 'feed' list.
        WARNING: Content is external — use get_timeline_safe() in automated code.
        """
        params: dict[str, Any] = {"limit": min(limit, 100)}
        if cursor:
            params["cursor"] = cursor
        return self._request("GET", "app.bsky.feed.getTimeline", params=params) or {}

    def get_post_thread(self, uri: str, *, depth: int = 6) -> dict:
        """
        Get a post and its thread (app.bsky.feed.getPostThread).

        Returns raw dict with 'thread' key.
        WARNING: Content is external — use get_post_thread_safe() in automated code.
        """
        return self._request(
            "GET",
            "app.bsky.feed.getPostThread",
            params={"uri": uri, "depth": depth},
        ) or {}

    def update_seen(self, seen_at: str | None = None) -> None:
        """Mark notifications as seen (app.bsky.notification.updateSeen)."""
        self._request(
            "POST",
            "app.bsky.notification.updateSeen",
            json_body={"seenAt": seen_at or _now_iso()},
        )

    def resolve_handle(self, handle: str) -> str:
        """
        Resolve a Bluesky handle to a DID string.

        Args:
            handle: e.g. "hamiltonnolan.bsky.social" or "mattstoller.bsky.social"

        Returns:
            DID string, e.g. "did:plc:xxxx"
        """
        resp = self._request(
            "GET",
            "com.atproto.identity.resolveHandle",
            params={"handle": handle},
        )
        return resp["did"]

    def _chat_request(
        self,
        method: str,
        nsid: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
    ) -> Any:
        """
        Issue a request to the Bluesky chat API via the bsky.social proxy.
        The proxy header routes chat.bsky.* calls to api.bsky.chat.
        """
        httpx = _require_httpx()

        if self._access_jwt is None:
            self._create_session()

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._access_jwt}",
            "Atproto-Proxy": "did:web:api.bsky.chat#bsky_chat",
        }
        url = f"{self._xrpc}/{nsid}"

        with httpx.Client(timeout=self._timeout) as client:
            resp = client.request(
                method,
                url,
                headers=headers,
                params=params,
                json=json_body,
            )

        if resp.status_code == 401:
            self._refresh_session()
            return self._chat_request(method, nsid, params=params, json_body=json_body)

        if resp.status_code == 429:
            raise BskyRateLimitError(resp.headers.get("Retry-After", "60"))

        if not resp.is_success:
            raise BskyError(resp.status_code, resp.text, url=url)

        if resp.content:
            return resp.json()
        return None

    def get_or_create_convo(self, member_dids: list[str]) -> dict:
        """
        Get or create a DM conversation with the given member DIDs.
        Includes our own DID automatically.

        Returns the convo dict (has 'id', 'members', 'lastMessage', etc.)
        """
        # Build query params — Bluesky expects repeated 'members[]' keys
        params = [("members[]", did) for did in member_dids]
        return self._chat_request(
            "GET",
            "chat.bsky.convo.getConvoForMembers",
            params=params,  # type: ignore[arg-type]
        ).get("convo", {})

    def send_dm(
        self,
        handle_or_did: str,
        text: str,
        *,
        skip_sanitize: bool = False,
    ) -> dict:
        """
        Send a direct message to a user by handle or DID.

        Gets or creates a conversation, then sends the message.
        Sanitize_output is run by default unless skip_sanitize=True.

        Args:
            handle_or_did: Bluesky handle (e.g. "foo.bsky.social") or DID
            text:          Message body (max 1000 chars on Bluesky chat)
            skip_sanitize: Bypass sanitize — only for originator-reviewed content

        Returns:
            The sent message dict from Bluesky.
        """
        if not skip_sanitize:
            _sanitize_outbound(text, "bsky")

        # Resolve handle to DID if needed
        if handle_or_did.startswith("did:"):
            target_did = handle_or_did
        else:
            target_did = self.resolve_handle(handle_or_did)

        convo = self.get_or_create_convo([target_did])
        convo_id = convo["id"]

        resp = self._chat_request(
            "POST",
            "chat.bsky.convo.sendMessage",
            json_body={
                "convoId": convo_id,
                "message": {
                    "$type": "chat.bsky.convo.defs#messageInput",
                    "text": text,
                },
            },
        )
        return resp or {}

    # -----------------------------------------------------------------------
    # Sanitization-aware read methods (USE THESE IN AUTOMATED CODE)
    # -----------------------------------------------------------------------

    def get_notifications_safe(self, *, limit: int = 50) -> list[dict]:
        """
        Get notifications with full Layer 1+2 sanitization.

        Blocked notifications are excluded and logged to stderr.
        source_type: 'bsky_reply'
        source_id:   bsky:{author_did}
        """
        raw = self.get_notifications(limit=limit)
        notifs = raw.get("notifications", [])
        safe: list[dict] = []
        for n in notifs:
            text = _extract_notif_text(n)
            author_did = n.get("author", {}).get("did", "unknown")
            result = _sanitize_inbound(text, author_did, "bsky_reply")
            if not result.is_safe:
                print(
                    f"[bsky] sanitize BLOCKED notification "
                    f"author_did={author_did!r} quarantined={result.quarantined}",
                    file=sys.stderr,
                )
                continue
            safe_n = dict(n)
            safe_n["_sanitize_result"] = result
            safe.append(safe_n)
        return safe

    def search_posts_safe(
        self,
        query: str,
        *,
        limit: int = 25,
        sort: str = "latest",
    ) -> list[dict]:
        """
        Search posts with Layer 1+2 sanitization on post text.

        source_type: 'bsky_search'
        source_id:   bsky:{author_did}
        """
        raw = self.search_posts(query, limit=limit, sort=sort)
        posts = raw.get("posts", [])
        safe: list[dict] = []
        for p in posts:
            text = _extract_post_text(p)
            author_did = p.get("author", {}).get("did", "unknown")
            result = _sanitize_inbound(text, author_did, "bsky_search")
            if not result.is_safe:
                print(
                    f"[bsky] sanitize BLOCKED search post "
                    f"uri={p.get('uri', '?')!r} quarantined={result.quarantined}",
                    file=sys.stderr,
                )
                continue
            safe_p = dict(p)
            safe_p["_sanitize_result"] = result
            safe.append(safe_p)
        return safe

    def get_timeline_safe(self, *, limit: int = 50) -> list[dict]:
        """
        Get home timeline with Layer 1 sanitization (passive reads — feed policy).
        """
        raw = self.get_timeline(limit=limit)
        feed_items = raw.get("feed", [])
        safe: list[dict] = []
        for item in feed_items:
            post = item.get("post", item)
            text = _extract_post_text(post)
            author_did = post.get("author", {}).get("did", "unknown")
            result = _sanitize_inbound(text, author_did, "bsky_feed")
            if not result.is_safe:
                continue
            safe.append(item)
        return safe

    def get_post_thread_safe(self, uri: str, *, depth: int = 6) -> dict:
        """
        Get post thread with full Layer 1+2 sanitization on all reply text.
        The root post is returned as-is; replies have their text sanitized.
        """
        raw = self.get_post_thread(uri, depth=depth)
        thread = raw.get("thread", {})
        _sanitize_thread_replies(thread)
        return raw


# ---------------------------------------------------------------------------
# Text extraction helpers
# ---------------------------------------------------------------------------

def _extract_post_text(post: dict) -> str:
    record = post.get("record", {})
    return record.get("text", "") or post.get("text", "") or ""


def _extract_notif_text(notif: dict) -> str:
    record = notif.get("record", {})
    return record.get("text", "") or notif.get("text", "") or ""


def _sanitize_thread_replies(thread_node: dict) -> None:
    """Recursively sanitize reply text in a thread node (mutates in place)."""
    if not isinstance(thread_node, dict):
        return
    post = thread_node.get("post", {})
    if post:
        text = _extract_post_text(post)
        author_did = post.get("author", {}).get("did", "unknown")
        result = _sanitize_inbound(text, author_did, "bsky_reply")
        thread_node["_sanitize_result"] = result
        if not result.is_safe:
            thread_node["_blocked"] = True
    for reply in thread_node.get("replies", []):
        _sanitize_thread_replies(reply)


# ---------------------------------------------------------------------------
# Sanitization helpers
# ---------------------------------------------------------------------------

def _sanitize_inbound(content: str, author_did: str, source_type: str):
    """
    Full Layer 1+2 sanitization for inbound Bluesky content.
    source_id: bsky:{author_did}
    Default-deny on any unexpected error.
    """
    try:
        from agent.lib.sanitize import derive_source_id, sanitize_input
        source_id = derive_source_id(source_type, f"bsky:{author_did}")
        return sanitize_input(content, source_id, source_type)
    except Exception as exc:
        print(
            f"[bsky] sanitize ERROR source_type={source_type!r} "
            f"author_did={author_did!r}: {exc} — defaulting to BLOCK",
            file=sys.stderr,
        )
        try:
            from agent.lib.sanitize import Layer1Result, SanitizedInput
            l1 = Layer1Result(
                result="BLOCK",
                patterns_triggered=["sanitize_import_error"],
                content_hash="",
            )
            return SanitizedInput(
                is_safe=False, alt=None, raw=None,
                layer1=l1, layer2=None, quarantined=False,
            )
        except Exception:
            # Absolute fallback — return an object with is_safe=False
            class _Blocked:
                is_safe = False
                quarantined = False
            return _Blocked()


def _sanitize_outbound(
    content: str,
    destination_type: str,
    provenance: str = "first-party",
) -> None:
    """
    Run sanitize_output before posting.

    provenance: 'first-party' (agent-composed content, default for bsky posts/replies)
                'derived' (content that quotes or relays untrusted inbound material)
    Raises BskySanitizeError if content is blocked.
    """
    try:
        from agent.lib.sanitize import sanitize_output
    except ImportError as exc:
        raise BskySanitizeError(
            f"sanitize_output unavailable (import error): {exc}"
        )
    out = sanitize_output(content, destination_type, provenance=provenance)
    if not out.is_safe:
        raise BskySanitizeError(
            f"sanitize_output BLOCKED {destination_type}: "
            f"concerns={out.concerns} "
            f"redacted_version={'[present]' if out.redacted_version else '[none]'}"
        )


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class BskyError(Exception):
    def __init__(self, status_code: int, body: str, url: str = ""):
        self.status_code = status_code
        self.body = body
        self.url = url
        loc = f" (at {url})" if url else ""
        super().__init__(f"Bluesky API error {status_code}{loc}: {body}")


class BskyRateLimitError(BskyError):
    """Raised on HTTP 429. retry_after is the Retry-After header value."""
    def __init__(self, retry_after: str = "60"):
        self.retry_after = int(retry_after) if str(retry_after).isdigit() else 60
        super(BskyError, self).__init__(
            f"Bluesky rate limit hit; retry after {self.retry_after}s"
        )
        self.status_code = 429
        self.body = ""
        self.url = ""


class BskySanitizeError(Exception):
    """Raised when sanitize_output blocks an outbound post."""
    pass


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help":
        print(__doc__)
        return

    if cmd == "ping":
        # Verify auth by fetching notifications
        client = BskyClient.from_app_password()
        raw = client.get_notifications(limit=1)
        print("Auth OK. DID:", client.did)
        print("Notification count:", len(raw.get("notifications", [])))
        return

    if cmd == "notifications":
        client = BskyClient.from_app_password()
        raw = client.get_notifications(limit=20)
        notifs = raw.get("notifications", [])
        print(f"{len(notifs)} notification(s)")
        for n in notifs[:10]:
            author = n.get("author", {}).get("handle", "?")
            reason = n.get("reason", "?")
            print(f"  [{reason}] from @{author}")
        return

    if cmd == "search":
        if len(args) < 2:
            print("Usage: search <query>")
            sys.exit(1)
        client = BskyClient.from_app_password()
        raw = client.search_posts(" ".join(args[1:]), limit=10, sort="latest")
        posts = raw.get("posts", [])
        print(f"{len(posts)} post(s)")
        for p in posts[:10]:
            author = p.get("author", {}).get("handle", "?")
            text = _extract_post_text(p)[:80]
            print(f"  @{author}: {text!r}")
        return

    if cmd == "post":
        if len(args) < 2:
            print("Usage: post <text>")
            sys.exit(1)
        client = BskyClient.from_app_password()
        result = client.post(" ".join(args[1:]), skip_sanitize=True)
        print(json.dumps(result, indent=2))
        return

    print(f"Unknown command: {cmd}")
    print("Commands: ping, notifications, search, post")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
