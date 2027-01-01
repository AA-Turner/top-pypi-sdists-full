# @scry.entry
# id: code.customer-chat-adapter~8332d8d1
# kind: code
# status: active
# weight: 0.8
# tags: ["scope:substrate", "substrate", "topic:customer-chat",
#        "customer-chat", "topic:S8", "S8", "kind:code", "code",
#        "substrate-evolution", "chat-adapter", "send_message",
#        "TransportAdapter", "Session", "WebhookEvent", "ChatMessage",
#        "demand-wake", "session-lifecycle", "reply_to", "FR72",
#        "INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "CUSTOMER"]
# summary: >
#   S8 implementation — customer_chat_adapter. Defines the interface
#   contract between an external synchronous channel (web chat, email,
#   or future adapter) and a reflect node's inbox. Provides ChatMessage,
#   Session, WebhookEvent, IngressAnnotation dataclasses; TransportAdapter
#   Protocol; send_message (fire-and-forget, INV-1), create_session,
#   get_or_resume_session (stable session_id on reconnect, INV-4),
#   is_session_expired, close_session, make_reply_to_url (FR72).
#   INV-2: sender_class stamped by adapter, not overridable from body.
#   INV-3: demand-wake unconditional on every delivery.
#   INV-5: webhook endpoint owned by chat worker, not node.
#   Also: customer-chat-adapter, S8, send_message, create_session,
#   get_or_resume_session, is_session_expired, close_session,
#   make_reply_to_url, TransportAdapter, ChatMessage, Session,
#   WebhookEvent, IngressAnnotation, demand-wake, reply_to, FR72.
# rationale: >
#   Without this, there is no defined interface between external chat
#   channels and the node inbox. Customer messages cannot be delivered;
#   the trust tier CUSTOMER (FR64, S2b) has no ingress path; session
#   continuity and webhook reply routing have no canonical contract.
# applies: >
#   wiring a web chat or email channel to a reflect node inbox,
#   implementing a chat worker, configuring reply_to routing,
#   reviewing S8 implementation status, designing session lifecycle
# seeded_questions:
#   - "Is S8 customer_chat_adapter implemented?"
#   - "How does send_message work?"
#   - "What is the session lifecycle in S8?"
#   - "How is reply_to URL formed?"
#   - "customer-chat-adapter S8 TransportAdapter Protocol"
#   - "How does demand-wake work in S8?"
#   - "INV-1 fire-and-forget send_message"
#   - "INV-4 session_id stable on reconnect"
# @scry.entry.end

"""
S8 — customer_chat_adapter.

Defines the interface contract between an external synchronous channel
(web chat, email, or any future adapter) and a reflect node's inbox.

Single responsibility: message routing and session lifecycle. This
module does NOT implement cryptographic provenance (S2a) or trust
assignment (S2b) — those operate on received messages after ingress.

Module invariants
-----------------
INV-1 (fire-and-forget absolute):
  send_message() MUST return before any reply arrives. The function
  body writes the message and returns. No await, no blocking call,
  no polling loop is permitted on any code path. Structurally
  enforced: only write-and-return appears in the function body.

INV-2 (sender_class adapter-stamped):
  IngressAnnotation.sender_class is set by the transport adapter at
  ingress. The message body cannot override it. The adapter is the
  sole authority on sender classification. Callers of deliver() MUST
  pass sender_class="customer" for customer-originated messages.

INV-3 (demand-wake unconditional):
  The adapter fires `reflect wake start <track>` on every message
  delivery without first checking runtime state. The concurrent-wake
  guard in the supervisor is the redundancy brake that prevents
  duplicate wakes. Checking before firing would introduce a TOCTOU
  window; fire unconditionally instead.

INV-4 (session_id stable on reconnect):
  get_or_resume_session() MUST return the same session_id when called
  a second time for an active (customer_id, node_id) pair. Minting a
  new session_id on reconnect breaks the reply_to webhook routing.

INV-5 (webhook endpoint owned by chat worker, not node):
  POST /webhook/:session_id is hosted by the chat worker (the
  external synchronous channel). The node POSTs its reply to the
  reply_to URL; the node does NOT host or manage the endpoint. This
  keeps the node's transport surface minimal and stateless.

RTM requirements: FR72 (make_reply_to_url canonical form), INV-1
through INV-5. Global NFR1-7 apply.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Dict, Protocol


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------

@dataclass
class IngressAnnotation:
    """
    Metadata stamped by the transport adapter at ingress.

    sender_class is set exclusively by the adapter (INV-2). The message
    body cannot override this field. Allowed values mirror S2a's
    SENDER_CLASS_* constants: "originator", "track", "customer",
    "unknown".
    """
    sender_class: str  # "originator"|"track"|"customer"|"unknown"


@dataclass
class ChatMessage:
    """A single inbound message from an external synchronous channel."""
    session_id: str    # UUID string
    customer_id: str
    body: str
    transport: str     # "chat" | "email"


@dataclass
class Session:
    """
    Live session tracking a customer ↔ node conversation.

    session_id is stable across reconnects for the same
    (customer_id, node_id) pair (INV-4). Stability is enforced by
    get_or_resume_session().
    """
    session_id: str    # UUID string
    customer_id: str
    node_id: str
    last_active: float  # unix timestamp (time.time())
    state: str          # "active" | "closed"


@dataclass
class WebhookEvent:
    """
    An event POSTed by the node to the chat worker's webhook endpoint.

    The endpoint POST /webhook/:session_id is owned by the chat worker,
    not the node (INV-5). The node sends these events to reply_to.
    """
    type: str          # "progress" | "reply"
    session_id: str
    body: str


# ---------------------------------------------------------------------------
# Transport adapter Protocol
# ---------------------------------------------------------------------------

class TransportAdapter(Protocol):
    """
    Abstract interface for a channel-specific message delivery adapter.

    Each adapter (web-chat, email, future SMS, etc.) implements this
    Protocol independently and is swappable without changing the rest
    of the module.

    Constraints on deliver():
    - MUST be fire-and-forget: return immediately, no blocking or
      polling (INV-1).
    - MUST stamp IngressAnnotation.sender_class = "customer" on msg
      (INV-2). The message body cannot override this stamp.
    - MUST include reply_to (webhook URL) in the inbox frontmatter
      written to the node's inbox directory.
    - MUST fire `reflect wake start <node_id>` unconditionally after
      writing (INV-3). The concurrent-wake guard handles redundancy.
    """

    def deliver(
        self,
        msg: ChatMessage,
        node_id: str,
        sender_class: str,
    ) -> None:
        """Deliver msg to node_id's inbox. Must return immediately."""
        ...


# ---------------------------------------------------------------------------
# Functions
# ---------------------------------------------------------------------------

def send_message(to: str, body: str, reply_to: str = "") -> None:
    """
    Write a message to a node inbox and return immediately (INV-1).

    This function is a fire-and-forget primitive. It:
      1. Formats the inbox message with frontmatter (including reply_to).
      2. Writes the file to the node's inbox directory.
      3. Returns immediately — no polling, no blocking, no awaiting.

    INV-1: this function body ONLY writes and returns. No call that
    could block or poll for a reply is present.

    Args:
        to:       node_id (track name) to route the message to.
        body:     message body text.
        reply_to: webhook URL for reply routing (FR72). Defaults to ""
                  when the caller does not supply one (e.g. for
                  fire-and-forget delivery without a reply channel).
    """
    # Construct inbox frontmatter following the v1 inbox-protocol spec
    # (spec.inbox-protocol~0171a19a). Required: schema_version, id (UUID
    # v4), from, to, at, kind, subject. mint_frontmatter handles all of
    # them; we also pass reply_to via the optional-standard slot.
    from agent.lib import inbox_protocol as ip
    from agent.lib.inbox_write import write_message_file
    at = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime())
    slug_tag = uuid.uuid4().hex[:8]
    # Derive a subject from the body's first non-empty line (truncated).
    subject = ""
    for line in body.splitlines():
        s = line.strip().lstrip("#").strip()
        if s:
            subject = s[:120]
            break
    if not subject:
        subject = "customer message"
    fm = ip.mint_frontmatter(
        from_="customer",
        to=to,
        subject=subject,
        kind="request",
        at=at,
        reply_to=(reply_to or None),
    )
    frontmatter = ip.render_frontmatter(fm) + "\n" + body + "\n"
    # Write to the node's inbox.
    import os
    from pathlib import Path
    inbox_dir = (
        Path(os.environ.get("REFLECT_PROJECT_ROOT", "."))
        / "agent" / "runtime" / "tracks" / to / "inbox"
    )
    inbox_dir.mkdir(parents=True, exist_ok=True)
    inbox_path = inbox_dir / f"{at}-{slug_tag}-customer.md"
    write_message_file(inbox_path, frontmatter, encoding="utf-8")
    # INV-1: function returns here — no polling, no waiting.


def create_session(customer_id: str, node_id: str) -> Session:
    """
    Create a new session for (customer_id, node_id).

    Generates a fresh UUID for session_id. Call get_or_resume_session()
    instead when you want to reuse an existing active session (INV-4).

    Args:
        customer_id: stable identifier for the customer.
        node_id:     the reflect node (track name) this session targets.

    Returns:
        A new Session with state="active" and last_active=now.
    """
    return Session(
        session_id=str(uuid.uuid4()),
        customer_id=customer_id,
        node_id=node_id,
        last_active=time.time(),
        state="active",
    )


def get_or_resume_session(
    customer_id: str,
    node_id: str,
    sessions: Dict[str, Session],
) -> Session:
    """
    Return an existing active session or create a new one (INV-4).

    Searches `sessions` for an active Session matching both customer_id
    and node_id. If found, updates last_active and returns it —
    preserving the original session_id (INV-4). If not found, creates
    a new session, stores it in `sessions`, and returns it.

    INV-4: the same session_id is returned on every call for an active
    (customer_id, node_id) pair. A new session_id is NEVER minted when
    an active session already exists for the pair.

    Args:
        customer_id: stable identifier for the customer.
        node_id:     the reflect node (track name) this session targets.
        sessions:    mutable dict keyed by session_id; mutated in-place.

    Returns:
        The active Session for the (customer_id, node_id) pair.
    """
    for session in sessions.values():
        if (
            session.customer_id == customer_id
            and session.node_id == node_id
            and session.state == "active"
        ):
            # INV-4: reuse existing session_id; only update last_active.
            session.last_active = time.time()
            return session
    # No active session found — mint a new one.
    new_session = create_session(customer_id, node_id)
    sessions[new_session.session_id] = new_session
    return new_session


def is_session_expired(
    session: Session,
    timeout_secs: int = 1800,
) -> bool:
    """
    Return True if the session has been inactive longer than timeout_secs.

    Default timeout is 1800 seconds (30 minutes). A closed session is
    not considered expired by this function — check session.state first
    if that distinction matters.

    Args:
        session:      Session to evaluate.
        timeout_secs: inactivity threshold in seconds (default 1800).

    Returns:
        True if idle longer than timeout_secs, False otherwise.
    """
    return time.time() - session.last_active > timeout_secs


def close_session(session: Session) -> Session:
    """
    Return a copy of session with state="closed".

    Does not mutate the original. Callers should replace the session
    in their sessions dict with the returned value.

    Args:
        session: the Session to close.

    Returns:
        A new Session identical to the input except state="closed".
    """
    from dataclasses import replace
    return replace(session, state="closed")


def make_reply_to_url(chat_worker_domain: str, session_id: str) -> str:
    """
    Return the canonical reply_to URL for a session (FR72).

    The resulting URL is the webhook endpoint where the node POSTs
    reply events (WebhookEvent). The endpoint is hosted by the chat
    worker, not by the node (INV-5).

    Canonical form: https://<chat_worker_domain>/webhook/<session_id>

    Args:
        chat_worker_domain: the chat worker's public domain name.
        session_id:         the session UUID string.

    Returns:
        The fully-qualified HTTPS webhook URL.
    """
    return f"https://{chat_worker_domain}/webhook/{session_id}"
