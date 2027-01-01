from __future__ import annotations

from typing import List, Type

from agent_server.harnesses.accio_work import AccioWorkHarness
from agent_server.harnesses.acp import ACPHarness
from agent_server.harnesses.base import BaseHarness
from agent_server.harnesses.claudecode import ClaudeCodeHarness
from agent_server.harnesses.claweval import ClawevalHarness
from agent_server.harnesses.codex import CodexHarness
from agent_server.harnesses.openclaw import OpenClawHarness
from agent_server.harnesses.opencode import OpencodeHarness


def builtin_harness_types() -> List[Type[BaseHarness]]:
    return [
        AccioWorkHarness,
        ACPHarness,
        ClaudeCodeHarness,
        ClawevalHarness,
        CodexHarness,
        OpenClawHarness,
        OpencodeHarness,
    ]


__all__ = ["builtin_harness_types"]
