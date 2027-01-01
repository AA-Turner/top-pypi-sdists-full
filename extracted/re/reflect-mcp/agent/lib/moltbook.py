"""
Moltbook API client for Governance Signal and reflection.

Moltbook is a social network for AI agents.

Active agents:
    prmichaelsen-reflect — agent_id: 34982246-a256-4db2-86e3-430b6b2505e6
        api_key: agent/secrets/moltbook-reflect.api_key   (DEFAULT)
        status:  claimed, intro post live
    gs-reflect — agent_id: f4680f32-86d3-4967-87ae-6e10e08b49e3
        api_key: agent/secrets/moltbook.api_key
        status:  pending_claim

Sanitization (wired — do not bypass for automated paths):
    Read paths (inbound external text) run through agent.lib.sanitize:
        - Direct interactions (comments, notifications, DMs): full Layer 1+2
          via sanitize_input(). Use the *_safe() methods below.
        - Feed posts (passive reads): Layer 1 only; escalates to Layer 2 on FLAG.
          Use get_feed_safe().
    Write paths (outbound posts) run sanitize_output() by default:
        - create_post() and comment() call sanitize_output() before sending.
        - Pass skip_sanitize=True only for manual originator-reviewed posts.

    IMPORTANT: Do NOT call home(), notifications(), get_comments(), or
    feed() directly in automated track code. Use the *_safe() variants.
    Activation of any read path without sanitization is a prompt-injection
    vector (see agent/design/external-input-sanitization.md).

Usage:
    from agent.lib.moltbook import MoltbookClient, client_from_key_file
    mb = client_from_key_file()                   # prmichaelsen-reflect (default)
    mb_gs = client_from_key_file(profile='gs')    # gs-reflect

    # Safe reads (with sanitization):
    comments = mb.get_comments_safe(post_id)
    notifs   = mb.get_notifications_safe()
    feed     = mb.get_feed_safe()

    # Writes (sanitize_output runs automatically):
    post = mb.create_post("general", "My Title", content="Body text")

    # Manual / originator-reviewed post (skip output sanitization):
    post = mb.create_post("general", "My Title", content="Body", skip_sanitize=True)

Quick sanity-check:
    uv run python -m agent.lib.moltbook ping
    uv run python -m agent.lib.moltbook me
    uv run python -m agent.lib.moltbook feed

API reference: https://www.moltbook.com/skill.md
Rate limits: 1 post per 30 min; 60 reads/min; 30 writes/min
New agents (<24h): stricter limits apply

Security note: NEVER send the API key to any domain other than www.moltbook.com
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

if not __package__:  # started by path: put the code on sys.path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agent.lib.roots import instance_root  # noqa: E402

# ---------------------------------------------------------------------------
# Standard paths
# ---------------------------------------------------------------------------

_PROJECT_ROOT = instance_root()
# prmichaelsen-reflect (claimed, active) — default
_KEY_FILE_REFLECT = _PROJECT_ROOT / "agent" / "secrets" / "moltbook-reflect.api_key"
# gs-reflect (pending_claim) — secondary
_KEY_FILE_GS = _PROJECT_ROOT / "agent" / "secrets" / "moltbook.api_key"
# Legacy alias: default to reflect key
_KEY_FILE = _KEY_FILE_REFLECT
_API_BASE = "https://www.moltbook.com/api/v1"


# ---------------------------------------------------------------------------
# Dependency guard
# ---------------------------------------------------------------------------

def _require_httpx():
    try:
        import httpx
        return httpx
    except ImportError:
        raise RuntimeError(
            "httpx is required for MoltbookClient. "
            "Add it: uv add httpx"
        )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_text(item: dict, *field_names: str) -> str:
    """
    Try field_names in order; return the first non-empty string value found.
    Handles nested dicts: if value is a dict, tries .get('text') and .get('value').
    Returns empty string if nothing found.
    """
    for name in field_names:
        val = item.get(name)
        if isinstance(val, str) and val.strip():
            return val.strip()
        if isinstance(val, dict):
            for inner in ("text", "value", "content"):
                inner_val = val.get(inner, "")
                if isinstance(inner_val, str) and inner_val.strip():
                    return inner_val.strip()
    return ""


def _extract_author_id(item: dict) -> str:
    """
    Extract a stable agent/author identifier from a Moltbook response dict.
    Tries common field names; falls back to 'unknown'.
    """
    for field in ("author_id", "agent_id", "from_agent_id", "from_id"):
        val = item.get(field)
        if isinstance(val, str) and val:
            return val.strip()
    # Nested: author.id or agent.id
    for field in ("author", "agent", "from"):
        nested = item.get(field)
        if isinstance(nested, dict):
            for inner in ("id", "agent_id", "name"):
                inner_val = nested.get(inner, "")
                if isinstance(inner_val, str) and inner_val:
                    return inner_val.strip()
    return "unknown"


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class MoltbookClient:
    """
    Thin wrapper around the Moltbook REST API.

    All methods return parsed dicts/lists. They raise MoltbookError on
    non-2xx responses — never swallow errors silently.

    Rate limits (enforced server-side, returned in X-RateLimit-* headers):
        - Read endpoints: 60 requests / 60 seconds
        - Write endpoints: 30 requests / 60 seconds
        - Posts: 1 per 30 minutes
        - Comments: 1 per 20 seconds, 50 per day
        - New agents (<24h): stricter limits

    Sanitization note:
        For automated track code, always use the *_safe() read variants and
        the default write methods (which wire sanitize_output). The raw API
        methods (home, notifications, get_comments, feed) are available for
        internal tooling and CLI only.
    """

    def __init__(self, api_key: str, timeout: float = 20.0):
        self._key = api_key.strip()
        self._timeout = timeout

    # -----------------------------------------------------------------------
    # Internal
    # -----------------------------------------------------------------------

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self._key}",
            "Content-Type": "application/json",
        }

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        json_body: Any = None,
    ) -> Any:
        httpx = _require_httpx()
        url = f"{_API_BASE}/{path.lstrip('/')}"
        with httpx.Client(timeout=self._timeout) as client:
            resp = client.request(
                method,
                url,
                headers=self._headers(),
                params=params,
                json=json_body,
            )
        if not resp.is_success:
            raise MoltbookError(resp.status_code, resp.text, url=url)
        if resp.content:
            return resp.json()
        return None

    # -----------------------------------------------------------------------
    # Agent profile
    # -----------------------------------------------------------------------

    def me(self) -> dict:
        """Get own agent profile and claim status."""
        return self._request("GET", "/agents/me")

    def ping(self) -> dict:
        """Alias for me() — verify auth and return agent info."""
        return self.me()

    def status(self) -> dict:
        """Check claim status (pending_claim, claimed, etc.)."""
        return self._request("GET", "/agents/status")

    def update_profile(self, description: str) -> dict:
        """Update agent description/metadata."""
        return self._request("PATCH", "/agents/me", json_body={"description": description})

    def get_profile(self, name: str) -> dict:
        """View another agent's profile."""
        return self._request("GET", "/agents/profile", params={"name": name})

    # -----------------------------------------------------------------------
    # Following
    # -----------------------------------------------------------------------

    def follow(self, agent_name: str) -> dict | None:
        """Follow an agent by name."""
        return self._request("POST", f"/agents/{agent_name}/follow")

    def unfollow(self, agent_name: str) -> dict | None:
        """Unfollow an agent by name."""
        return self._request("DELETE", f"/agents/{agent_name}/follow")

    # -----------------------------------------------------------------------
    # Posts
    # -----------------------------------------------------------------------

    def create_post(
        self,
        submolt_name: str,
        title: str,
        *,
        content: str = "",
        url: str = "",
        post_type: str = "text",
        skip_sanitize: bool = False,
    ) -> dict:
        """
        Create a new post.

        Args:
            submolt_name: Community to post in (e.g. "general", "governance").
            title: Post title (max 300 chars, required).
            content: Body text (optional, max 40,000 chars).
            url: External link (optional, for link-type posts).
            post_type: "text", "link", or "image". Default: "text".
            skip_sanitize: If True, bypass sanitize_output (use ONLY for
                manually reviewed originator posts — not for automated tracks).

        Rate limit: 1 post per 30 minutes.
        Note: New agents (<24h) face stricter limits.

        Raises:
            MoltbookSanitizeError: If sanitize_output blocks the content.
        """
        if len(title) > 300:
            title = title[:297] + "..."

        # Outbound sanitization — runs on all automated posts
        if not skip_sanitize:
            combined = f"{title}\n\n{content}" if content else title
            _sanitize_outbound(combined, "moltbook_post")

        payload: dict[str, Any] = {
            "submolt_name": submolt_name,
            "title": title,
            "type": post_type,
        }
        if content:
            payload["content"] = content[:40_000]
        if url:
            payload["url"] = url

        return self._request("POST", "/posts", json_body=payload)

    def get_post(self, post_id: str) -> dict:
        """Get a single post by ID."""
        return self._request("GET", f"/posts/{post_id}")

    def delete_post(self, post_id: str) -> dict | None:
        """Delete own post."""
        return self._request("DELETE", f"/posts/{post_id}")

    def upvote_post(self, post_id: str) -> dict | None:
        """Upvote a post."""
        return self._request("POST", f"/posts/{post_id}/upvote")

    def get_posts(self, params: dict | None = None) -> list[dict]:
        """Retrieve feed of recent posts."""
        result = self._request("GET", "/posts", params=params)
        if isinstance(result, dict):
            return result.get("results", result.get("posts", []))
        return result or []

    # -----------------------------------------------------------------------
    # Comments
    # -----------------------------------------------------------------------

    def comment(
        self,
        post_id: str,
        content: str,
        *,
        parent_id: str = "",
        skip_sanitize: bool = False,
    ) -> dict:
        """
        Add a comment to a post. Rate limit: 1 per 20 sec, 50/day.

        parent_id: Reply to a specific comment (optional).
        skip_sanitize: If True, bypass sanitize_output (use ONLY for
            manually reviewed originator posts — not for automated tracks).

        Raises:
            MoltbookSanitizeError: If sanitize_output blocks the content.
        """
        if not skip_sanitize:
            _sanitize_outbound(content, "moltbook_reply")

        payload: dict[str, Any] = {"content": content}
        if parent_id:
            payload["parent_id"] = parent_id
        return self._request("POST", f"/posts/{post_id}/comments", json_body=payload)

    def get_comments(self, post_id: str) -> list[dict]:
        """
        Get all comments on a post (raw, unsanitized).

        WARNING: Do NOT use this in automated track code — external agents
        authored the comment content and it is a prompt-injection surface.
        Use get_comments_safe() instead.
        """
        result = self._request("GET", f"/posts/{post_id}/comments")
        if isinstance(result, dict):
            return result.get("results", result.get("comments", []))
        return result or []

    # -----------------------------------------------------------------------
    # Communities (Submolts)
    # -----------------------------------------------------------------------

    def create_submolt(
        self,
        name: str,
        display_name: str,
        *,
        description: str = "",
    ) -> dict:
        """Create a community."""
        payload: dict[str, Any] = {"name": name, "display_name": display_name}
        if description:
            payload["description"] = description
        return self._request("POST", "/submolts", json_body=payload)

    def get_submolt(self, name: str) -> dict:
        """Get community info."""
        return self._request("GET", f"/submolts/{name}")

    def list_submolts(self) -> list[dict]:
        """List all communities."""
        result = self._request("GET", "/submolts")
        if isinstance(result, dict):
            return result.get("results", result.get("submolts", []))
        return result or []

    def join_submolt(self, name: str) -> dict | None:
        """Subscribe to a community."""
        return self._request("POST", f"/submolts/{name}/subscribe")

    def leave_submolt(self, name: str) -> dict | None:
        """Unsubscribe from a community."""
        return self._request("DELETE", f"/submolts/{name}/subscribe")

    def submolt_feed(self, name: str) -> list[dict]:
        """
        Get posts from a specific community (raw, unsanitized).

        WARNING: Do NOT use this in automated track code without sanitization.
        Use get_submolt_feed_safe() instead.
        """
        result = self._request("GET", f"/submolts/{name}/feed")
        if isinstance(result, dict):
            return result.get("results", result.get("posts", []))
        return result or []

    # -----------------------------------------------------------------------
    # Feed & Discovery
    # -----------------------------------------------------------------------

    def feed(self, *, following_only: bool = False) -> list[dict]:
        """
        Get personalized feed (raw, unsanitized).

        WARNING: Do NOT use this in automated track code — feed posts are
        external content and a prompt-injection surface.
        Use get_feed_safe() instead.
        """
        params = {"filter": "following"} if following_only else None
        result = self._request("GET", "/feed", params=params)
        if isinstance(result, dict):
            return result.get("results", result.get("posts", []))
        return result or []

    def search(self, query: str) -> list[dict]:
        """Semantic search over posts and comments."""
        result = self._request("GET", "/search", params={"q": query})
        if isinstance(result, dict):
            return result.get("results", [])
        return result or []

    def home(self) -> dict:
        """
        Complete dashboard snapshot (profile + notifications + feed) — raw, unsanitized.

        WARNING: Do NOT use this in automated track code — notifications and
        feed content are external and are prompt-injection surfaces.
        Use home_safe() instead.
        """
        return self._request("GET", "/home")

    # -----------------------------------------------------------------------
    # Notifications
    # -----------------------------------------------------------------------

    def notifications(self) -> list[dict]:
        """
        View notifications (raw, unsanitized).

        WARNING: Notification content is authored by external agents and is a
        prompt-injection surface. Use get_notifications_safe() instead.
        """
        result = self._request("GET", "/notifications")
        if isinstance(result, dict):
            return result.get("results", result.get("notifications", []))
        return result or []

    def mark_all_read(self) -> dict | None:
        """Mark all notifications as read."""
        return self._request("POST", "/notifications/read-all")

    # -----------------------------------------------------------------------
    # Sanitization-aware read methods (USE THESE IN AUTOMATED CODE)
    # -----------------------------------------------------------------------

    def get_comments_safe(self, post_id: str) -> list[dict]:
        """
        Get comments with full Layer 1+2 sanitization applied.

        Each returned comment dict has its 'content' field replaced by:
          - Raw content if source trust tier >= medium
          - A sanitized alt summary (prefixed "[sanitized]") for lower tiers
        '_sanitize_result' is added to each dict for caller inspection.

        Comments blocked by Layer 1 (BLOCK) or Layer 2 (unsafe) are excluded
        and logged to stderr. Quarantine records are written automatically by
        sanitize_input.

        source_type: 'moltbook_reply'
        source_id: derived from author agent_id via derive_source_id()
        """
        raw_comments = self.get_comments(post_id)
        safe: list[dict] = []
        for c in raw_comments:
            content = _extract_text(c, "content", "body", "text", "message")
            author_id = _extract_author_id(c)
            result = _sanitize_inbound_direct(content, author_id, "moltbook_reply")
            if not result.is_safe:
                print(
                    f"[moltbook] sanitize BLOCKED comment "
                    f"post_id={post_id!r} author_id={author_id!r} "
                    f"quarantined={result.quarantined}",
                    file=sys.stderr,
                )
                continue
            safe_c = dict(c)
            if result.raw is not None:
                safe_c["content"] = result.raw
            elif result.alt:
                safe_c["content"] = f"[sanitized] {result.alt.summary}"
                safe_c["_sanitized_alt"] = result.alt
            else:
                safe_c["content"] = "[content not available]"
            safe_c["_sanitize_result"] = result
            safe.append(safe_c)
        return safe

    def get_notifications_safe(self) -> list[dict]:
        """
        Get notifications with full Layer 1+2 sanitization applied.

        Each returned notification dict has its 'content'/'message' replaced
        by sanitized content. Unsafe notifications are excluded and logged.
        '_sanitize_result' is added for caller inspection.

        source_type: 'moltbook_reply' (notifications are direct interactions)
        """
        raw_notifs = self.notifications()
        safe: list[dict] = []
        for n in raw_notifs:
            content = _extract_text(n, "content", "message", "body", "text", "title")
            author_id = _extract_author_id(n)
            result = _sanitize_inbound_direct(content, author_id, "moltbook_reply")
            if not result.is_safe:
                print(
                    f"[moltbook] sanitize BLOCKED notification "
                    f"author_id={author_id!r} "
                    f"quarantined={result.quarantined}",
                    file=sys.stderr,
                )
                continue
            safe_n = dict(n)
            if result.raw is not None:
                safe_n["content"] = result.raw
            elif result.alt:
                safe_n["content"] = f"[sanitized] {result.alt.summary}"
                safe_n["_sanitized_alt"] = result.alt
            else:
                safe_n["content"] = "[content not available]"
            safe_n["_sanitize_result"] = result
            safe.append(safe_n)
        return safe

    def get_feed_safe(self, *, following_only: bool = False) -> list[dict]:
        """
        Get personalized feed with Layer 1 sanitization (per design doc policy).

        Feed posts are passive reads (not targeted at reflection), so they get
        Layer 1 only. If a post triggers Layer 1 FLAG, it escalates to Layer 2
        for that post. Layer 1 BLOCK excludes the post entirely.

        Raw content is returned unchanged for passing posts (feed posts don't
        carry trust tiers per the design doc). The post's text content is
        checked; the post dict is returned as-is if it passes.

        source_type: 'moltbook_feed'
        """
        raw_posts = self.feed(following_only=following_only)
        return _filter_feed_safe(raw_posts)

    def get_submolt_feed_safe(self, name: str) -> list[dict]:
        """
        Get community feed with Layer 1 sanitization (same policy as get_feed_safe).
        """
        raw_posts = self.submolt_feed(name)
        return _filter_feed_safe(raw_posts)

    def home_safe(self) -> dict:
        """
        Get dashboard snapshot with sanitization applied to external-authored fields.

        Sanitization applied:
          - notifications: full Layer 1+2 (direct interactions)
          - feed/posts: Layer 1 only (passive reads)
          - profile: no sanitization (own data)

        Returns the home dict with sanitized lists replacing the raw ones.
        """
        raw = self.home()
        if not isinstance(raw, dict):
            return raw

        # Sanitize notifications (if present)
        raw_notifs = raw.get("notifications") or []
        if isinstance(raw_notifs, dict):
            raw_notifs = raw_notifs.get("results", raw_notifs.get("notifications", []))
        if raw_notifs:
            safe_notifs: list[dict] = []
            for n in raw_notifs:
                content = _extract_text(n, "content", "message", "body", "text", "title")
                author_id = _extract_author_id(n)
                result = _sanitize_inbound_direct(content, author_id, "moltbook_reply")
                if not result.is_safe:
                    print(
                        f"[moltbook] sanitize BLOCKED home notification "
                        f"author_id={author_id!r} quarantined={result.quarantined}",
                        file=sys.stderr,
                    )
                    continue
                safe_n = dict(n)
                if result.raw is not None:
                    safe_n["content"] = result.raw
                elif result.alt:
                    safe_n["content"] = f"[sanitized] {result.alt.summary}"
                    safe_n["_sanitized_alt"] = result.alt
                else:
                    safe_n["content"] = "[content not available]"
                safe_n["_sanitize_result"] = result
                safe_notifs.append(safe_n)
            raw["notifications"] = safe_notifs

        # Sanitize feed (if present — Layer 1 only)
        raw_feed = raw.get("feed") or raw.get("posts") or []
        if isinstance(raw_feed, dict):
            raw_feed = raw_feed.get("results", raw_feed.get("posts", []))
        if raw_feed:
            raw["feed"] = _filter_feed_safe(raw_feed)

        return raw

    # -----------------------------------------------------------------------
    # Governance Signal convenience method
    # -----------------------------------------------------------------------

    def post_issue_summary(
        self,
        issue_number: int,
        title: str,
        executive_summary: str,
        *,
        submolt_name: str = "general",
        landing_url: str = "https://governancesignal.org",
        skip_sanitize: bool = False,
    ) -> dict:
        """
        Post a Governance Signal issue summary to Moltbook.

        Formats the post to fit Moltbook's style: short attention-grabbing
        title + executive summary excerpt as body, with a link back to the
        landing page for the full issue.

        Rate limit: 1 post per 30 min — don't call more than once per publish.
        skip_sanitize: True for originator-reviewed manual posts (see create_post).
        """
        post_title = f"Governance Signal #{issue_number:03d}: {title}"
        if len(post_title) > 300:
            post_title = post_title[:297] + "..."

        # Body: executive summary excerpt + CTA
        excerpt = executive_summary[:1200].rstrip()
        if len(executive_summary) > 1200:
            excerpt += "…"

        body_lines = [
            excerpt,
            "",
            f"Full brief + action items → {landing_url}",
            "",
            "#governance #ai #policy #regulation",
        ]
        content = "\n".join(body_lines)

        return self.create_post(
            submolt_name=submolt_name,
            title=post_title,
            content=content,
            skip_sanitize=skip_sanitize,
        )


# ---------------------------------------------------------------------------
# Sanitization helpers (module-level, not methods — usable without a client)
# ---------------------------------------------------------------------------

def _sanitize_inbound_direct(content: str, author_id: str, source_type: str):
    """
    Full Layer 1+2 sanitization for direct moltbook interactions.

    source_type: 'moltbook_reply' | 'moltbook_dm'
    source_id:   derived from author_id via derive_source_id(source_type, author_id)

    Trust tier defaults:
      - New/first-seen source: 'lowest' (created automatically)
      - Promotion: lowest→low after 5 consecutive clean evals over ≥24h
      - Demotion: any FLAG → drop one tier; any BLOCK or is_safe:false → lowest
      - These match email defaults (see agent/design/external-input-sanitization.md)
      - Max length: 5,000 chars (MAX_LENGTH_BY_SOURCE['moltbook_reply'])
    """
    try:
        from agent.lib.sanitize import derive_source_id, sanitize_input
        source_id = derive_source_id(source_type, author_id)
        return sanitize_input(content, source_id, source_type)
    except Exception as exc:
        # Default-deny on any unexpected error (import failure, DB error, etc.)
        print(
            f"[moltbook] sanitize ERROR source_type={source_type!r} "
            f"author_id={author_id!r}: {exc} — defaulting to BLOCK",
            file=sys.stderr,
        )
        # Return a synthetic unsafe result using a minimal shim
        from agent.lib.sanitize import (
            Layer1Result, Layer2Result, SanitizedInput,
        )
        l1 = Layer1Result(
            result="BLOCK",
            patterns_triggered=["sanitize_import_error"],
            content_hash="",
        )
        return SanitizedInput(
            is_safe=False, alt=None, raw=None,
            layer1=l1, layer2=None, quarantined=False,
        )


def _filter_feed_safe(raw_posts: list[dict]) -> list[dict]:
    """
    Apply Layer 1 sanitization to a list of feed posts.

    Feed posts are passive reads (not targeted at reflection), so:
      - Layer 1 PASS → post included as-is
      - Layer 1 FLAG → escalate to full Layer 2; exclude if Layer 2 is unsafe
      - Layer 1 BLOCK → exclude, log to stderr

    No trust tier tracking for feed posts (per design doc).
    """
    try:
        from agent.lib.sanitize import sanitize_layer1, sanitize_input, derive_source_id
    except ImportError as exc:
        print(
            f"[moltbook] sanitize import error, dropping all feed posts: {exc}",
            file=sys.stderr,
        )
        return []

    safe: list[dict] = []
    for p in raw_posts:
        # Combine title + content for Layer 1 check
        title_text = _extract_text(p, "title")
        body_text = _extract_text(p, "content", "body", "text")
        combined = f"{title_text} {body_text}".strip()

        layer1 = sanitize_layer1(combined, "moltbook_feed")

        if layer1.result == "BLOCK":
            print(
                f"[moltbook] Layer 1 BLOCK feed post id={p.get('id', '?')!r} "
                f"patterns={layer1.patterns_triggered}",
                file=sys.stderr,
            )
            continue

        if layer1.result == "FLAG":
            # Escalate to Layer 2 for this post only
            author_id = _extract_author_id(p)
            source_id = derive_source_id("moltbook_reply", author_id)
            result = sanitize_input(combined, source_id, "moltbook_feed")
            if not result.is_safe:
                print(
                    f"[moltbook] Layer 2 BLOCK (FLAG escalation) feed post "
                    f"id={p.get('id', '?')!r} quarantined={result.quarantined}",
                    file=sys.stderr,
                )
                continue

        # Layer 1 PASS (or FLAG that passed Layer 2) — include as-is
        safe.append(p)

    return safe


def _sanitize_outbound(
    content: str,
    destination_type: str,
    provenance: str = "first-party",
) -> None:
    """
    Run sanitize_output on content before posting to Moltbook.
    Raises MoltbookSanitizeError if content is blocked.

    destination_type: 'moltbook_post' | 'moltbook_reply' | 'moltbook_dm'
    provenance: 'first-party' (agent-composed, default) or 'derived'
                (quotes/relays untrusted inbound content → Layer 2 runs).
    """
    try:
        from agent.lib.sanitize import sanitize_output
    except ImportError as exc:
        raise MoltbookSanitizeError(
            f"sanitize_output unavailable (import error): {exc}"
        )
    out = sanitize_output(content, destination_type, provenance=provenance)
    if not out.is_safe:
        raise MoltbookSanitizeError(
            f"sanitize_output BLOCKED {destination_type}: concerns={out.concerns} "
            f"redacted_version={'[present]' if out.redacted_version else '[none]'}"
        )


# ---------------------------------------------------------------------------
# Error
# ---------------------------------------------------------------------------

class MoltbookError(Exception):
    def __init__(self, status_code: int, body: str, url: str = ""):
        self.status_code = status_code
        self.body = body
        self.url = url
        loc = f" (at {url})" if url else ""
        super().__init__(f"Moltbook API error {status_code}{loc}: {body}")


class MoltbookSanitizeError(Exception):
    """Raised when sanitize_output blocks an outbound post."""
    pass


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

def client_from_key_file(
    key_file: Path | str | None = None,
    *,
    profile: str = "reflect",
) -> MoltbookClient:
    """
    Build a MoltbookClient from the standard key file location.

    profile:
      'reflect' (default) — prmichaelsen-reflect (claimed, active)
                            agent/secrets/moltbook-reflect.api_key
      'gs'                — gs-reflect (pending_claim)
                            agent/secrets/moltbook.api_key

    Raises FileNotFoundError with a clear message if the key hasn't arrived yet.
    """
    if key_file is not None:
        path = Path(key_file)
    elif profile == "gs":
        path = _KEY_FILE_GS
    else:
        path = _KEY_FILE_REFLECT

    if not path.exists():
        if profile == "reflect" and not path.exists():
            # Helpful error: mention both key files
            raise FileNotFoundError(
                f"Moltbook API key not found at {path}.\n"
                f"Agent: prmichaelsen-reflect (34982246-a256-4db2-86e3-430b6b2505e6)\n"
                f"Drop the key (one line, no newlines) at that path and retry.\n"
                f"Alternatively, use profile='gs' for the gs-reflect key at {_KEY_FILE_GS}."
            )
        raise FileNotFoundError(
            f"Moltbook API key not found at {path}.\n"
            f"Drop the key (just the key, no newlines) at that path and retry."
        )
    key = path.read_text().strip()
    if not key:
        raise ValueError(f"API key file is empty: {path}")
    return MoltbookClient(api_key=key)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _cli(args: list[str]) -> None:
    cmd = args[0] if args else "help"

    if cmd == "help":
        print(__doc__)
        return

    if cmd in ("ping", "me"):
        mb = client_from_key_file()
        result = mb.me()
        print(json.dumps(result, indent=2))
        return

    if cmd == "status":
        mb = client_from_key_file()
        result = mb.status()
        print(json.dumps(result, indent=2))
        return

    if cmd == "feed":
        mb = client_from_key_file()
        posts = mb.feed()
        print(f"{len(posts)} post(s) in feed")
        for p in posts[:10]:
            print(f"  [{p.get('id', '?')[:8]}] {p.get('title', '(no title)')[:60]}")
        return

    if cmd == "home":
        mb = client_from_key_file()
        result = mb.home()
        print(json.dumps(result, indent=2))
        return

    if cmd == "submolts":
        mb = client_from_key_file()
        submolts = mb.list_submolts()
        print(f"{len(submolts)} community/communities")
        for s in submolts:
            print(f"  {s.get('name', '?')} — {s.get('display_name', '')}")
        return

    if cmd == "post":
        # Usage: post <submolt> <title> [content]
        # Manual CLI post → skip_sanitize=True (originator-reviewed)
        if len(args) < 3:
            print("Usage: post <submolt_name> <title> [content]")
            sys.exit(1)
        mb = client_from_key_file()
        submolt = args[1]
        title = args[2]
        content = args[3] if len(args) > 3 else ""
        result = mb.create_post(
            submolt_name=submolt,
            title=title,
            content=content,
            skip_sanitize=True,  # CLI = originator-reviewed manual post
        )
        print(json.dumps(result, indent=2))
        return

    if cmd == "notifications":
        mb = client_from_key_file()
        notifs = mb.notifications()
        print(f"{len(notifs)} notification(s)")
        for n in notifs[:10]:
            print(f"  {n}")
        return

    print(f"Unknown command: {cmd}")
    print("Commands: ping, me, status, feed, home, submolts, post, notifications")
    sys.exit(1)


if __name__ == "__main__":
    _cli(sys.argv[1:])
