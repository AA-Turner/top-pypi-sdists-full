"""
Guards against pycarlo depending on marshmallow again.

Airflow 3.3+ constraints pin marshmallow 4, and every dataclasses-json release requires
marshmallow<4, so either dependency makes pycarlo (and airflow-mcd) uninstallable there.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).parent.parent
_FORBIDDEN = (
    "dataclasses_json",
    "dataclasses-json",
    "marshmallow",
    "typing_inspect",
    "typing-inspect",
)


def test_runtime_requirements_exclude_marshmallow():
    # setup.py reads install_requires from requirements.txt.
    requirements = (_REPO_ROOT / "requirements.txt").read_text().splitlines()
    names = {
        re.split(r"[<>=!~\[;\s]", line.strip(), maxsplit=1)[0].lower()
        for line in requirements
        if line.strip() and not line.strip().startswith("#")
    }
    assert not names & set(_FORBIDDEN)


_IMPORT_EVERYTHING = """
import importlib, json, pkgutil, sys
import pycarlo

for module in pkgutil.walk_packages(pycarlo.__path__, prefix="pycarlo."):
    importlib.import_module(module.name)
print(json.dumps(sorted(sys.modules)))
"""


def test_importing_pycarlo_never_loads_marshmallow():
    # A subprocess, because the test suite itself imports dataclasses-json (a dev dependency).
    output = subprocess.run(
        [sys.executable, "-c", _IMPORT_EVERYTHING],
        cwd=_REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    loaded = json.loads(output.strip().splitlines()[-1])
    assert [m for m in loaded if m.split(".")[0] in _FORBIDDEN] == []
