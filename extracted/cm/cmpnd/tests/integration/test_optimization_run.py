"""HEAD's half of the optimization-run contract proof.

``optimization_run_probe.py`` is the whole test; this module only points an
interpreter at it. The probe is executed as a subprocess rather than imported so
HEAD runs it exactly as ``compat_sweep.py`` runs it under each published
client's venv — same entry point, same environment contract, same failure text.
Importing it here would leave the two callers free to diverge in the way that
matters most (what is actually on ``sys.path``).

Running it against HEAD is not redundant with the sweep. The sweep probes
*published* clients, so a wire change that has not shipped yet — the client half
of a serve change, sitting on main unreleased — is covered by nobody until this
runs. That is precisely the state the outage was in.

Skipped when serve isn't up; see ``conftest.py``.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.integration]

PROBE = Path(__file__).with_name("optimization_run_probe.py")


def test_head_client_completes_an_optimization_run(rails_client) -> None:  # noqa: ANN001 — fixture only gates on reachability
    """Start and finish a run through the SDK, then read the record back."""
    # Drop PYTHONPATH rather than blanking it: an empty entry reads as the
    # current directory on some platforms, which is the leak this prevents.
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    result = subprocess.run(
        [sys.executable, str(PROBE)],
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    # Both streams: the probe narrates on stdout and annotates on stderr, and a
    # failure is unreadable without the pair.
    assert result.returncode == 0, f"probe failed\n--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
