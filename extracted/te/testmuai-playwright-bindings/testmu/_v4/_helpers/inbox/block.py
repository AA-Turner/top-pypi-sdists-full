"""``testmu.email_page``: the block generated code wraps an email read in.

    async with testmu.email_page(page, inbox="signup", rule={...}, wait_seconds=60,
                                 read_id="...", viewport={...}) as email:
        code = await testmu.textual_analyzer(email, ...)

On enter it takes the run's address for ``inbox`` (none yet: it fails), asks the provider which
email (the export provider waits for the newest unclaimed match), and opens the email page. On
exit it closes the page and claims the email only if the body passed. When picking or opening
fails, it yields ``FailedEmailPage``, which raises that failure on first use, inside the read's
step.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import Any

from playwright.async_api import Page

from testmu._v4._vars import _email_inbox

from .provider import DEFAULT_VIEWPORT, get_provider
from .rule import EmailRule
from .session import InboxError


def _end_email_inbox(token: Any) -> None:
    """The block ended: values set from here on are not the email's. A block entered in
    another context (Appium runs enter and exit as separate tasks on its helper loop) set
    nothing in this one, so there is nothing to undo."""
    try:
        _email_inbox.reset(token)
    except ValueError:
        pass


def _viewport(page: Page | None, viewport: dict[str, int] | None) -> dict[str, int]:
    """The recorded viewport; else the test page's; else 1280×800."""
    if viewport:
        return {"width": int(viewport["width"]), "height": int(viewport["height"])}
    size = page.viewport_size if page is not None else None
    if size:
        return {"width": int(size["width"]), "height": int(size["height"])}
    return dict(DEFAULT_VIEWPORT)


class FailedEmailPage:
    """Stands in for the email page when the email could not be picked or opened.

    Every attribute access and call raises the original exception (same type and message, so a
    host that catches ``InboxRuleMiss`` still sees it). The block yields it instead of raising
    on enter, so the failure happens inside the read's own ``testmu.step``: its ``on_failure``
    applies and the failure is reported on that step.
    """

    def __init__(self, error: BaseException):
        object.__setattr__(self, "_error", error)
        object.__setattr__(self, "_touched", False)

    def raise_error(self):
        object.__setattr__(self, "_touched", True)
        raise self._error

    def __getattr__(self, name: str):
        if name.startswith("__"):  # introspection (copy, inspect, pytest) is not a use
            raise AttributeError(name)
        self.raise_error()

    def __setattr__(self, name: str, value: Any):
        self.raise_error()

    def __call__(self, *args: Any, **kwargs: Any):
        self.raise_error()

    def __await__(self):
        self.raise_error()


def _swallowed_failures() -> int:
    from testmu import _step
    return _step.swallowed_failures()


@asynccontextmanager
async def email_page(page: Page | None, *, inbox: str, rule: dict[str, Any] | EmailRule,
                     wait_seconds: Any = None, read_id: str = "",
                     viewport: dict[str, int] | None = None,
                     failure_count: Callable[[], int] | None = None) -> AsyncIterator[Page]:
    """Wait for the email, open it, yield its page; claim it only if the body passed.

    A miss (or any failure to pick or open the email) does not raise here: a ``FailedEmailPage``
    is yielded, which raises that failure on first use, inside the read's step. A body whose
    step swallowed a failure (``on_failure`` continue policies) does not count as passed.
    ``failure_count`` reads the host's swallowed-failure counter (default: this binding's)."""
    count = failure_count or _swallowed_failures
    failure: BaseException | None = None
    email = opened = None
    try:
        provider = get_provider()
        # A fixed inbox is read as it is (another test may have sent its email); a unique
        # inbox has an address only once a step of this run typed it.
        if provider.address_of(inbox) is None and await provider.open_fixed(inbox) is None:
            raise InboxError(409, f"no address for inbox {inbox} in this run: a step that types "
                                  f"{{{{inbox.{inbox}}}}} has to run before this read")
        email_rule = rule if isinstance(rule, EmailRule) else EmailRule.from_dict(rule or {})
        email = await provider.pick(inbox, email_rule, wait_seconds, read_id)
        opened = await provider.open(email, page=page, viewport=_viewport(page, viewport))
    except Exception as exc:  # noqa: BLE001 - re-raised on first use of the stand-in
        failure = exc

    # set_var in the body also stores inbox.<inbox>.<name> (testmu._v4._vars.email_value_name)
    inbox_token = _email_inbox.set(inbox)
    if failure is not None:
        stand_in = FailedEmailPage(failure)
        try:
            yield stand_in  # a body error propagates from here; nothing to close
        finally:
            _end_email_inbox(inbox_token)
        if not object.__getattribute__(stand_in, "_touched"):
            raise failure  # the body never used the page: do not pass silently
        return

    swallowed = count()
    passed = False
    try:
        try:
            yield opened.page
        finally:
            _end_email_inbox(inbox_token)
        passed = count() == swallowed
    finally:
        try:
            await provider.before_close(opened.page, passed)
        finally:
            await opened.close()
            await provider.done(email, read_id, passed)
