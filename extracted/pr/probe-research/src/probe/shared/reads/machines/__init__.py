"""The team's machines as `probe compute` and the MCP `compute` tool both print them: one set of cells, so both say the
same numbers. The words for events and job ends come from the server."""

from .machine import (
    CARD_COLUMNS,
    DISK_COLUMNS,
    GPU_COLUMNS,
    MachineView,
    build_machine_view,
    describe_missing,
    is_quiet,
)
from .machines import (
    FleetView,
    build_fleet_view,
    find_machines,
    get_cluster_name,
    get_gpus,
    get_machine_name,
    get_run_label,
    get_state,
)
from .readings import format_measurement, get_column, get_reading_name
from .table import NO_READING, Table

__all__ = [
    "CARD_COLUMNS",
    "DISK_COLUMNS",
    "GPU_COLUMNS",
    "NO_READING",
    "FleetView",
    "MachineView",
    "Table",
    "build_fleet_view",
    "build_machine_view",
    "describe_missing",
    "find_machines",
    "format_measurement",
    "get_cluster_name",
    "get_column",
    "get_gpus",
    "get_machine_name",
    "get_reading_name",
    "get_run_label",
    "get_state",
    "is_quiet",
]
