"""Apply agent.yml ``hooks`` switches to a loaded hook registry."""

from __future__ import annotations

import structlog

from rasa.mantle.config.hooks import HooksConfig
from rasa.mantle.hooks.points import DECORATOR_TO_POINT
from rasa.mantle.hooks.registry import HookRegistry

structlogger = structlog.get_logger()


def apply_hook_settings(registry: HookRegistry, settings: HooksConfig) -> None:
    """Disable each shipped hook whose ``enabled`` switch is false.

    Runs once at agent load, after ``load_hooks``. Project hooks at the same
    point are not affected, so a project function still replaces a disabled
    shipped modifier. Each disabled shipped hook is logged at INFO.

    Args:
        registry: Registry returned by ``load_hooks`` for the same snapshot.
        settings: Parsed ``hooks`` block from ``agent.yml``.
    """
    for decorator_name, setting in settings:
        if setting.enabled:
            continue
        point_name, lane = DECORATOR_TO_POINT[decorator_name]
        registry.disable_builtin(point_name, lane)
        structlogger.info(
            "mantle.hooks.shipped_default_disabled",
            hook_point=point_name,
            hook_lane=lane,
        )
