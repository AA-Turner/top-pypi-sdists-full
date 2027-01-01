"""Configure Python CPU discovery inside an ephemeral Linux task container."""

import logging
import shlex
from pathlib import Path


async def install_cpu_budget(environment):
    script = Path(__file__).with_name("install.py").read_text()
    command = ('for py in python python3; do '
               'if command -v "$py" >/dev/null && "$py" -I -c "import sys" 2>/dev/null; then '
               'exec "$py" -I -c ' + shlex.quote(script) + '; fi; done')
    result = await environment.exec(command, cwd="/", timeout_sec=30)
    if result.return_code or result.stderr:
        logging.getLogger(__name__).warning("Task Python CPU discovery: %s", result.stderr)
