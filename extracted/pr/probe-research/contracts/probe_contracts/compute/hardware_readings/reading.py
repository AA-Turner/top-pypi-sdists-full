"""One hardware reading: its name, its unit, what it is measured on, and how several of it become one number.
Standard library only: codegen copies this file into the SDK, with the list below it."""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass

from ...compat import StrEnum
from ...records.field_facts import Unit
from ...records.metric.vocabulary import MetricAgg
from ...units import format_byte_rate, format_file_size

#: What follows a reading's number; sizes and rates pick their own (`format_value`).
UNIT_SIGNS = {
    Unit.PERCENT: "%",
    Unit.WATT: " W",
    Unit.CELSIUS: " °C",
    Unit.MEGAHERTZ: " MHz",
    Unit.CORE: " cores",
    Unit.PER_SECOND: " a second",
}


class ReadingScope(StrEnum):
    """What one reading is measured on."""

    GPU = "gpu"
    MACHINE = "machine"
    DISK = "disk"
    #: A network card or an InfiniBand port.
    CARD = "card"
    JOB = "job"
    #: A job's share of one GPU.
    JOB_GPU = "job_gpu"
    PROCESS = "process"


class ReadingWriter(StrEnum):
    """Who sends readings. Each spells a part's labels its own way."""

    #: Probe inside the run.
    SDK = "sdk"
    #: Probe on the machine.
    PROBE_NODE = "probe_node"
    #: The W&B import.
    WANDB = "wandb"


class RunPageSet(StrEnum):
    """Where a run's page draws a reading of its machines."""

    FIRST = "first"
    #: Behind "Show more charts".
    MORE = "more"


@dataclass(frozen=True)
class HardwareReading:
    #: The metric's stored name (`metric_names.py`).
    key: str
    #: What a chart is called.
    title: str
    #: The same under a heading that names the part ("GPU 3").
    short_title: str
    #: None: a plain count.
    unit: Unit | None
    scope: ReadingScope
    #: How the readings inside a minute become one.
    minute: MetricAgg
    #: How a run's parts become one line.
    join: MetricAgg
    #: None: a run's page does not draw it from the machine.
    run_page: RunPageSet | None = None
    #: One of the few an agent's answer holds.
    is_for_agent: bool = False
    #: The better reading's key. An older probe-node sends only this one.
    stands_in_for: str | None = None
    #: One point each time something happens, not one a minute: a gap is not a pause.
    is_event: bool = False

    @property
    def unit_sign(self) -> str:
        """`%`, ` °C`, ` W`: written right after the number. "" for a count, a size and a rate."""
        return UNIT_SIGNS.get(self.unit, "") if self.unit else ""

    def format_value(self, value: float) -> str:
        """`97.4%`, `88 °C`, `14 GiB`, `410 MB/s`: four digits at most."""
        if not math.isfinite(value):
            return str(value)
        if self.unit is Unit.BYTE:
            return format_file_size(value)
        if self.unit is Unit.BYTE_PER_SECOND:
            return format_byte_rate(value)
        return f"{f'{value:,.0f}' if abs(value) >= 1_000 else f'{value:.4g}'}{self.unit_sign}"


@dataclass(frozen=True)
class HardwareReadings:
    #: In the order their charts are drawn.
    readings: tuple[HardwareReading, ...]
    scopes: Mapping[ReadingScope, Mapping[ReadingWriter, tuple[str, ...]]]

    def get_reading(self, key: str) -> HardwareReading | None:
        """None: not a reading Probe takes itself."""
        return next((reading for reading in self.readings if reading.key == key), None)

    def __getitem__(self, key: str) -> HardwareReading:
        """For a key of `metric_names.py`, which the list always has."""
        reading = self.get_reading(key)
        if reading is None:
            raise KeyError(key)
        return reading

    def get_labels(self, scope: ReadingScope, writer: ReadingWriter) -> tuple[str, ...]:
        """The labels that may tell one part of the scope from another in this writer's points. A point may lack some."""
        return self.scopes[scope].get(writer, ())
