"""Single Mantle agent-load entrypoint for published custom integrations.

Stage ``v1`` tickets each grew Mantle-vs-CALM branches in ``load_agent``.
This module consolidates that decide-and-load path: one engine-context check,
then stage factories for broker / tracker / lock / timer.

CALM continues to construct through ``rasa.core`` create helpers. Stage-specific
``create_integration_*`` loaders remain the thin adapters that parse
``integrations.yml`` and call ``rasa.api.<stage>._factory``.

Resolving a configured type to a class is a separate concern and lives in
``rasa.api._class_resolution``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import structlog

from rasa.shared.engine_version import ModelPathArg, is_mantle_cli_context

structlogger = structlog.get_logger()


@dataclass(frozen=True)
class MantleRuntimeIntegrations:
    """Runtime integrations loaded from ``integrations.yml`` for a Mantle agent.

    The fields hold published ``rasa.api`` objects, which ``Agent`` annotates
    with the ``rasa.core`` types of the same shape, so they are left untyped:

    * ``event_broker`` — a ``rasa.api.brokers`` ``EventBroker``, or ``None``
      when the file has no ``event_broker:`` section.
    * ``tracker_store`` — a ``rasa.api.tracker`` ``BaseTrackerStore``. Every
      store except an in-memory one is wrapped so a failed call refreshes
      credentials, reconnects the store and retries.
    * ``lock_store`` — a ``rasa.api.locks`` ``BaseLockStore``.
    * ``timer_manager`` — a session timer manager over a ``rasa.api.timers``
      ``SessionTimerStore``.
    """

    event_broker: Any
    tracker_store: Any
    lock_store: Any
    timer_manager: Any


def uses_mantle_integrations(
    project_root: str | Path | None,
    *,
    model_path: ModelPathArg = None,
) -> bool:
    """Return whether agent load should use Mantle integration factories.

    Uses the same CLI engine context as channels, hooks, and configuration,
    not the on-disk layout alone. A Mantle archive served beside
    ``integrations.yml`` with no skills directory is a Mantle context: its
    ``integrations.yml`` is validated against the published contracts, so the
    broker, tracker store, lock store, and timer store must all be built by
    the published factories. The ``rasa.core`` constructors cannot construct a
    published custom class.

    Raises:
        ValidationError: When the directory mixes CALM and Mantle files.
    """
    return is_mantle_cli_context(project_root=project_root, model_path=model_path)


async def load_mantle_runtime_integrations(
    project_root: str | Path,
) -> MantleRuntimeIntegrations:
    """Load Mantle broker, tracker, lock, and timer through one entrypoint.

    Every loader reads ``integrations.yml`` under ``project_root``. The caller
    decides the engine context first, with :func:`uses_mantle_integrations`.
    """
    from rasa.mantle.config.runtime_endpoints import (
        create_integration_event_broker,
        create_integration_lock_store,
        create_integration_timer_manager,
        create_integration_tracker_store,
    )

    structlogger.debug(
        "mantle.integration_factory.load_runtime_integrations",
        project_root=str(project_root),
    )
    event_broker = await create_integration_event_broker(project_root)
    tracker_store = create_integration_tracker_store(
        project_root, event_broker=event_broker
    )
    lock_store = create_integration_lock_store(project_root)
    timer_manager = create_integration_timer_manager(project_root)
    return MantleRuntimeIntegrations(
        event_broker=event_broker,
        tracker_store=tracker_store,
        lock_store=lock_store,
        timer_manager=timer_manager,
    )
