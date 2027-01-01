"""Keep the outcome of Harbor's verifier command for missing reward diagnostics."""
import json
from pathlib import Path

NAME = "verifier-command.json"


def record(paths, command, code, stderr):
    if not (command.startswith("(/tests/") and "test-stdout.txt" in command):
        return
    try:
        directory = paths.trial_dir
        (directory / NAME).write_text(json.dumps({"return_code": code, "stderr": (stderr or "")[-2000:]}))
    except (AttributeError, OSError):
        pass


def diagnostic(directory):
    try:
        result = json.loads((Path(directory) / NAME).read_text())
        return {key: result[key] for key in ("return_code", "stderr")}
    except (OSError, ValueError, KeyError, TypeError):
        return None
