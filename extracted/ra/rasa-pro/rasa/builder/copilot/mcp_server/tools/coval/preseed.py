"""Pre-seed Rasa trackers before a Coval voice simulation connects."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from rasa.builder.copilot.mcp_server.tools.coval.manifest import VoiceRunManifestEntry
from rasa.builder.copilot.mcp_server.tools.eval_errors import EvalScenarioError
from rasa.builder.copilot.mcp_server.tools.evaluate_agent import (
    _fetch_engine_version,
    _set_initial_slots,
    _trigger_session_start,
)
from rasa.builder.copilot.mcp_server.tools.scenario_initial_setup import (
    check_initial_memory_errors,
    load_project_memory_schema,
    partition_initial_memory,
    partition_initial_slots,
)
from rasa.builder.runtime.client import DeploymentClient, RuntimeClient
from rasa.shared.engine_version import MANTLE_ENGINE_VERSION


async def preseed_voice_run_entry(
    agent: DeploymentClient,
    entry: VoiceRunManifestEntry,
    *,
    engine_version: str,
    project_path: Optional[Path] = None,
) -> None:
    """Write one manifest entry's starting values before Coval dials in.

    Project fields marked ``seed: true`` in ``memory.yml`` are sent on
    ``/session_start`` metadata when ``project_path`` is provided. On a Mantle
    agent, other project fields are written as memory events; on CALM, the
    remaining values are written as slot events. The voice channel may still
    run its own session start on connect; text-style pre-seeding mirrors the
    eval runner ordering when seed metadata is present.

    Raises:
        EvalScenarioError: The agent is Mantle and no ``project_path`` was given,
            so its ``memory.yml`` cannot be read.
        EvalScenarioError: A Mantle starting value is not a project memory field
            or has the wrong type for its declared field.
    """
    starting_values = dict(entry.initial_slots)
    is_mantle = engine_version == MANTLE_ENGINE_VERSION
    session_start_metadata: dict = {}
    post_session_start_values = starting_values
    if is_mantle and project_path is None:
        raise EvalScenarioError(
            "Pre-seeding a Mantle agent needs the project path to read memory.yml."
        )
    if project_path is not None:
        project_memory = load_project_memory_schema(project_path)
        if is_mantle:
            memory_errors = check_initial_memory_errors(starting_values, project_memory)
            if memory_errors:
                raise EvalScenarioError(
                    f"Voice run for scenario '{entry.scenario_slug}' has invalid "
                    "starting memory: " + " ".join(memory_errors)
                )
        partition = partition_initial_memory if is_mantle else partition_initial_slots
        session_start_metadata, post_session_start_values = partition(
            starting_values, project_memory
        )
    if session_start_metadata:
        await _trigger_session_start(
            agent,
            entry.rasa_sender_id,
            session_start_metadata=session_start_metadata,
        )
    if is_mantle:
        await agent.append_memory_events(
            entry.rasa_sender_id, post_session_start_values
        )
    else:
        await _set_initial_slots(agent, entry.rasa_sender_id, post_session_start_values)


async def preseed_voice_run_manifest(
    entries: list[VoiceRunManifestEntry],
    rasa_url: str,
    *,
    project_path: Optional[Path] = None,
) -> None:
    """Pre-seed every manifest entry on the Rasa server at ``rasa_url``."""
    async with RuntimeClient(None, None) as client:
        agent = client.local_server(rasa_url)
        engine_version = await _fetch_engine_version(agent)
        for entry in entries:
            await preseed_voice_run_entry(
                agent,
                entry,
                engine_version=engine_version,
                project_path=project_path,
            )
