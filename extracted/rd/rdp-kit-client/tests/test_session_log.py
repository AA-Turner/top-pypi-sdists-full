"""Each session's log is also kept in a file, so it can be read without the window."""

import time

from rdp_kit_client.sessionlog import SessionLogs, safe_name


class FakeSession:
    def __init__(self, label):
        self.label = label


def clock_at(seconds):
    return lambda: time.localtime(seconds)


def test_each_session_gets_its_own_file_with_times(tmp_path):
    logs = SessionLogs(tmp_path / "logs", clock=clock_at(1_765_000_000))
    a, b = FakeSession("home pc"), FakeSession("work")
    logs.write(a, "AV1 4:4:4 decoder: dav1d (software)")
    logs.write(b, "connected")
    logs.write(a, "live: AV1 4:4:4 8-bit: libaom (software) → dav1d (software)\nsecond line")
    logs.write(None, "the window started")
    files = sorted(p.name for p in (tmp_path / "logs").glob("*.log"))
    assert len(files) == 3
    a_text = logs.path_for(a).read_text(encoding="utf-8")
    assert "dav1d (software)" in a_text and "→ dav1d" in a_text and "second line" in a_text
    assert "connected" not in a_text
    stamp = time.strftime("%H:%M:%S", time.localtime(1_765_000_000))
    assert all(line.startswith(stamp + " ") for line in a_text.splitlines())
    assert logs.path_for(a).name.startswith("home_pc-")
    assert logs.path_for(None).name.startswith("client-")


def test_two_sessions_with_one_label_in_one_second_do_not_share_a_file(tmp_path):
    logs = SessionLogs(tmp_path, clock=clock_at(1_765_000_000))
    a, b = FakeSession("x"), FakeSession("x")
    logs.write(a, "a")
    logs.write(b, "b")
    assert logs.path_for(a) != logs.path_for(b)
    assert logs.path_for(b).read_text(encoding="utf-8").endswith(" b\n")


def test_only_the_newest_files_stay(tmp_path):
    for n in range(5):
        old = tmp_path / f"old{n}.log"
        old.write_text("x", encoding="utf-8")
        t = 1_000_000 + n
        import os
        os.utime(old, (t, t))
    logs = SessionLogs(tmp_path, keep=3)
    s = FakeSession("new")
    logs.write(s, "hello")
    left = {p.name for p in tmp_path.glob("*.log")}
    assert logs.path_for(s).name in left
    assert left >= {"old4.log", "old3.log"} and "old0.log" not in left and len(left) == 3


def test_a_folder_that_cannot_be_written_stops_the_files_not_the_window(tmp_path):
    blocker = tmp_path / "logs"
    blocker.write_text("a file where the folder should be", encoding="utf-8")
    logs = SessionLogs(blocker)
    logs.write(FakeSession("s"), "line")  # no exception
    assert logs.failed
    logs.write(FakeSession("s"), "line")


def test_labels_become_safe_file_names():
    assert safe_name("my pc: 10.0.0.1/3388") == "my_pc_10.0.0.1_3388"
    assert safe_name("..") == "session"
    assert len(safe_name("x" * 200)) == 60


def test_a_file_stops_at_its_size_cap_and_says_so(tmp_path):
    logs = SessionLogs(tmp_path, max_bytes=100)
    s = FakeSession("big")
    for n in range(20):
        logs.write(s, f"line {n} " + "x" * 20)
    text = logs.path_for(s).read_text(encoding="utf-8")
    assert "later lines are only in the window" in text
    assert text.count("later lines") == 1 and len(text) < 300


def test_the_logs_folder_is_the_platforms_own(monkeypatch, tmp_path):
    from rdp_kit_client import sessionlog
    monkeypatch.setattr(sessionlog.sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "L"))
    assert sessionlog.logs_dir() == tmp_path / "L" / "rdp-kit-client" / "logs"
    monkeypatch.setattr(sessionlog.sys, "platform", "linux")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "S"))
    assert sessionlog.logs_dir() == tmp_path / "S" / "rdp-kit-client" / "logs"
    monkeypatch.setattr(sessionlog.sys, "platform", "darwin")
    monkeypatch.setattr(sessionlog.Path, "home", classmethod(lambda cls: tmp_path))
    assert sessionlog.logs_dir() == tmp_path / "Library" / "Logs" / "rdp-kit-client"
