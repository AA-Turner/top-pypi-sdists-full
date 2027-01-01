"""Unreadable values stay empty: the edge of every box-units helper, without a live host."""

from __future__ import annotations

import math
import os
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import pytest

from nousergon_lib import box_units

NOW = datetime.fromtimestamp(1700000100, timezone.utc)


@pytest.mark.parametrize("text", ["@0", "@-5", "@inf", "@nan", "@", "text", "1700000000", "@1e300"])
def test_timestamp_refuses_values_that_are_not_a_positive_moment(text: str) -> None:
    assert box_units._timestamp(text) is None


def test_timestamp_reads_a_fractional_utc_moment() -> None:
    assert box_units._timestamp("@1700000000.5") == datetime(2023, 11, 14, 22, 13, 20, 500000, tzinfo=timezone.utc)


def test_timestamp_never_passes_a_non_finite_count_to_datetime(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[float] = []
    real = datetime

    class Spy:
        @staticmethod
        def fromtimestamp(count: float, tz: timezone) -> datetime:
            calls.append(count)
            return real.fromtimestamp(count, tz)

    monkeypatch.setattr(box_units, "datetime", Spy)
    assert box_units._timestamp("@inf") is None
    assert box_units._timestamp("@nan") is None
    assert calls == []


@pytest.mark.parametrize(("text", "expected"), [
    ("42", 42),
    ("0", 0),
    ("-1", None),
    ("text", None),
    ("", None),
    (None, None),
])
def test_number_refuses_negative_and_text_but_keeps_zero(text: str | None, expected: int | None) -> None:
    assert box_units._number(text) == expected


def test_peak_reads_the_groups_memory_peak(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(box_units, "CGROUP_ROOT", tmp_path / "cgroup")
    peak = tmp_path / "cgroup" / "example.slice" / "worker" / "memory.peak"
    peak.parent.mkdir(parents=True)
    peak.write_text("8192\n", encoding="utf-8")
    assert box_units._peak("/example.slice/worker") == 8192
    assert box_units._peak(None) is None
    assert box_units._peak("/example.slice/missing") is None


def test_peak_refuses_a_group_with_parent_traversal_even_when_a_file_exists(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    root = tmp_path / "cgroup"
    monkeypatch.setattr(box_units, "CGROUP_ROOT", root)
    (root / "a").mkdir(parents=True)
    (root / "b").mkdir(parents=True)
    (root / "b" / "memory.peak").write_text("12345\n", encoding="utf-8")
    assert box_units._peak("/a/../b") is None


def _host_with(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, meminfo_text: str, load: float) -> box_units.Host:
    meminfo = tmp_path / "meminfo"
    meminfo.write_text(meminfo_text, encoding="utf-8")
    monkeypatch.setattr(box_units, "MEMINFO", meminfo)
    monkeypatch.setattr(box_units.os, "cpu_count", lambda: 4)
    monkeypatch.setattr(box_units.os, "getloadavg", lambda: (load, 1.0, 2.0))
    return box_units._host()


def test_host_free_memory_requires_the_kilobyte_unit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    host = _host_with(monkeypatch, tmp_path, "MemAvailable: 2048 MB\n", 0.5)
    assert host.mem_available_bytes is None
    assert (host.vcpus, host.load_1m) == (4, 0.5)


def test_host_free_memory_requires_exactly_three_fields(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    host = _host_with(monkeypatch, tmp_path, "MemAvailable: 2048 kB extra\n", 0.5)
    assert host.mem_available_bytes is None
    assert (host.vcpus, host.load_1m) == (4, 0.5)


def test_host_ignores_an_infinite_load_average(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    host = _host_with(monkeypatch, tmp_path, "MemAvailable: 2048 kB\n", math.inf)
    assert host.load_1m is None
    assert (host.vcpus, host.mem_available_bytes) == (4, 2048 * 1024)


def test_row_has_no_cpu_share_when_the_unit_became_active_now() -> None:
    values = {"ActiveState": "active", "ActiveEnterTimestamp": f"@{int(NOW.timestamp())}", "CPUUsageNSec": "1000000000"}
    row = box_units._row("example.service", values, NOW, 4, None)
    assert row.avg_cpu_share_pct is None


def test_row_has_no_cpu_share_for_a_unit_active_in_the_future() -> None:
    values = {
        "ActiveState": "active",
        "ActiveEnterTimestamp": f"@{int(NOW.timestamp()) + 60}",
        "CPUUsageNSec": "1000000000",
    }
    row = box_units._row("example.service", values, NOW, 4, None)
    assert row.avg_cpu_share_pct is None


@pytest.mark.parametrize(("start", "end"), [("100", "100"), ("100", "50")])
def test_row_has_no_last_run_when_end_is_not_after_start(start: str, end: str) -> None:
    values = {"ExecMainStartTimestamp": f"@{start}", "ExecMainExitTimestamp": f"@{end}"}
    row = box_units._row("example.service", values, NOW, 4, None)
    assert row.last_run_seconds is None


def test_blocks_refuses_a_line_without_equals() -> None:
    with pytest.raises(ValueError):
        box_units._blocks("Id=example.service\nnot-a-pair")


def test_blocks_refuses_a_repeated_property_that_may_not_repeat() -> None:
    with pytest.raises(ValueError):
        box_units._blocks("Id=first.service\nId=second.service")


def test_blocks_keeps_a_repeated_property_that_may_repeat() -> None:
    assert box_units._blocks("EnvironmentFiles=/a\nEnvironmentFiles=/b") == [{"EnvironmentFiles": "/a\n/b"}]


def test_names_leaves_out_empty_lines_templates_and_other_unit_kinds(monkeypatch: pytest.MonkeyPatch) -> None:
    loaded = "\n".join([
        "",
        "   ",
        "good.service loaded active running",
        "good.timer loaded active waiting",
        "good.slice loaded active active",
        "template@.service loaded inactive dead",
        "other.socket loaded active listening",
    ])

    def run_command(argv: Sequence[str]) -> str:
        if argv[1] == "list-units":
            return loaded
        if argv[1] == "list-unit-files":
            return ""
        if argv[1] == "show" and argv[2] == "--property=Id,FragmentPath":
            return "\n\n".join(f"Id={name}\nFragmentPath=/etc/systemd/system/{name}" for name in argv[4:])
        raise AssertionError(f"unexpected systemctl call: {argv}")

    monkeypatch.setattr(box_units, "run_command", run_command)
    assert box_units._names(["/etc/systemd/"]) == ["good.service", "good.slice", "good.timer"]


def test_secret_findings_does_not_treat_an_empty_environment_files_line_as_a_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[str] = []
    real_stat = os.stat

    def spy(path: object, *args: object, **kwargs: object) -> os.stat_result:
        seen.append(str(path))
        return real_stat(path, *args, **kwargs)  # pyright: ignore[reportArgumentType]

    monkeypatch.setattr(box_units.os, "stat", spy)
    found, problems = box_units._secret_findings({"EnvironmentFiles": "\n"}, frozenset())
    assert (found, problems) == ([], [])
    assert seen == []
