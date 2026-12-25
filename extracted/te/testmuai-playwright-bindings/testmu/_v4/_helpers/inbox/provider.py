"""Where the email block and ``var()`` get addresses, emails and pages from.

- **Exported tests:** ``ExportInboxProvider``, made on first use from ``TEST_INBOX_URL``,
  ``LT_USERNAME`` and ``LT_ACCESS_KEY``. Its owner is ``session:export-<12 hex>/``, one per
  test process, ended when the test ends (``testmu.run``'s teardown), at process exit and on
  SIGTERM. A SIGKILL leaves it behind: the service has no expiry, and that is accepted.
- **Auteur:** sets its own provider per operation with ``set_provider`` and calls
  ``disable_export_provider``, so a missing auteur provider fails instead of quietly making an
  export address.
"""

from __future__ import annotations

import atexit
import logging
import os
import signal
import threading
import uuid
from typing import Any, Protocol

from playwright.async_api import Page

from .client import ServiceInboxClient, SyncServiceInboxClient, inbox_url_from_env
from .email_step import read_email_step
from .opener import OpenedEmail, open_email
from .rule import EmailRule
from .session import Email, InboxError, InboxSession, candidate_dict
from .wait import replay_wait, wait_for_rule

logger = logging.getLogger("testmu")

DEFAULT_VIEWPORT = {"width": 1280, "height": 800}


class InboxProvider(Protocol):
    """What ``email_page`` and ``var()`` need from a host."""

    def address_of(self, inbox: str) -> str | None:
        """The run's address in ``inbox`` if one was made, without a service call."""
        ...

    def address_sync(self, inbox: str) -> str:
        """The run's address in ``inbox``, made on first use (``var()``)."""
        ...

    async def open_fixed(self, inbox: str) -> str | None:
        """The address of a fixed inbox no step typed yet (``InboxSession.open_fixed``), or None."""
        ...

    async def pick(self, inbox: str, rule: EmailRule, wait_seconds: Any, read_id: str) -> Email:
        """The email a recorded read uses. Raises ``InboxRuleMiss`` on a miss."""
        ...

    async def open(self, email: Email, *, page: Page | None,
                   viewport: dict[str, int]) -> OpenedEmail:
        """Open the email page."""
        ...

    async def before_close(self, email_page: Page, passed: bool) -> None:
        """Called inside the block, before the page closes (auteur takes the step's
        screenshot here)."""
        ...

    async def done(self, email: Email, read_id: str, passed: bool) -> None:
        """The read finished. Claims the email when ``passed``."""
        ...

    async def read_email(self, inbox: str, step: str, wait_seconds: Any) -> dict[str, Any]:
        """Classic Kane's email step (``email_step.read_email_step``) in this run."""
        ...


class ExportInboxProvider:
    """The binding's own provider: the newest unclaimed match, no memory across blocks.

    Several values read from one email are in one block (codegen groups them), so a later
    block always waits for a new email.

    The email opens in a local headless Chromium, not in the test's browser: an exported test
    drives a cloud browser whose windows end up in the session video.
    """

    def __init__(self, session: InboxSession, *, use_test_browser: bool = False,
                 executable: str | None = None):
        self.session = session
        self._use_test_browser = use_test_browser
        self._executable = executable

    def address_of(self, inbox: str) -> str | None:
        return self.session.address_of(inbox)

    def address_sync(self, inbox: str) -> str:
        return self.session.address_sync(inbox)

    async def open_fixed(self, inbox: str) -> str | None:
        return await self.session.open_fixed(inbox)

    async def pick(self, inbox: str, rule: EmailRule, wait_seconds: Any, read_id: str) -> Email:
        async def list_fn(name: str):
            emails, full = await self.session.unclaimed(name)
            return [candidate_dict(e) for e in emails], full

        async def never_cancelled() -> bool:
            return False

        email_id = await wait_for_rule(list_fn, inbox, rule, replay_wait(wait_seconds),
                                       never_cancelled, read_id=read_id)
        email = self.session.email(email_id)
        if email is None:  # listed a moment ago, so this cannot happen
            raise InboxError(500, f"email {email_id} was selected but not kept")
        return email

    async def open(self, email: Email, *, page: Page | None,
                   viewport: dict[str, int]) -> OpenedEmail:
        return await open_email(email, viewport=viewport,
                                page=page if self._use_test_browser else None,
                                executable=self._executable)

    async def before_close(self, email_page: Page, passed: bool) -> None:
        return None

    async def done(self, email: Email, read_id: str, passed: bool) -> None:
        if passed:
            self.session.claim(email.id)

    async def read_email(self, inbox: str, step: str, wait_seconds: Any) -> dict[str, Any]:
        return await read_email_step(self.session, inbox, step, wait_seconds)


# Re-entrant: the SIGTERM handler runs on the main thread, possibly while get_provider() holds
# the lock, and ends the owner through end_export_owner(), which takes it too.
_lock = threading.RLock()
_provider: Any = None
_export_provider: ExportInboxProvider | None = None
_export_disabled = False


def set_provider(provider: Any) -> None:
    """Use ``provider`` for every email block and ``inbox.`` variable (auteur, per operation)."""
    global _provider
    _provider = provider


def disable_export_provider() -> None:
    """Never make the export provider in this process (auteur): fail closed instead."""
    global _export_disabled
    _export_disabled = True


# The Chrome or Chromium the email page opens in, for a host where Playwright's own build is not
# installed and the browser is not in Playwright's folder (HyperExecute keeps Chrome in its own
# store). Unset or empty: Playwright's Chromium, else the newest one in Playwright's folder.
EMAIL_BROWSER_ENV = "TESTMU_EMAIL_BROWSER"


def _make_export_provider() -> ExportInboxProvider:
    username = os.getenv("LT_USERNAME", "")
    access_key = os.getenv("LT_ACCESS_KEY", "")
    if not (username and access_key):
        raise InboxError(401, "Test Inbox needs LT_USERNAME and LT_ACCESS_KEY to make an "
                              "address")
    base_url = inbox_url_from_env()
    session = InboxSession(ServiceInboxClient(base_url, username, access_key),
                           f"session:export-{uuid.uuid4().hex[:12]}/",
                           sync_client=SyncServiceInboxClient(base_url, username, access_key),
                           allow_fixed=True)
    _install_teardown()
    return ExportInboxProvider(session, executable=os.getenv(EMAIL_BROWSER_ENV) or None)


def get_provider() -> Any:
    """The provider set by the host, else the export provider (made on first use)."""
    global _export_provider
    if _provider is not None:
        return _provider
    if _export_disabled:
        raise InboxError(500, "Test Inbox is not available here: no inbox provider is set")
    with _lock:
        if _export_provider is None:
            _export_provider = _make_export_provider()
        return _export_provider


def end_export_owner() -> None:
    """End the export owner at the service and drop it, so the next test in this process gets
    its own owner. A no-op when no export provider was made. A failure is logged, not raised:
    teardown must not fail a test that passed."""
    global _export_provider
    with _lock:
        provider, _export_provider = _export_provider, None
    if provider is None:
        return
    try:
        provider.session.end_sync()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Test Inbox: ending %s failed: %s", provider.session.owner_id, exc)


_teardown_installed = False


def _install_teardown() -> None:
    """End the owner at process exit and on SIGTERM (main thread only; keeps any handler)."""
    global _teardown_installed
    if _teardown_installed:
        return
    _teardown_installed = True
    atexit.register(end_export_owner)
    if threading.current_thread() is not threading.main_thread():
        return
    previous = signal.getsignal(signal.SIGTERM)

    def on_term(signum, frame):
        end_export_owner()
        if callable(previous):
            previous(signum, frame)
        else:
            signal.signal(signal.SIGTERM, signal.SIG_DFL)
            os.kill(os.getpid(), signal.SIGTERM)

    try:
        signal.signal(signal.SIGTERM, on_term)
    except ValueError:  # not the main interpreter thread
        pass


def _reset_for_tests() -> None:
    global _provider, _export_provider, _export_disabled
    _provider = None
    _export_provider = None
    _export_disabled = False
