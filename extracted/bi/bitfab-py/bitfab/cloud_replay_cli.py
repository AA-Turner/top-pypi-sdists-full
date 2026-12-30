from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from bitfab import cloud_execute

HINT = "Add --cloud to run the same scenarios on GitHub Actions; bitfab-run-scenarios --cloud --help explains it."

HELPER = Path(__file__).with_name("cloudReplay.mjs")

NO_NODE = "Running scenarios on GitHub Actions needs Node.js 18+ on PATH as node"


def is_cloud_command(argv: Sequence[str]) -> bool:
    return any(arg == "--cloud" or arg.startswith("--cloud-") for arg in argv)


def run_cloud_command(argv: Sequence[str], *, helper: Path = HELPER) -> int:
    if list(argv) == ["--cloud-execute"]:
        return cloud_execute.main()
    node = shutil.which("node")
    if node is None:
        print(NO_NODE, file=sys.stderr)
        return 1
    env = {
        **os.environ,
        "BITFAB_REPLAY_COMMAND": json.dumps(
            [sys.executable, "-m", "bitfab.replay_cli"]
        ),
        "BITFAB_SDK_LANGUAGE": "python",
    }
    with subprocess.Popen([node, str(helper), *argv], env=env) as child:
        while True:
            try:
                return child.wait()
            except KeyboardInterrupt:
                continue
