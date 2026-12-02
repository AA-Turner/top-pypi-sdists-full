"""Machines — other computers that joined this AgntSpace to run work for it.

The AgntSpace that owns the vault is the *hub*. A machine joins it once
(``agntspace machine join <code>``, device pairing at the ``machine`` scope),
then connects out and polls for jobs. It never reads the vault: its token
reaches ``/api/machine-agent/`` and nothing else. Plan:
``tasks/plan-machines.md``; decision: ``tasks/decisions.md`` 2026-11-13.

- ``service.MachineService`` — the hub's registry and job queue.
- ``agent.MachineAgent`` — the loop that runs on a machine.
- ``runners`` — GitHub Actions runners a machine installs and supervises.
- ``github.GitHubClient`` — the hub's GitHub calls (runner tokens, release
  assets, repository variables).
"""

from agntspace.machines.service import JOB_KINDS, MachineService

__all__ = ["JOB_KINDS", "MachineService"]
