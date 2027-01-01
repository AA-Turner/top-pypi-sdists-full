"""Fence sequential Harbor Docker environments before using peak reservations."""

import asyncio
import subprocess
from dataclasses import dataclass

from harbor.environments.docker.docker import _sanitize_docker_compose_project_name


@dataclass
class Phase:
    project: str
    stopped: bool = False


# Harbor retains the same trial directory across agent/verifier environments.
# Entries contain no credentials and live only for the Harbor job process.
_phases = {}


def _empty(environment, project):
    command = environment._engine_cmd('ps', '--all', '--quiet', '--filter',
                                     f'label=com.docker.compose.project={project}')
    try:
        result = subprocess.run(command, capture_output=True, timeout=20, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError('Cannot confirm previous Docker phase cleanup; next phase blocked') from exc
    if result.stdout.strip():
        raise RuntimeError('Previous Docker phase still has containers; next phase blocked')


async def enter(environment):
    key = str(environment.trial_paths.trial_dir.resolve())
    previous = _phases.get(key)
    if previous is not None:
        if not previous.stopped:
            raise RuntimeError('Previous Docker phase did not finish cleanup; next phase blocked')
        await asyncio.to_thread(_empty, environment, previous.project)
    phase = Phase(_sanitize_docker_compose_project_name(environment.session_id))
    _phases[key] = phase
    environment._resource_phase = phase


async def stopped(environment):
    phase = getattr(environment, '_resource_phase', None)
    if phase is not None:
        await asyncio.to_thread(_empty, environment, phase.project)
        phase.stopped = True
