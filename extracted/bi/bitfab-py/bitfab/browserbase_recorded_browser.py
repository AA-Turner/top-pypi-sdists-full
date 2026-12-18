from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from bitfab.warn_once import warn_once

_SETTINGS = frozenset(
    {
        "on",
        "once",
        "remove_listener",
        "set_default_timeout",
        "set_default_navigation_timeout",
    }
)
_NOTHING_TO_DO = frozenset(
    {
        "add_init_script",
        "add_locator_handler",
        "add_script_tag",
        "add_style_tag",
        "blur",
        "bring_to_front",
        "cleanup",
        "close",
        "dispatch_event",
        "down",
        "emulate_media",
        "end",
        "expose_binding",
        "expose_function",
        "focus",
        "highlight",
        "move",
        "route",
        "scroll_into_view_if_needed",
        "select_text",
        "set_extra_http_headers",
        "set_viewport_size",
        "unroute",
        "unroute_all",
        "up",
        "wait_for_timeout",
    }
)


@dataclass(frozen=True)
class Answers:
    is_async: bool
    steps: frozenset[str]
    locator_methods: frozenset[str]
    locator_properties: frozenset[str]
    step: Callable[[Any, str, tuple[Any, ...], dict[str, Any]], Any]
    all: Callable[[Any], Any]
    located: Callable[[Any, dict[str, Any] | None, str], Any]
    ask_browser: Callable[[Any, str, tuple[Any, ...], dict[str, Any]], Any]
    read_browser: Callable[[Any, str], Any]


def _nothing(*args: Any, **kwargs: Any) -> None:
    return None


async def _nothing_async(*args: Any, **kwargs: Any) -> None:
    return None


def _playwright_member(name: str, is_async: bool) -> Any:
    try:
        if is_async:
            from playwright import async_api as playwright
        else:
            from playwright import sync_api as playwright
    except ImportError:
        return None
    return getattr(playwright.Page, name, None) or getattr(
        playwright.Locator, name, None
    )


def _warn_opening(name: str) -> None:
    warn_once(
        f"browserbase-replay-opened:{name}",
        f"{name} is not recorded, so replaying your agent opened a Browserbase "
        "session to answer it, on an empty page. An agent that decides "
        "something from it can take a different path than it did.",
    )


class RecordedBrowser:
    def __init__(self, handle: Any, handle_name: str, answers: Answers) -> None:
        self.__dict__[handle_name] = handle
        self.__dict__["_handle"] = handle
        self.__dict__["_handle_name"] = handle_name
        self.__dict__["_answers"] = answers

    url = "about:blank"

    def is_closed(self) -> bool:
        return False

    def all(self) -> Any:
        return self._answers.all(self)

    def _at(self, handle: Any) -> RecordedBrowser:
        return RecordedBrowser(handle, self._handle_name, self._answers)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        answers = self._answers
        if name in answers.steps:
            return lambda *args, **kwargs: answers.step(self, name, args, kwargs)
        if name in answers.locator_properties:
            return answers.located(self, None, name)
        if name in answers.locator_methods:
            return lambda *args, **kwargs: answers.located(
                self, {"args": args, "kwargs": kwargs}, name
            )
        if name in _SETTINGS:
            return _nothing
        if name in _NOTHING_TO_DO:
            return _nothing_async if answers.is_async else _nothing
        member = _playwright_member(name, answers.is_async)
        if member is None:
            raise AttributeError(
                f"{name} is not something a recorded browser step can answer "
                "while your agent is replayed."
            )
        reads = isinstance(member, property)
        if name.startswith("expect_") or (reads and answers.is_async):
            raise RuntimeError(
                f"{name} needs a browser, and replaying your agent does not open "
                "one. Pass mock_steps_on_replay=False to run the browser steps "
                "live instead."
            )
        if reads:
            _warn_opening(name)
            return answers.read_browser(self, name)
        return functools.partial(self._ask, name)

    def _ask(self, name: str, *args: Any, **kwargs: Any) -> Any:
        _warn_opening(name)
        return self._answers.ask_browser(self, name, args, kwargs)
