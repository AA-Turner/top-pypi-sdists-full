"""SDK clients, re-exported lazily so importing one client imports one module.

Importing a client used to import all 43 connector clients and every generated
model in the package, which dominated the cost of a single `hc` invocation. The
values are still importable exactly as before (``from healthcloud.clients import
AmsAdminClient``); only the module import order changed.
"""

from __future__ import annotations

from importlib import import_module
from typing import Any

# exported name -> submodule that defines it
_LAZY_EXPORTS: dict[str, str] = {
    "AmsAdminClient": ".ams_admin",
    "AmsClient": ".ams",
    "AnalyticsClient": ".analytics",
    "AppointmentsClient": ".appointments",
    "AssistantClient": ".assistant",
    "CommunicationsClient": ".communications",
    "ConnectivityClient": ".stub",
    "DiagnosticsClient": ".diagnostics",
    "EhrClient": ".ehr",
    "FieldAgentClient": ".fieldagent",
    "GraphClient": ".graph",
    "MCPClient": ".mcp",
    "PatientClient": ".patient",
    "PersonClient": ".person",
    "ProviderClient": ".provider",
    "StubServiceClient": ".stub",
    "TelehealthClient": ".telehealth",
    "VitalsClient": ".vitals",
}

__all__ = sorted(_LAZY_EXPORTS)


def __getattr__(name: str) -> Any:
    """Import the defining module on first access, then cache the value."""
    module_path = _LAZY_EXPORTS.get(name)
    if module_path is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(module_path, __name__), name)
    globals()[name] = value
    return value
