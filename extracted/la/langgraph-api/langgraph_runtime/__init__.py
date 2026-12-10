"""Edition-selected runtime modules.

Each ``langgraph_runtime.<name>`` stub replaces itself in ``sys.modules`` with
the active edition's module on first import, so importing one never imports
the others.
"""

import importlib
import importlib.util
import os
import sys


def _alias(name: str) -> None:
    edition = os.environ.get("LANGGRAPH_RUNTIME_EDITION")
    if not edition:
        raise ValueError(
            "LANGGRAPH_RUNTIME_EDITION environment variable is not set."
            " Expected LANGGRAPH_RUNTIME_EDITION to be set to one of:\n"
            " - inmem\n"
            " - postgres\n"
        )
    package = (
        "langgraph_api.runtime"
        if edition == "inmem"
        else f"langgraph_runtime_{edition}"
    )
    if importlib.util.find_spec(package.partition(".")[0]) is None:
        raise ImportError(
            "Langgraph runtime backend not found. Please install with "
            f'`pip install "langgraph-runtime-{edition}"`'
        )
    sys.modules[name] = importlib.import_module(f"{package}.{name.rpartition('.')[2]}")
