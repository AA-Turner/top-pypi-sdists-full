"""What a record's field says about itself: its word on screen, how it is drawn, its unit, who may see it, where it is kept.

Standard library only: words and units load without pydantic (DESIGN.md)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from ..compat import StrEnum


class ValueType(StrEnum):
    """How a value is drawn. One shared component per type on the dashboard (`packages/ui`)."""

    STATUS = "status"
    NUMBER = "number"
    CHART = "chart"
    TIME = "time"
    NAME = "name"
    PERSON = "person"
    LINK = "link"
    COUNT = "count"
    TEXT = "text"
    #: May the reader do this, and if not, why and until when.
    ACCESS = "access"
    #: One of a fixed list of words.
    CHOICE = "choice"
    YES_NO = "yes_no"
    #: Keys the sender chose, each with a value.
    MAP = "map"
    #: A structured value read whole.
    BLOCK = "block"


class Unit(StrEnum):
    """What a number counts. Its word and size rules are generated from here, never typed again."""

    STEP = "step"
    TOKEN = "token"
    BYTE = "byte"
    SECOND = "second"
    MINUTE = "minute"
    USD = "usd"
    USD_PER_HOUR = "usd_per_hour"
    #: Between 0 and 1.
    RATIO = "ratio"
    #: Between 0 and 100.
    PERCENT = "percent"
    BYTE_PER_SECOND = "byte_per_second"
    #: Times a second something happened.
    PER_SECOND = "per_second"
    WATT = "watt"
    CELSIUS = "celsius"
    MEGAHERTZ = "megahertz"
    #: CPU cores; 0.5 is half of one's time.
    CORE = "core"


@dataclass(frozen=True)
class Column:
    """Kept in a column under another name than the field's (`size` of a file is `size_bytes`)."""

    name: str
    #: None: the record's own table.
    table: str | None = None


@dataclass(frozen=True)
class Key:
    """Kept under a key of a free-form column. This is the only place that knows where: read it through the record."""

    column: str
    path: tuple[str, ...]
    table: str | None = None

    def __init__(self, column: str, *path: str, table: str | None = None) -> None:
        if not path:
            raise ValueError(f"a key of {column} needs its name")
        object.__setattr__(self, "column", column)
        object.__setattr__(self, "path", path)
        object.__setattr__(self, "table", table)


@dataclass(frozen=True)
class Worked:
    """Not kept: worked out on read by the one function named here (`app.runs.metrics.run_values:get_run_value`). It returns
    this fact, the SQL that reads it, or an answer that holds it."""

    by: str


@dataclass(frozen=True)
class FieldFacts:
    """Attach with `Annotated[<type>, FieldFacts(...)]`: no request or response schema changes."""

    label: str
    value_type: ValueType
    unit: Unit | None = None
    #: A share link shows a field only when it says so.
    is_public: bool = False
    #: The function a share link cuts the value with, `module:function` or `module:Class.method`; None: it is shown whole.
    #: It takes the value, or the row that holds it, then what the page knows (the span, its metrics). Every shared answer
    #: also has its logins and machine labels cut on the way out (`app/accounts/sharing/public/outgoing.py`).
    public_cut: str | None = None
    #: None: the column named like the field.
    home: Column | Key | Worked | None = None
    #: The field holds several of these.
    is_list: bool = False

    def __post_init__(self) -> None:
        if self.public_cut and not self.is_public:
            raise ValueError(f"{self.label} has a cut for a share link and is not public")


#: The one free-form field of a record: what a script, a person or another tool added. Shown as sent, never looked into.
OPEN_FIELD = FieldFacts("Metadata", ValueType.MAP)
#: The same on a record whose share link shows it, without what Probe itself wrote there of a person or a place.
PUBLIC_OPEN_FIELD = replace(
    OPEN_FIELD, is_public=True, public_cut="app.accounts.sharing.public.launch_facts:build_public_metadata"
)


def get_field_facts(record: Any, name: str) -> FieldFacts | None:
    """The facts of a record's (or a projection's) field, None when it states none."""
    return next((fact for fact in record.model_fields[name].metadata if isinstance(fact, FieldFacts)), None)


def get_label(record: Any, name: str) -> str:
    """The word for a record's field. A field that states none is a bug in the caller."""
    if (facts := get_field_facts(record, name)) is None:
        raise ValueError(f"{record.__name__}.{name} states no word")
    return facts.label
