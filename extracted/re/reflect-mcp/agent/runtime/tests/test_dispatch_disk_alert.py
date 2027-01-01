# @scry.entry
# id: code.test-dispatch-disk-alert~61af84fa
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:dispatcher"
#   - "dispatcher"
#   - "topic:disk-space"
#   - "disk-space"
#   - "topic:tests"
#   - "tests"
# summary: >
#   Tests dm-1 to dm-9 of the dispatcher's disk message (unit WT4,
#   architect request 9dd71f01; code agent/runtime/disk_alert.py and
#   _disk_alert_step in agent/runtime/dispatch.py). One message when a
#   filesystem's used share goes above 85% and one above 95%; no repeat
#   until a reading under 80% or 90%; the share is the higher of bytes
#   and inodes; one message per filesystem; a first reading at 96% gives
#   the 95% message only; a read that raises sends nothing and does not
#   stop the tick; a dry-run tick sends nothing and writes no state; a
#   tmpfs, squashfs, overlay, pseudo or /boot filesystem is not read.
#   Every test writes under tmp_path; none reaches the real originator
#   inbox or the real state file. Also: test_dispatch_disk_alert, dm-1,
#   dm-9, hysteresis test, inode share test, disk-alert.json test.
# rationale: >
#   Pins the rules M1 to M5 of the disk message so a later change to the
#   thresholds, the re-arm distance or the list of filesystems fails a
#   named test.
# applies: changing agent/runtime/disk_alert.py, changing
#   _disk_alert_step, changing insights_disk.read_filesystems
# seeded_questions:
#   - "Which tests cover the dispatcher's disk message?"
#   - "disk alert hysteresis test"
# @scry.entry.end
"""Tests of the dispatcher's disk message (unit WT4)."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from agent.runtime import disk_alert, dispatch
from agent.runtime.disk_alert import Reading

MB = 1024 * 1024
AT = datetime(2026, 12, 17, 23, 40, 0, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _no_real_paths(tmp_path, monkeypatch):
    """No test of this file can reach the real inbox or state file:
    the dispatcher's project root is a temp folder throughout."""
    monkeypatch.setattr(dispatch, "PROJECT_ROOT", tmp_path)


def fs(mount: str, bytes_pct: int, inodes_pct: int = 10) -> Reading:
    return Reading(mount=mount, bytes_pct=bytes_pct, inodes_pct=inodes_pct,
                   free_mb=(100 - bytes_pct) * 5000, size_mb=500_000,
                   free_inodes=(100 - inodes_pct) * 300_000)


def feed(root: Path, *readings: Reading) -> str:
    return disk_alert.run(root, read=lambda: list(readings), now=AT)


def inbox(root: Path) -> list[Path]:
    d = root / disk_alert.INBOX_REL
    return sorted(d.glob("*.md")) if d.is_dir() else []


def parsed(path: Path) -> tuple[dict, str]:
    _, front, body = path.read_text().split("---\n", 2)
    return yaml.safe_load(front), body


def thresholds(root: Path) -> list[int]:
    """The threshold each message in the inbox names, in file order."""
    return sorted(int(p.name.split("-above-")[1].split("-")[0]) for p in inbox(root))


# ── dm-1 ───────────────────────────────────────────────────────────────

def test_dm1_passing_85_gives_one_message_and_a_higher_reading_none(tmp_path):
    feed(tmp_path, fs("/mnt/ext", 84))
    assert inbox(tmp_path) == []
    feed(tmp_path, fs("/mnt/ext", 86))
    assert len(inbox(tmp_path)) == 1
    front, body = parsed(inbox(tmp_path)[0])
    assert "/mnt/ext" in front["subject"]
    assert "Threshold passed: 85%" in body
    feed(tmp_path, fs("/mnt/ext", 87))
    assert len(inbox(tmp_path)) == 1


# ── dm-2 ───────────────────────────────────────────────────────────────

def test_dm2_no_second_message_until_a_reading_under_80(tmp_path):
    for pct in (84, 86, 87, 82, 86):
        feed(tmp_path, fs("/mnt/ext", pct))
    assert thresholds(tmp_path) == [85]  # 82 is not under 80
    feed(tmp_path, fs("/mnt/ext", 79))
    assert thresholds(tmp_path) == [85]
    feed(tmp_path, fs("/mnt/ext", 86))
    assert thresholds(tmp_path) == [85, 85]


def test_a_reading_of_exactly_80_does_not_re_arm(tmp_path):
    for pct in (86, 80, 86):
        feed(tmp_path, fs("/mnt/ext", pct))
    assert thresholds(tmp_path) == [85]


# ── dm-3 ───────────────────────────────────────────────────────────────

def test_dm3_95_is_its_own_message_with_its_own_re_arm_at_90(tmp_path):
    feed(tmp_path, fs("/mnt/ext", 86))
    feed(tmp_path, fs("/mnt/ext", 96))
    assert thresholds(tmp_path) == [85, 95]
    newest = max(inbox(tmp_path), key=lambda p: "-above-95-" in p.name)
    assert "Threshold passed: 95%" in parsed(newest)[1]
    feed(tmp_path, fs("/mnt/ext", 91))
    feed(tmp_path, fs("/mnt/ext", 96))
    assert thresholds(tmp_path) == [85, 95]  # 91 is not under 90
    feed(tmp_path, fs("/mnt/ext", 89))
    feed(tmp_path, fs("/mnt/ext", 96))
    assert thresholds(tmp_path) == [85, 95, 95]  # one more for 95, none for 85


# ── dm-4 ───────────────────────────────────────────────────────────────

def _statvfs(blocks, bfree, files, ffree):
    return SimpleNamespace(f_blocks=blocks, f_bfree=bfree, f_bavail=bfree,
                           f_frsize=MB, f_files=files, f_ffree=ffree, f_favail=ffree)


def test_dm4_inodes_at_86_with_bytes_at_40_gives_the_85_message(tmp_path):
    mounts = tmp_path / "mounts"
    mounts.write_text("/dev/sda /mnt/ext ext4 rw,relatime 0 0\n")
    # 400 of 1000 MB used (40%), 860 of 1000 inodes used (86%).
    read = lambda: disk_alert.read_shares(  # noqa: E731
        str(mounts), lambda path: _statvfs(1000, 600, 1000, 140))
    (r,) = read()
    assert (r.bytes_pct, r.inodes_pct, r.share) == (40, 86, 86)
    assert (r.free_mb, r.free_inodes) == (600, 140)

    disk_alert.run(tmp_path, read=read, now=AT)
    (msg,) = inbox(tmp_path)
    front, body = parsed(msg)
    assert "Threshold passed: 85%" in body
    assert "Space used: 40% (600 MB free of 1,000 MB)" in body
    assert "Inodes used: 86% (140 inodes free)" in body
    assert front["subject"] == "Disk: /mnt/ext has 86% of its inodes used (140 inodes free)"
    assert "40%" in front["summary"] and "86%" in front["summary"]


def test_percent_is_rounded_up_as_df_prints_it():
    assert disk_alert.df_pct(851, 149) == 86   # 85.1% is printed as 86%
    assert disk_alert.df_pct(850, 150) == 85
    assert disk_alert.df_pct(0, 0) == 0        # no inode count at all


# ── dm-5 ───────────────────────────────────────────────────────────────

def test_dm5_each_filesystem_has_its_own_messages(tmp_path):
    feed(tmp_path, fs("/", 50), fs("/mnt/ext", 86))
    (first,) = inbox(tmp_path)
    assert "-disk-mnt-ext-above-85-" in first.name
    feed(tmp_path, fs("/", 86), fs("/mnt/ext", 87))
    names = [p.name for p in inbox(tmp_path)]
    assert len(names) == 2
    assert sum("-disk-root-above-85-" in n for n in names) == 1
    front, _ = parsed(next(p for p in inbox(tmp_path) if "-disk-root-" in p.name))
    assert front["subject"].startswith("Disk: / is 86% used")


# ── dm-6 ───────────────────────────────────────────────────────────────

def test_dm6_a_first_reading_at_96_gives_one_message_for_95(tmp_path):
    feed(tmp_path, fs("/mnt/ext", 96))
    assert thresholds(tmp_path) == [95]
    feed(tmp_path, fs("/mnt/ext", 96))
    feed(tmp_path, fs("/mnt/ext", 91))
    feed(tmp_path, fs("/mnt/ext", 88))
    assert thresholds(tmp_path) == [95]  # no late message for 85 either


# ── dm-7 ───────────────────────────────────────────────────────────────

def test_dm7_a_read_that_raises_sends_nothing_and_does_not_stop_the_tick(
    tmp_path, monkeypatch, capsys
):
    def broken():
        raise OSError("statvfs: Input/output error")

    monkeypatch.setattr(disk_alert, "read_shares", broken)
    dispatch._disk_alert_step([])  # returns: the tick goes on
    assert inbox(tmp_path) == []
    assert not (tmp_path / disk_alert.STATE_REL).exists()
    assert "disk check failed" in capsys.readouterr().err


def test_a_message_that_cannot_be_written_is_sent_at_the_next_tick(tmp_path):
    blocker = tmp_path / disk_alert.INBOX_REL
    blocker.parent.mkdir(parents=True)
    blocker.write_text("a file where the inbox folder should be")
    feed(tmp_path, fs("/mnt/ext", 86))
    blocker.unlink()
    feed(tmp_path, fs("/mnt/ext", 86))
    assert thresholds(tmp_path) == [85]


# ── dm-8 ───────────────────────────────────────────────────────────────

def test_dm8_a_dry_run_tick_sends_nothing_and_changes_no_state(tmp_path, monkeypatch):
    monkeypatch.setattr(disk_alert, "read_shares", lambda: [fs("/mnt/ext", 96)])
    dispatch._disk_alert_step(["--dry-run"])
    assert inbox(tmp_path) == []
    assert not (tmp_path / disk_alert.STATE_REL).exists()
    # The same reading on a live tick does send, so the flag is what held it.
    dispatch._disk_alert_step([])
    assert thresholds(tmp_path) == [95]
    assert (tmp_path / disk_alert.STATE_REL).exists()


def test_a_live_tick_logs_the_shares_it_read(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(disk_alert, "read_shares", lambda: [fs("/", 16), fs("/mnt/ext", 15)])
    dispatch._disk_alert_step([])
    assert "dispatch.disk-check: /=16% /mnt/ext=15% sent=0" in capsys.readouterr().out
    assert inbox(tmp_path) == []


# ── dm-9 ───────────────────────────────────────────────────────────────

def test_dm9_a_filesystem_of_a_left_out_type_is_not_read(tmp_path):
    mounts = tmp_path / "mounts"
    mounts.write_text(
        "proc /proc proc rw 0 0\n"
        "devtmpfs /dev devtmpfs rw 0 0\n"
        "tmpfs /run tmpfs rw 0 0\n"
        "/dev/vda1 / ext4 rw 0 0\n"
        "/dev/loop3 /snap/core/1 squashfs ro 0 0\n"
        "overlay /var/lib/docker/overlay2/x/merged overlay rw 0 0\n"
        "/dev/vda16 /boot ext4 rw 0 0\n"
        "/dev/vda15 /boot/efi vfat rw 0 0\n"
        "/dev/sda /mnt/ext ext4 rw 0 0\n"
    )
    asked: list[str] = []

    def statvfs(path):
        asked.append(path)
        return _statvfs(1000, 40, 1000, 900)  # 96% of bytes used everywhere

    readings = disk_alert.read_shares(str(mounts), statvfs)
    assert [r.mount for r in readings] == ["/", "/mnt/ext"]
    assert set(asked) == {"/", "/mnt/ext"}


# ── dm-10 (rule M6) ────────────────────────────────────────────────────

def test_dm10_a_reading_that_passes_both_thresholds_gives_one_message(tmp_path):
    feed(tmp_path, fs("/mnt/ext", 86))
    feed(tmp_path, fs("/mnt/ext", 96))
    assert thresholds(tmp_path) == [85, 95]
    feed(tmp_path, fs("/mnt/ext", 79))
    assert thresholds(tmp_path) == [85, 95]
    feed(tmp_path, fs("/mnt/ext", 96))
    assert thresholds(tmp_path) == [85, 95, 95]  # one, naming 95; none for 85
    feed(tmp_path, fs("/mnt/ext", 82))
    feed(tmp_path, fs("/mnt/ext", 86))
    assert thresholds(tmp_path) == [85, 95, 95]  # 85 counts as sent at the 96 reading
    feed(tmp_path, fs("/mnt/ext", 79))
    feed(tmp_path, fs("/mnt/ext", 86))
    assert thresholds(tmp_path) == [85, 85, 95, 95]


# ── dm-11 (rule M7) ────────────────────────────────────────────────────

def test_dm11_a_filesystem_with_no_inode_count_is_read_by_its_bytes(tmp_path):
    mounts = tmp_path / "mounts"
    mounts.write_text("/dev/sdb1 /mnt/usb vfat rw 0 0\n/dev/sda /mnt/ext ext4 rw 0 0\n")

    def statvfs(path):
        if path == "/mnt/usb":  # 86% of bytes used, a total of 0 inodes
            return _statvfs(1000, 140, 0, 0)
        return _statvfs(1000, 140, 1000, 900)  # 86% of bytes, 10% of inodes

    read = lambda: disk_alert.read_shares(str(mounts), statvfs)  # noqa: E731
    usb = next(r for r in read() if r.mount == "/mnt/usb")
    assert (usb.bytes_pct, usb.inodes_pct, usb.share) == (86, None, 86)

    disk_alert.run(tmp_path, read=read, now=AT)  # raises nothing
    by_mount = {parsed(p)[0]["subject"].split()[1]: parsed(p) for p in inbox(tmp_path)}
    assert sorted(by_mount) == ["/mnt/ext", "/mnt/usb"]
    front, body = by_mount["/mnt/usb"]
    assert "does not report an inode count" in body
    assert "Inodes used" not in body and "inodes free" not in body
    assert "reports no inode count" in front["summary"]
    assert "Inodes used: 10% (900 inodes free)" in by_mount["/mnt/ext"][1]


# ── the message and the state file ─────────────────────────────────────

def test_the_message_is_a_report_with_a_summary_for_the_originator(tmp_path):
    feed(tmp_path, fs("/mnt/ext", 86))
    front, body = parsed(inbox(tmp_path)[0])
    assert front["to"] == "originator" and front["kind"] == "report"
    assert front["subject"] == "Disk: /mnt/ext is 86% used (70,000 MB free)"
    assert front["summary"].startswith("/mnt/ext has passed 85% used")
    assert len(front["summary"]) <= 500
    assert "only after it has read the filesystem under 80% used" in body
    assert "one more message if `/mnt/ext` passes 95% used" in body


def test_the_state_file_holds_the_last_reading_of_each_filesystem(tmp_path):
    import json

    feed(tmp_path, fs("/", 16), fs("/mnt/ext", 86))
    state = json.loads((tmp_path / disk_alert.STATE_REL).read_text())
    assert state["checked_at"] == "2026-12-17T23:40:00Z"
    assert state["filesystems"]["/"]["alerted"] == []
    assert state["filesystems"]["/mnt/ext"]["alerted"] == [85]
    assert state["filesystems"]["/mnt/ext"]["bytes_pct"] == 86


def test_the_real_filesystems_of_this_machine_can_be_read():
    readings = disk_alert.read_shares()
    assert readings, "no real filesystem found in /proc/mounts"
    for r in readings:
        assert 0 <= r.bytes_pct <= 100 and 0 <= r.inodes_pct <= 100
        st = os.statvfs(r.mount)
        assert abs(r.free_mb - st.f_bavail * st.f_frsize // MB) < 2048
