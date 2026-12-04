"""HEAD's half of the credential-refusal probe.

``credential_refusal_probe.py`` is the whole test, and this module points an
interpreter at it. It runs as a subprocess so HEAD runs it exactly as
``compat_sweep.py`` runs it under each published client's venv.

Skipped when serve isn't up; see ``conftest.py``.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.integration]

PROBE = Path(__file__).with_name("credential_refusal_probe.py")


def test_head_client_shows_serves_no_credential_refusal(rails_client) -> None:  # noqa: ANN001 — fixture only gates on reachability
    """Deploy naming a provider the organization does not have, and read serve's refusal."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    result = subprocess.run(
        [sys.executable, str(PROBE)],
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )
    assert result.returncode == 0, f"probe failed\n--- stdout ---\n{result.stdout}\n--- stderr ---\n{result.stderr}"
