from importlib import import_module
from types import ModuleType

__all__ = [
    "appointments",
    "diagnostics",
    "ehr",
    "fieldagent",
    "graph",
    "mcp",
    "patient",
    "person",
    "provider",
    "rppg",
    "session",
    "telehealth",
    "tenantadmin",
    "vitals",
]


def __getattr__(name: str) -> ModuleType:
    if name not in __all__:
        raise AttributeError(name)
    module = import_module(f"{__package__}.openapi_generated.{name}.models")
    globals()[name] = module
    return module
