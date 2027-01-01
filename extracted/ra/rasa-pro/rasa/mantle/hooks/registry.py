"""In-memory registry of loaded hook callables."""

from __future__ import annotations

from typing import Callable, NamedTuple

from rasa.mantle.hooks.constants import (
    HOOK_LANE_ATTR,
    HOOK_POINT_ATTR,
    HOOK_STREAM_BY_SENTENCE_ATTR,
    HOOK_TIMEOUT_MS_ATTR,
)
from rasa.mantle.hooks.decorators import _is_hook_function
from rasa.mantle.hooks.exceptions import DuplicateModifierError
from rasa.mantle.hooks.types import MODIFY_LANE, OBSERVE_LANE, HookLane


class RegisteredHook(NamedTuple):
    """One loaded hook callable and its metadata."""

    func: Callable[..., object]
    point: str
    lane: HookLane
    timeout_ms: int
    module_path: str | None = None
    is_default: bool = False
    stream_by_sentence: bool = False


class HookRegistry:
    """Ordered observer lists plus at most one modifier per point.

    Shipped defaults live in a separate layer. ``observers()`` and
    ``modifier()`` return builder hooks only, so gates that skip work when no
    hook is registered behave the same whether or not defaults are loaded.
    ``disable_builtin`` hides one shipped lane from shipped lookups. Builder
    hooks at that point are unchanged.
    """

    def __init__(self) -> None:
        self._observers: dict[str, list[RegisteredHook]] = {}
        self._modifiers: dict[str, RegisteredHook] = {}
        self._builtin_observers: dict[str, list[RegisteredHook]] = {}
        self._builtin_modifiers: dict[str, RegisteredHook] = {}
        self._disabled_builtins: set[tuple[str, HookLane]] = set()

    @classmethod
    def empty(cls) -> "HookRegistry":
        return cls()

    def register(self, hook: RegisteredHook) -> None:
        if hook.lane == OBSERVE_LANE:
            self._observers.setdefault(hook.point, []).append(hook)
            return

        if hook.point in self._modifiers:
            existing = self._modifiers[hook.point]
            raise DuplicateModifierError(
                f"Duplicate modify hook for point {hook.point!r}: "
                f"{existing.func.__name__!r} and {hook.func.__name__!r}."
            )
        self._modifiers[hook.point] = hook

    def register_function(
        self,
        func: Callable[..., object],
        *,
        module_path: str | None = None,
    ) -> None:
        if not _is_hook_function(func):
            return

        self.register(
            RegisteredHook(
                func=func,
                point=getattr(func, HOOK_POINT_ATTR),
                lane=getattr(func, HOOK_LANE_ATTR),
                timeout_ms=getattr(func, HOOK_TIMEOUT_MS_ATTR),
                module_path=module_path,
                is_default=False,
                stream_by_sentence=getattr(func, HOOK_STREAM_BY_SENTENCE_ATTR, False),
            )
        )

    def register_default(
        self,
        func: Callable[..., object],
        *,
        module_path: str | None = None,
    ) -> None:
        if not _is_hook_function(func):
            return

        hook = RegisteredHook(
            func=func,
            point=getattr(func, HOOK_POINT_ATTR),
            lane=getattr(func, HOOK_LANE_ATTR),
            timeout_ms=getattr(func, HOOK_TIMEOUT_MS_ATTR),
            module_path=module_path,
            is_default=True,
            stream_by_sentence=getattr(func, HOOK_STREAM_BY_SENTENCE_ATTR, False),
        )
        if hook.lane == OBSERVE_LANE:
            self._builtin_observers.setdefault(hook.point, []).append(hook)
            return
        self._builtin_modifiers[hook.point] = hook

    def observers(self, point: str) -> list[RegisteredHook]:
        return list(self._observers.get(point, ()))

    def modifier(self, point: str) -> RegisteredHook | None:
        return self._modifiers.get(point)

    def disable_builtin(self, point: str, lane: HookLane) -> None:
        """Hide the shipped hook for *point* and *lane* from shipped lookups.

        ``builtin_modifier``, ``builtin_observers``, and ``effective_modifier``
        honor the flag. ``modifier`` and ``observers`` stay project-only, so a
        builder hook at the same point is unaffected.
        """
        self._disabled_builtins.add((point, lane))

    def builtin_observers(self, point: str) -> list[RegisteredHook]:
        """Return the shipped observers for *point*, or none when disabled."""
        if (point, OBSERVE_LANE) in self._disabled_builtins:
            return []
        return list(self._builtin_observers.get(point, ()))

    def builtin_modifier(self, point: str) -> RegisteredHook | None:
        """Return the shipped modifier for *point*, or ``None`` when disabled."""
        if (point, MODIFY_LANE) in self._disabled_builtins:
            return None
        return self._builtin_modifiers.get(point)

    def effective_modifier(self, point: str) -> RegisteredHook | None:
        """Return the builder modifier for *point*, else the shipped default.

        A shipped default hidden by ``disable_builtin`` is skipped.
        """
        builder = self._modifiers.get(point)
        if builder is not None:
            return builder
        return self.builtin_modifier(point)

    @property
    def observer_count(self) -> int:
        return sum(len(items) for items in self._observers.values())

    @property
    def modifier_count(self) -> int:
        return len(self._modifiers)

    def all_hooks(self) -> list[RegisteredHook]:
        hooks = [hook for hooks in self._observers.values() for hook in hooks]
        hooks.extend(self._modifiers.values())
        return hooks
