"""Every reading Probe takes from a machine, read and checked from `hardware_readings.json`. The SDK and the dashboard
get copies (codegen); probe-node keeps its own types and a Go test holds it to the file."""

from __future__ import annotations

import json
from collections import Counter
from enum import Enum
from pathlib import Path
from typing import TypeVar

from ... import metric_names
from ...records.field_facts import Unit
from ...records.metric.vocabulary import HARDWARE_KEY_PREFIX, MetricAgg
from ...units import SECONDS_PER_MINUTE
from .reading import HardwareReading, HardwareReadings, ReadingScope, ReadingWriter, RunPageSet

HARDWARE_READINGS_PATH = Path(__file__).with_name("hardware_readings.json")
MINUTE_RULES = frozenset({MetricAgg.MEAN, MetricAgg.MAX, MetricAgg.MIN})
JOIN_RULES = MINUTE_RULES | {MetricAgg.SUM}
REQUIRED_FIELDS = frozenset({"key", "title", "short_title", "unit", "scope", "minute", "join"})
OPTIONAL_FIELDS = frozenset({"run_page", "agent", "stands_in_for", "is_event"})

Word = TypeVar("Word", bound=Enum)


class HardwareReadingsError(ValueError):
    """The list breaks a rule; the message names the entry and the field."""


def load_hardware_readings(path: Path = HARDWARE_READINGS_PATH) -> HardwareReadings:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if raw["step_seconds"] != SECONDS_PER_MINUTE:
        raise HardwareReadingsError(f"step_seconds is {raw['step_seconds']}: every writer sends one point a minute")
    scopes = {
        _read_word(ReadingScope, scope, "scopes"): {
            _read_word(ReadingWriter, writer, f"scope {scope}"): tuple(labels) for writer, labels in writers.items()
        }
        for scope, writers in raw["scopes"].items()
    }
    found = HardwareReadings(tuple(_read_entry(entry) for entry in raw["readings"]), scopes)
    _check_list(found)
    return found


def _read_entry(entry: dict) -> HardwareReading:
    name = f"entry {entry.get('key')!r}"
    missing, unknown = REQUIRED_FIELDS - set(entry), set(entry) - REQUIRED_FIELDS - OPTIONAL_FIELDS
    if missing or unknown:
        raise HardwareReadingsError(f"{name}: missing {sorted(missing)}, unknown {sorted(unknown)}")
    for field in ("key", "title", "short_title"):
        if not isinstance(entry[field], str) or not entry[field].strip():
            raise HardwareReadingsError(f"{name}: {field} is empty")
    minute, join = _read_word(MetricAgg, entry["minute"], name), _read_word(MetricAgg, entry["join"], name)
    if minute not in MINUTE_RULES or join not in JOIN_RULES:
        raise HardwareReadingsError(f"{name}: a minute is not made by {minute}, or parts not joined by {join}")
    return HardwareReading(
        key=entry["key"],
        title=entry["title"],
        short_title=entry["short_title"],
        unit=None if entry["unit"] is None else _read_word(Unit, entry["unit"], name),
        scope=_read_word(ReadingScope, entry["scope"], name),
        minute=minute,
        join=join,
        run_page=_read_word(RunPageSet, entry["run_page"], name) if "run_page" in entry else None,
        is_for_agent=entry.get("agent", False),
        stands_in_for=entry.get("stands_in_for"),
        is_event=entry.get("is_event", False),
    )


def _read_word(words: type[Word], value: object, where: str) -> Word:
    try:
        return words(value)
    except ValueError:
        raise HardwareReadingsError(f"{where}: {value!r} is not a {words.__name__}") from None


def _check_list(found: HardwareReadings) -> None:
    """Each `hw/` name of `metric_names.py` has one entry, each scope its labels, and a stand-in stands in for an entry."""
    names = {name for name in vars(metric_names).values() if isinstance(name, str) and name.startswith(HARDWARE_KEY_PREFIX)}
    counts = Counter(reading.key for reading in found.readings)
    problems = {
        "listed twice": [key for key, count in counts.items() if count > 1],
        "not in metric_names.py": counts.keys() - names,
        "in metric_names.py and not listed": names - counts.keys(),
        "a stand-in for a reading that is not listed": [
            reading.key for reading in found.readings if reading.stands_in_for and reading.stands_in_for not in counts
        ],
        "a scope with no labels row": set(ReadingScope) - found.scopes.keys(),
        "a scope no writer sends": [scope for scope, writers in found.scopes.items() if not writers],
    }
    said = [f"{problem}: {sorted(keys)}" for problem, keys in problems.items() if keys]
    if said:
        raise HardwareReadingsError("; ".join(said))


HARDWARE_READINGS = load_hardware_readings()
