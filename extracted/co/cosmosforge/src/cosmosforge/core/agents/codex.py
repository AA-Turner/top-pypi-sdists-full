"""Keep Harbor's Codex lifecycle while delivering large prompts over stdin."""

import shlex
import tempfile
from pathlib import Path
from uuid import uuid4

from harbor.agents.installed.codex import Codex


class StdinCodex(Codex):
    async def exec_as_agent(self, environment, command, **kwargs):
        prefix, separator, remainder = command.partition(" -- ")
        prompt, redirect, tail = remainder.rpartition(" 2>&1 </dev/null | tee ")
        if "codex exec " in prefix and separator and redirect:
            tokens = shlex.split(prompt)
            if len(tokens) != 1:
                raise ValueError("Unexpected Harbor Codex prompt command")
            remote = f"/tmp/cf-codex-prompt-{uuid4().hex}"
            with tempfile.TemporaryDirectory(prefix="cf-codex-prompt-") as directory:
                path = Path(directory) / "prompt.txt"
                path.write_text(tokens[0])
                await environment.upload_file(path, remote)
            command = f"{prefix} -- - 2>&1 <{shlex.quote(remote)} | tee {tail}"
        return await super().exec_as_agent(environment, command=command, **kwargs)
