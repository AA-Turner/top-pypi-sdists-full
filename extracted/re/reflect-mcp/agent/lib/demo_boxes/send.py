"""Email each present attendee a sign-in to their own box."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from agent.lib import demo_link

from . import config
from .email_html import sign_in_email_html
from .store import Store

SUBJECT = "Your Reflect box is ready"


def sign_in_email(row: "dict[str, Any]", *, method: str = "") -> "tuple[str, str, str]":
    """``(subject, text, html)`` for one attendee. The HTML is the
    reflecttech.ai sign-up email design (``email_html``)."""
    method = method or config.SIGN_IN_METHOD
    if method != "link":
        raise NotImplementedError(
            "sign-in method 'code' is not built; set demo_boxes.config.SIGN_IN_METHOD = 'link'")
    token = demo_link.mint(row["link_key"], row["email"],
                           ttl_s=config.LINK_WINDOW_HOURS * 3600)
    url = demo_link.link_url(row["host"], token)
    name = (row.get("name") or "").strip() or "there"
    hours = config.LINK_WINDOW_HOURS
    lead = "The Reflect demo is starting. Your own Reflect box is ready."
    once = f"The link signs you in once and works for about {hours} hours."
    keep = "It is only for you: please do not forward it."
    text = (f"Hi {name},\n\n{lead}\n\nOpen it here:\n{url}\n\n{once} {keep}\n")
    page = sign_in_email_html(title=SUBJECT, name=name, url=url, lead=lead,
                              button="Open my Reflect box", note=f"{once} {keep}")
    return SUBJECT, text, page


def _mail(to: str, subject: str, text: str, page: str) -> None:
    from agent.lib.mailer import MailerClient
    MailerClient.for_brand(config.MAIL_BRAND).send(
        to=to, subject=subject, text=text, html=page,
        from_name=config.MAIL_FROM_NAME, tags=["reflect-demo-box"])


def send_all(store: Store, session: str = config.SESSION_SLUG, *, only: "set[str] | None" = None,
             resend: bool = False, workers: int = 5,
             mail_fn: "Callable[[str, str, str, str], None] | None" = None) -> "list[dict[str, Any]]":
    """Send to every ready, ticked, not-yet-sent attendee (all ticked with
    ``resend``). One failure does not stop the others; it is recorded on its row."""
    mail = mail_fn or _mail
    want = {e.lower() for e in only} if only else None
    rows = [r for r in store.rows(session, live_only=True)
            if r["status"] == "ready" and r["present"] and (resend or not r["sent_at"])
            and (want is None or r["email"] in want)]

    def one(r: "dict[str, Any]") -> "dict[str, Any]":
        try:
            subject, text, page = sign_in_email(r)
            mail(r["email"], subject, text, page)
            store.update(session, r["email"], sent_at=time.time(), send_error="")
            return {"email": r["email"], "ok": True, "detail": "sent"}
        except Exception as exc:  # noqa: BLE001
            detail = f"{type(exc).__name__}: {exc}"[:300]
            store.update(session, r["email"], send_error=detail)
            return {"email": r["email"], "ok": False, "detail": detail}

    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        return list(ex.map(one, rows))
