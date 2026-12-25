"""Test Inbox for the Appium binding: ``testmu_appium.email_page`` and ``{{inbox.<name>}}``.

The inbox code is the Playwright Python binding's, shared through the ``inbox`` extra
(``pip install "testmuai-appium-bindings[inbox]"``). This binding is sync and Playwright is
async, so the block is sync on the outside and async inside:

    with testmu_appium.email_page(inbox="signup", rule={...}, wait_seconds=60,
                                  read_id="...", viewport={...}) as email:
        email.page            # the async Playwright page showing the email
        email.run(coro)       # run a coroutine on the page's loop and wait for it
        email.evaluate(js)    # page.evaluate on that loop

Every Playwright object lives on one event loop and is used only on that loop's thread. The
loop comes from a provider: by default a helper thread with its own loop, started on first use
and stopped when the test ends (or at process exit). A host that already runs a loop (auteur
on phones) installs its own with ``set_loop_provider``. Each call is handed over with
``asyncio.run_coroutine_threadsafe``, which copies the caller's ContextVars (step, billing)
into the loop.

The email always opens in a local headless Chromium: an Appium test has no browser to reuse.
"""
from __future__ import annotations

import asyncio
import atexit
import functools
import logging
import sys
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any

from testmu_appium._errors import TestmuConfigError

_log = logging.getLogger("testmu_appium")

_MISSING_EXTRA = (
    "Test Inbox needs the 'inbox' extra: pip install \"testmuai-appium-bindings[inbox]\" "
    "(it installs the Playwright Python binding), then run `playwright install chromium`"
)
_INBOX_PACKAGE = "testmu._v4._helpers.inbox"


def _inbox_modules():
    """The shared inbox ``block`` and ``provider`` modules, or a clear error naming the extra."""
    try:
        from testmu._v4._helpers.inbox import block, provider
    except ImportError as exc:
        raise TestmuConfigError(_MISSING_EXTRA) from exc
    return block, provider


class _HelperLoop:
    """An event loop on a daemon thread of its own."""

    def __init__(self) -> None:
        self.loop = asyncio.new_event_loop()
        ready = threading.Event()

        def serve() -> None:
            asyncio.set_event_loop(self.loop)
            self.loop.call_soon(ready.set)
            self.loop.run_forever()

        self.thread = threading.Thread(target=serve, name="testmu-inbox-loop", daemon=True)
        self.thread.start()
        ready.wait()

    def close(self) -> None:
        if self.loop.is_closed():
            return
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.thread.join(timeout=5)
        if not self.thread.is_alive():
            self.loop.close()


_lock = threading.Lock()
_helper: _HelperLoop | None = None
_atexit_registered = False
_loop_provider: Callable[[], asyncio.AbstractEventLoop] | None = None
_email_textual_analyzer: Callable[..., Any] | None = None


def set_loop_provider(provider: Callable[[], asyncio.AbstractEventLoop] | None) -> None:
    """Run the email block on the loop ``provider()`` returns (a host with its own loop).
    ``None`` goes back to the helper thread."""
    global _loop_provider
    _loop_provider = provider


def set_email_textual_analyzer(fn: Callable[..., Any] | None) -> None:
    """Run ``await fn(page, **kwargs)`` for ``textual_analyzer`` on an email page instead of the
    Playwright binding's own (a host with its own read heal: auteur on phones). ``None`` goes
    back to the binding's."""
    global _email_textual_analyzer
    _email_textual_analyzer = fn


def _loop() -> asyncio.AbstractEventLoop:
    global _helper, _atexit_registered
    if _loop_provider is not None:
        return _loop_provider()
    with _lock:
        if _helper is None:
            _helper = _HelperLoop()
            if not _atexit_registered:
                _atexit_registered = True
                atexit.register(close_helper_loop)
        return _helper.loop


def close_helper_loop() -> None:
    """Stop the helper thread's loop if one was started."""
    global _helper
    with _lock:
        helper, _helper = _helper, None
    if helper is not None:
        helper.close()


def _call(loop: asyncio.AbstractEventLoop, coro) -> Any:
    """Run ``coro`` on ``loop`` and wait. The caller's ContextVars are copied into it."""
    return asyncio.run_coroutine_threadsafe(coro, loop).result()


class EmailHandle:
    """What ``email_page`` yields: the email's Playwright page and a way to use it from sync code."""

    def __init__(self, page: Any, loop: asyncio.AbstractEventLoop) -> None:
        self.page = page
        self._loop = loop

    def run(self, coro) -> Any:
        """Run a coroutine (built from ``self.page``) on the page's loop and return its result."""
        return _call(self._loop, coro)

    def evaluate(self, expression: str, arg: Any = None) -> Any:
        """``page.evaluate`` on the page's loop."""
        return self.run(self.page.evaluate(expression, arg))

    def read(self, verb: str, **kwargs: Any) -> Any:
        """Run the Playwright Python binding's own ``verb`` on this email page.

        ``verb`` is ``textual_analyzer``, ``vision_query`` or ``textual_query``; the keyword
        arguments are the ones the Appium call takes. The two bindings keep separate variable
        state, so for the call the Playwright binding holds copies of the Appium one: the
        variable store, the test parameters (``${param}``) and the globals, and its ``smart``
        flag follows the Appium one. Variables the read wrote (and globals it cached) are copied
        back, and the Playwright state and flag are put back as found. ``output_variable`` of a
        ``vision_query`` / ``textual_query`` is stored as the device read stores it.
        """
        from testmu_appium import _config
        from testmu_appium._v4 import _vars

        block, _ = _inbox_modules()
        if isinstance(self.page, block.FailedEmailPage):  # the email never opened
            self.page.raise_error()
        state = {
            "_variable_store": dict(_vars._variable_store),
            "_test_params": dict(_vars._test_params),
            "_global_variables": list(_vars._global_variables),
            "_global_cache": dict(_vars._global_cache),
        }
        smart = _config.smart_enabled()
        value, written = self.run(_read_on_loop(self.page, verb, kwargs, state, smart))
        for name, item in written["_variable_store"].items():
            _vars.set_var(name, item)
        _vars._global_cache.update(written["_global_cache"])
        output_variable = kwargs.get("output_variable")
        if output_variable and verb in ("vision_query", "textual_query") and value is not None:
            _vars.set_var(output_variable, value)
        return value


# The Playwright binding's variable state a read resolves ``{{x}}``, ``${param}`` and
# ``{{global.x}}`` from.
_VAR_STATE = ("_variable_store", "_test_params", "_global_variables", "_global_cache")


async def _read_on_loop(page: Any, verb: str, kwargs: dict, state: dict, smart: bool):
    """Runs on the block's loop: the Playwright binding's ``verb`` over ``page``."""
    from testmu import _config as pw_config
    from testmu._v4 import _vars as pw_vars
    from testmu._v4._helpers import vision
    from testmu._v4._helpers.textual_analyzer import helper

    if verb == "textual_analyzer":
        read = _email_textual_analyzer or helper.textual_analyzer
        call = lambda: read(page, **kwargs)  # noqa: E731
    elif verb == "vision_query":
        call = lambda: vision.vision_query(  # noqa: E731
            page, kwargs["query"], kwargs.get("return_type") or "string",
            expected_value=kwargs.get("expected_value"), code_js=kwargs.get("code_js"))
    elif verb == "textual_query":
        call = lambda: vision.textual_query(  # noqa: E731
            page, kwargs["query"], kwargs.get("return_type") or "string",
            selected_attribute_name=kwargs.get("selected_attribute_name", ""),
            expected_value=kwargs.get("expected_value"))
    else:
        raise ValueError(f"no read named {verb} on an email page")

    found = {name: getattr(pw_vars, name).copy() for name in _VAR_STATE}
    found_smart = pw_config.smart
    for name in _VAR_STATE:
        held = getattr(pw_vars, name)
        held.clear()
        held.update(state[name]) if isinstance(held, dict) else held.extend(state[name])
    pw_config.smart = smart
    try:
        value = await call()
        store, cache = pw_vars._variable_store, pw_vars._global_cache
        written = {
            "_variable_store": {n: item for n, item in store.items()
                                if n not in state["_variable_store"]
                                or state["_variable_store"][n] is not item},
            "_global_cache": {n: item for n, item in cache.items()
                              if n not in state["_global_cache"]
                              or state["_global_cache"][n] is not item},
        }
        return value, written
    finally:
        for name in _VAR_STATE:
            held = getattr(pw_vars, name)
            held.clear()
            held.update(found[name]) if isinstance(held, dict) else held.extend(found[name])
        pw_config.smart = found_smart


def on_email_page(verb: str):
    """Decorator for the reads generated code may call as ``verb(email, ...)`` inside an
    email block. With an ``EmailHandle`` first it runs the Playwright binding's read on the
    email page; with anything else the decorated function runs unchanged."""
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(driver, *args, **kwargs):
            if isinstance(driver, EmailHandle):
                if args:
                    raise TypeError(f"{verb} on an email page takes keyword arguments only")
                return driver.read(verb, **kwargs)
            return fn(driver, *args, **kwargs)
        return wrapper
    return decorate


@contextmanager
def email_page(*, inbox: str, rule: Any, wait_seconds: Any = None, read_id: str = "",
               viewport: dict[str, int] | None = None) -> Iterator[EmailHandle]:
    """Wait for the email ``rule`` selects, open it, and claim it if the body passes.

    A miss does not raise here: the handle's page is a stand-in that raises the miss when a read
    uses it, inside that read's step. A body whose step swallowed a failure does not claim."""
    from testmu_appium._step import swallowed_failures

    block, _ = _inbox_modules()
    loop = _loop()
    manager = block.email_page(None, inbox=inbox, rule=rule, wait_seconds=wait_seconds,
                               read_id=read_id, viewport=viewport,
                               failure_count=swallowed_failures)
    page = _call(loop, manager.__aenter__())
    from testmu_appium._v4._vars import _email_inbox

    # set_var in the body also stores inbox.<inbox>.<name> (_vars.email_value_name)
    inbox_token = _email_inbox.set(inbox)
    try:
        yield EmailHandle(page, loop)
    except BaseException:
        _email_inbox.reset(inbox_token)
        info = sys.exc_info()
        _call(loop, manager.__aexit__(*info))
        raise
    else:
        _email_inbox.reset(inbox_token)
        _call(loop, manager.__aexit__(None, None, None))


def address(name: str) -> str:
    """The run's address in inbox ``name`` (made on first use), for ``{{inbox.<name>}}``."""
    _, provider = _inbox_modules()
    return provider.get_provider().address_sync(name)


def end_test() -> None:
    """Test end: end the export owner and stop the helper loop. Never raises: a teardown
    failure must not replace the test's verdict. Does nothing unless the inbox was used."""
    try:
        provider = sys.modules.get(f"{_INBOX_PACKAGE}.provider")
        if provider is not None:
            provider.end_export_owner()
    except Exception as exc:  # noqa: BLE001
        _log.warning("Test Inbox: ending the owner failed: %s", exc)
    try:
        close_helper_loop()
    except Exception as exc:  # noqa: BLE001
        _log.warning("Test Inbox: stopping the loop failed: %s", exc)
