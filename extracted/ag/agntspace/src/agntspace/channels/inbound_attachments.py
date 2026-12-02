"""File inbound channel attachments through the shared router.

Telegram and web chat already resolve a destination, write the bytes, and
call ``record_delivery``. The other channels used to drop a file-only event
or replace it with a type placeholder, so ``route_attachment(when="last")``
had nothing to move and a caption cue never ran.

This module is the shared half those channels call once they hold bytes:

- ``fetch_authenticated`` downloads only from an allowlisted host, over
  HTTPS, with the channel's own credential. A URL from the webhook is never
  fetched just because it was in the payload.
- ``file_inbound_bytes`` uses the same directive → caption → default walk
  as web chat (the intent tier stays on Telegram, which can read the image).
  ``open_loop`` falls back to the default here: these channels do not have
  the open-loop writer wired, and saying a buy-item was captured would be
  a fabricated capability.
- The reply names the path that was written, or the reason the file was
  not stored. It never says the attachment was locked.

Baileys already extracts document text and describes images. That path
stays. Filing is additional, and it is skipped entirely when the router
is not wired so an unwired bridge does not grow a new failure sentence.
"""

from __future__ import annotations

import ipaddress
import json
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

log = logging.getLogger(__name__)

MAX_INBOUND_BYTES = 25_000_000  # arch:deterministic — shared inbound download ceiling
_MAX_REDIRECTS = 3  # arch:deterministic — redirect hop cap before the fetch stops
_MEDIA_ID = re.compile(r"^[A-Za-z0-9_-]{1,256}$")
_MXC_PART = re.compile(r"^[A-Za-z0-9._-]{1,255}$")
_DENY_EXT = frozenset({  # arch:deterministic — refused filename suffixes
    ".exe", ".bat", ".cmd", ".com", ".ps1", ".js", ".html", ".htm",
    ".svg", ".msi", ".dll", ".sh", ".scr", ".vbs",
})

# Hosts a channel may download from. A leading dot is a suffix rule.
DISCORD_HOSTS = ("cdn.discordapp.com", "media.discordapp.net")
SLACK_HOSTS = ("files.slack.com",)
GRAPH_MEDIA_HOSTS = ("lookaside.fbsbx.com", ".fbcdn.net", ".fbsbx.com", ".whatsapp.net")
MESSENGER_HOSTS = (".fbcdn.net", ".facebook.com", ".fbsbx.com")

Opener = Callable[[str, dict[str, str]], Awaitable[tuple[int, bytes, str]]]


class FetchRefused(Exception):
    """A download that must not happen, or that failed with a named reason."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


@dataclass
class Retrieved:
    """Bytes already in hand, or a refusal from the retrieval step."""

    data: bytes = b""
    media_type: str = ""
    filename_hint: str = ""
    error_code: str = ""
    error_detail: str = ""


@dataclass
class FileOutcome:
    """One attachment after the write attempt."""

    filename: str = ""
    logical_path: str = ""
    destination: str = ""
    target: str = ""
    error_code: str = ""
    error_detail: str = ""


def filename_chat_token(chat_id: str) -> str:
    """Filename-safe chat id. Digits, letters, and ``-._+`` stay.

    Telegram ids, including a leading ``-`` on a supergroup, are unchanged.
    ``!`` and ``:`` (Matrix room ids) are dropped so the name is legal on
    Windows and matches what disk recovery looks for.
    """
    token = re.sub(r"[^A-Za-z0-9._+-]", "", str(chat_id or ""))
    return token[:80]


def delivery_filename_prefix(conv: str) -> str:
    """Prefix shared by the writer and ``AttachmentRouter`` disk recovery.

    ``channel-<name>-<chat_id>`` becomes ``<name>-<safe chat id>-``.
    Anything else is the web-chat prefix (UUID conversation ids).
    """
    parts = str(conv or "").split("-")
    if len(parts) >= 3 and parts[0] == "channel":
        channel, chat_id = parts[1], "-".join(parts[2:])
        token = filename_chat_token(chat_id)
        if channel and token:
            return f"{channel}-{token}-"
        return ""
    from agntspace.channels.web_attachments import web_delivery_id

    compact = web_delivery_id(conv)
    if not compact:
        return ""
    return f"web-{compact}-"


def _loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def host_allowed(host: str, allowed_hosts: tuple[str, ...]) -> bool:
    name = str(host or "").lower().rstrip(".")
    if not name or _is_ip(name):
        return False
    for rule in allowed_hosts:
        item = str(rule or "").lower().rstrip(".")
        if not item:
            continue
        if item.startswith("."):
            bare = item[1:]
            if name == bare or name.endswith(item):
                return True
        elif name == item:
            return True
    return False


def _check_url(
    url: str,
    *,
    allowed_hosts: tuple[str, ...],
    allow_http_loopback: bool,
) -> None:
    parsed = urlsplit(str(url or "").strip())
    host = (parsed.hostname or "").lower()
    if parsed.username or parsed.password:
        raise FetchRefused("url_credentials", "the url contained credentials")
    if not host:
        raise FetchRefused("missing_url", "the download url was empty")
    scheme = parsed.scheme.lower()
    loopback = _loopback(host)
    if scheme == "https":
        if parsed.port not in (None, 443):
            raise FetchRefused("port_refused", "only port 443 is accepted")
    elif scheme == "http" and allow_http_loopback and loopback:
        pass
    else:
        raise FetchRefused("scheme_refused", "only https is accepted")
    if _is_ip(host):
        if not (allow_http_loopback and loopback):
            raise FetchRefused("host_refused", "ip hosts are not accepted")
        return
    if not host_allowed(host, allowed_hosts):
        raise FetchRefused("host_refused", f"host not allowed: {host}")


async def _default_opener(url: str, headers: dict[str, str]) -> tuple[int, bytes, str]:
    import httpx

    async with httpx.AsyncClient(timeout=30, follow_redirects=False) as client:
        async with client.stream("GET", url, headers=headers) as resp:
            location = resp.headers.get("location", "")
            if resp.status_code in {301, 302, 303, 307, 308}:
                return resp.status_code, b"", location
            length = resp.headers.get("content-length")
            if length:
                try:
                    if int(length) > MAX_INBOUND_BYTES:
                        raise FetchRefused("too_large", "the file is over 25 MB")
                except ValueError:
                    pass
            chunks: list[bytes] = []
            total = 0
            async for chunk in resp.aiter_bytes():
                total += len(chunk)
                if total > MAX_INBOUND_BYTES:
                    raise FetchRefused("too_large", "the file is over 25 MB")
                chunks.append(chunk)
            return resp.status_code, b"".join(chunks), ""


async def fetch_authenticated(
    url: str,
    *,
    headers: dict[str, str],
    allowed_hosts: tuple[str, ...],
    opener: Opener | None = None,
    allow_http_loopback: bool = False,
) -> bytes:
    """GET ``url`` if and only if every hop stays on ``allowed_hosts``.

    Redirects are followed by hand so a 302 cannot leave the allowlist.
    The opener is not called for a url this function has already refused.
    """
    get = opener or _default_opener
    current = str(url or "").strip()
    for _hop in range(_MAX_REDIRECTS + 1):
        _check_url(
            current,
            allowed_hosts=allowed_hosts,
            allow_http_loopback=allow_http_loopback,
        )
        try:
            status, body, location = await get(current, dict(headers))
        except FetchRefused:
            raise
        except (OSError, TimeoutError) as exc:
            log.warning("inbound fetch transport failed host=%s", urlsplit(current).hostname)
            raise FetchRefused("transport", "the download did not complete") from exc
        if status in {301, 302, 303, 307, 308}:
            if not location:
                raise FetchRefused("redirect_refused", "the redirect had no destination")
            current = urljoin(current, location)
            continue
        if status != 200:
            raise FetchRefused("http_status", f"the download returned HTTP {status}")
        if len(body) > MAX_INBOUND_BYTES:
            raise FetchRefused("too_large", "the file is over 25 MB")
        if not body:
            raise FetchRefused("empty", "the file had no bytes")
        return body
    raise FetchRefused("redirect_refused", "too many redirects")


async def fetch_graph_media(
    media_id: str,
    token: str,
    *,
    opener: Opener | None = None,
) -> bytes:
    """WhatsApp Cloud / Messenger media: Graph id first, then the returned url.

    The webhook's media id is the only input. The download url comes from
    Graph, and that second hop is allowlisted again.
    """
    if not _MEDIA_ID.fullmatch(str(media_id or "")):
        raise FetchRefused("bad_media_id", "the media id is not a Graph id")
    if not token:
        raise FetchRefused("no_token", "the channel has no access token")
    meta_url = f"https://graph.facebook.com/v21.0/{media_id}"
    get = opener or _default_opener
    headers = {"Authorization": f"Bearer {token}"}
    try:
        status, body, _location = await get(meta_url, headers)
    except FetchRefused:
        raise
    except (OSError, TimeoutError) as exc:
        raise FetchRefused("transport", "Graph media lookup did not complete") from exc
    if status != 200:
        raise FetchRefused("media_metadata", f"Graph returned HTTP {status}")
    try:
        payload = json.loads(body)
    except json.JSONDecodeError as exc:
        raise FetchRefused("media_metadata", "Graph did not return JSON") from exc
    if not isinstance(payload, dict):
        raise FetchRefused("media_metadata", "Graph did not return a media record")
    download = str(payload.get("url") or "")
    if not download:
        raise FetchRefused("media_metadata", "Graph did not return a download url")
    return await fetch_authenticated(
        download,
        headers=headers,
        allowed_hosts=GRAPH_MEDIA_HOSTS,
        opener=opener,
    )


def mxc_download_url(homeserver: str, mxc: str) -> str:
    """Turn ``mxc://server/id`` into that homeserver's authenticated media url.

    An ``https`` url in the event is not a Matrix file. Callers refuse it
    before asking this function.
    """
    parsed = urlsplit(str(mxc or "").strip())
    if parsed.scheme != "mxc":
        raise FetchRefused("bad_mxc", "Matrix files must use an mxc url")
    server = (parsed.hostname or "").lower()
    media_id = parsed.path.strip("/")
    if (
        not server
        or not media_id
        or "/" in media_id
        or ".." in server
        or ".." in media_id
        or not _MXC_PART.fullmatch(server)
        or not _MXC_PART.fullmatch(media_id)
    ):
        raise FetchRefused("bad_mxc", "the mxc url is not a media id")
    home = urlsplit(str(homeserver or "").strip())
    if home.scheme not in {"https", "http"} or not home.hostname:
        raise FetchRefused("bad_mxc", "the homeserver url is not usable")
    if home.scheme == "http" and not _loopback(home.hostname):
        raise FetchRefused("scheme_refused", "only https is accepted")
    return f"{home.scheme}://{home.netloc}/_matrix/client/v1/media/download/{server}/{media_id}"


def read_confined_file(filename: str, *, root: Path) -> bytes:
    """Read an iMessage attachment that stays under ``root`` after resolve."""
    raw = str(filename or "").strip()
    if not raw:
        raise FetchRefused("missing_file", "the attachment path was empty")
    expanded = Path(raw).expanduser()
    try:
        path = expanded.resolve()
        base = root.expanduser().resolve()
    except OSError as exc:
        raise FetchRefused("missing_file", "the attachment path could not be resolved") from exc
    if not path.is_relative_to(base):
        raise FetchRefused("path_escape", "the path is outside Messages attachments")
    if not path.is_file():
        raise FetchRefused("missing_file", "the attachment is not on disk")
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise FetchRefused("missing_file", "the attachment could not be read") from exc
    if size > MAX_INBOUND_BYTES:
        raise FetchRefused("too_large", "the file is over 25 MB")
    if size == 0:
        raise FetchRefused("empty", "the file had no bytes")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise FetchRefused("missing_file", "the attachment could not be read") from exc


def extension_for(filename_hint: str, media_type: str) -> str:
    from agntspace.channels.web_attachments import ext_for_media_type

    suffix = Path(str(filename_hint or "")).suffix.lower()
    if suffix == ".jpeg":
        suffix = ".jpg"
    if re.fullmatch(r"\.[a-z0-9]{1,8}", suffix) and suffix not in _DENY_EXT:
        return suffix
    return ext_for_media_type(media_type)


def _candidates_for(channel: Any) -> dict[str, list[dict]]:
    getter = getattr(channel, "_inbound_candidates", None)
    if not callable(getter):
        return {}
    try:
        got = getter()
    except Exception:
        log.exception("attachment candidate lookup failed on %s", getattr(channel, "name", "?"))
        return {}
    return got if isinstance(got, dict) else {}


def file_inbound_bytes(
    channel: Any,
    *,
    chat_id: str,
    data: bytes,
    media_type: str = "",
    filename_hint: str = "",
    caption: str = "",
    thread_ts: str = "",
) -> FileOutcome:
    """Write ``data`` to the resolved inbox and record the delivery.

    Returns an error outcome when the router is not wired. Nothing is written
    in that case, and the caller says so instead of claiming a destination.
    """
    from agntspace.channels.destination import channel_conversation_id
    from agntspace.channels.web_attachments import resolve_web_route

    router = getattr(channel, "_inbound_router", None)
    vault_paths = getattr(channel, "_inbound_paths", None)
    if router is None or vault_paths is None:
        return FileOutcome(
            error_code="routing_unwired",
            error_detail="attachment routing is not connected",
        )
    if not data:
        return FileOutcome(error_code="empty", error_detail="the file had no bytes")
    conv = channel_conversation_id(
        str(getattr(channel, "name", "") or ""),
        {"chat_id": str(chat_id or ""), "thread_ts": thread_ts},
    )
    prefix = delivery_filename_prefix(conv)
    if not prefix or not prefix.startswith(f"{channel.name}-"):
        return FileOutcome(
            error_code="bad_chat_id",
            error_detail="the chat id cannot be used in a filename",
        )
    destination, target, _label, source = resolve_web_route(
        router,
        conversation_id=conv,
        caption=caption,
        candidates=_candidates_for(channel),
    )
    if destination == "open_loop":
        destination = router.default_destination()
        target = ""
        source = "default"
    if destination == "finance":
        logical_dir = "finance/inbox"
    else:
        logical_dir = router.inbox_path(destination, target)
    try:
        inbox = Path(vault_paths.resolve(logical_dir))
    except Exception:
        log.exception("Could not resolve inbound inbox %s", logical_dir)
        return FileOutcome(error_code="inbox_unresolved", error_detail="the inbox path could not be resolved")
    try:
        inbox.mkdir(parents=True, exist_ok=True)
    except OSError:
        log.exception("Could not create inbound inbox %s", inbox)
        return FileOutcome(error_code="write_failed", error_detail="the inbox could not be created")
    ext = extension_for(filename_hint, media_type)
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d_%H%M%S")
    stem = f"{prefix}{timestamp}"
    target_file = inbox / f"{stem}{ext}"
    seq = 1
    while target_file.exists():
        target_file = inbox / f"{stem}-{seq}{ext}"
        seq += 1
    try:
        target_file.write_bytes(data)
    except OSError:
        log.exception("Failed to write inbound attachment to %s", target_file)
        return FileOutcome(error_code="write_failed", error_detail="the file could not be written")
    logical_path = f"{logical_dir}/{target_file.name}"
    try:
        router.record_delivery(
            conv,
            filename=target_file.name,
            logical_path=logical_path,
            destination=destination,
            target=target,
            draft_id="",
            caption=str(caption or ""),
        )
    except Exception:
        log.exception("Failed to record inbound delivery for %s", logical_path)
    log.info(
        "Inbound %s attachment %s → %s (destination=%s target=%s via %s)",
        getattr(channel, "name", "?"),
        target_file.name,
        logical_dir,
        destination,
        target or "-",
        source,
    )
    return FileOutcome(
        filename=target_file.name,
        logical_path=logical_path,
        destination=destination,
        target=target,
    )


def outcome_reply(outcomes: list[FileOutcome]) -> str:
    """What the channel tells the user. A path, or a reason. Never a lock."""
    parts: list[str] = []
    filed = [item for item in outcomes if item.logical_path]
    if len(filed) == 1:
        parts.append(f"Filed {filed[0].filename} to {filed[0].logical_path}.")
    elif filed:
        folder = filed[0].logical_path.rsplit("/", 1)[0]
        parts.append(f"Filed {len(filed)} files to {folder}/.")
    for item in outcomes:
        if item.error_code:
            parts.append(
                f"Could not save a file ({item.error_code}: {item.error_detail}). "
                "It was not stored."
            )
    return " ".join(parts)


def store_retrieved(
    channel: Any,
    *,
    chat_id: str,
    text: str,
    retrieved: list[Retrieved],
    thread_ts: str = "",
    quiet_when_unwired: bool = False,
) -> tuple[str, str | None]:
    """File already-retrieved bytes.

    Returns ``(text_for_agent, file_only_reply)``. ``file_only_reply`` is set
    when the event had no user text: the channel sends that sentence and does
    not call the agent. When the user also wrote something, failures are
    prefixed onto that text and the reply is ``None``.

    ``quiet_when_unwired`` is the Baileys case: media extraction already
    produced the agent text, and an unwired router must leave that text alone.
    """
    items = [item for item in retrieved if item is not None]
    if not items:
        return text, None
    router = getattr(channel, "_inbound_router", None)
    paths = getattr(channel, "_inbound_paths", None)
    if (router is None or paths is None) and quiet_when_unwired:
        return text, None
    outcomes: list[FileOutcome] = []
    for item in items:
        if item.error_code:
            outcomes.append(FileOutcome(error_code=item.error_code, error_detail=item.error_detail))
            continue
        outcomes.append(file_inbound_bytes(
            channel,
            chat_id=chat_id,
            data=item.data,
            media_type=item.media_type,
            filename_hint=item.filename_hint,
            caption=text,
            thread_ts=thread_ts,
        ))
    if str(text or "").strip():
        failed = [item for item in outcomes if item.error_code]
        if failed:
            return f"{outcome_reply(failed)}\n{text}", None
        return text, None
    reply = outcome_reply(outcomes)
    if not reply:
        reply = "Could not save a file (empty: the file had no bytes). It was not stored."
    return "", reply
