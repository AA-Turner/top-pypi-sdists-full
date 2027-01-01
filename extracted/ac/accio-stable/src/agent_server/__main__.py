"""Run Agent Server with ``python -m agent_server``."""

from __future__ import annotations

from typing import Optional, Sequence
from copy import deepcopy

import uvicorn
from uvicorn.config import LOGGING_CONFIG

from agent_server.app import AgentServerContext
from agent_server.config import parse_config


def main(argv: Optional[Sequence[str]] = None) -> None:
    """Parse process configuration and run Agent Server."""
    config = parse_config(argv)
    context = AgentServerContext.get_context()
    log_config = deepcopy(LOGGING_CONFIG)
    for name in ("agent_server", "model_proxy"):
        log_config["loggers"][name] = {
            "handlers": ["default"], "level": config.log_level.upper(), "propagate": False,
        }
    uvicorn.run(
        context.create_app(config),
        host=config.host,
        port=config.port,
        log_level=config.log_level,
        log_config=log_config,
    )


if __name__ == "__main__":
    main()
