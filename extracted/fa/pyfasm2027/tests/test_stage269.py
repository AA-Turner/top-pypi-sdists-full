"""Stage 269 tests: PyQt6/PySide6 QtMultimedia state-machine facade, QRunnable/QThreadPool,
QKeyEvent, URLResponse.read(size), UTF-8 sum(ord), file iteration, hash(), urlencode(Any),
JsonValue for-loop/or-unwrap, Optional[dict] narrowing, and Qt6 loop-captured connect unrolling.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError, UnsupportedFeatureError

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


def _build_and_run(
    tmp_path: Path,
    name: str,
    src: str,
    *,
    compat: bool = True,
) -> subprocess.CompletedProcess[str]:
    entry = tmp_path / f"{name}.py"
    exe = tmp_path / f"{name}.exe"
    entry.write_text(src, encoding="utf-8")
    res = build_file(
        entry,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=compat,
    )
    return subprocess.run(
        [str(res.assemble_result.output_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage269_qt_multimedia_and_urllib_strict_win64(tmp_path: Path) -> None:
    src = """
from urllib.request import URLResponse
from PyQt6.QtCore import QRunnable, QThreadPool, QUrl, Qt
from PyQt6.QtGui import QIcon, QImage, QKeyEvent, QPixmap
from PyQt6.QtMultimedia import QAudioOutput, QMediaMetaData, QMediaPlayer
from PyQt6.QtWidgets import QComboBox, QSystemTrayIcon, QVBoxLayout, QWidget


class Job(QRunnable):
    def __init__(self) -> None:
        super().__init__()
        self.ran = False

    def run(self) -> None:
        self.ran = True


def main() -> None:
    resp = URLResponse(200, b"abcdef", "https://example.com")
    c1 = resp.read(2)
    c2 = resp.read(3)
    c3 = resp.read(5)
    c4 = resp.read(5)
    print(c1.decode("utf-8"), c2.decode("utf-8"), c3.decode("utf-8"), len(c4))

    ao = QAudioOutput()
    ao.setVolume(0.5)
    mp = QMediaPlayer()
    mp.setAudioOutput(ao)
    mp.setSource(QUrl("https://example.com/live.mp3"))
    mp.play()
    md = mp.metaData()
    md.insert(QMediaMetaData.Title, "Song")
    print(mp.playbackState(), mp.mediaStatus(), md.stringValue(QMediaMetaData.Title))
    mp.pause()
    print(mp.playbackState())
    mp.stop()
    print(mp.playbackState())

    j = Job()
    QThreadPool.globalInstance().start(j)
    ev = QKeyEvent(6, Qt.Key_Space, Qt.ControlModifier, " ")
    print(j.ran, ev.key(), QSystemTrayIcon.isSystemTrayAvailable())

    cb = QComboBox()
    cb.addItem("HD", "256")
    print(cb.currentData())

    w = QWidget()
    lay = QVBoxLayout(w)
    lay.addWidget(cb)
    it = lay.takeAt(0)
    print(it is not None, lay.count())

    pm = QPixmap(8, 8)
    ic = QIcon.from_pixmap(pm)
    print(ic.pixmap(4, 4).width(), QImage().loadFromData(b"nope"))


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s269_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "ab cde f 0",
        "1 5 Song",
        "2",
        "0",
        "True 32 False",
        "256",
        "True 0",
        "4 False",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage269_compat_main27_patterns_win64(tmp_path: Path) -> None:
    m3u = tmp_path / "list.m3u"
    m3u.write_text("#EXTM3U\n#EXTINF:-1,Test\nhttps://example.com/a\n", encoding="utf-8")
    src = f"""
import json
import sys
import urllib.parse
from typing import Any, Dict, Optional

try:
    from PyQt6.QtCore import Qt, pyqtSignal, pyqtSlot
    from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPixmap
    from PyQt6.QtMultimedia import QMediaPlayer
    from PyQt6.QtWidgets import (
        QApplication,
        QMainWindow,
        QMenu,
        QPushButton,
        QSlider,
        QSystemTrayIcon,
        QVBoxLayout,
        QWidget,
    )
except ImportError:
    sys.exit(1)

ITEMS = [("a", "A"), ("b", "B")]


class App(QMainWindow):
    sig = pyqtSignal(dict)

    def __init__(self) -> None:
        super().__init__()
        self.cur: Optional[Dict[str, Any]] = {{"url": "https://x"}}
        self.last = ""
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.valueChanged.connect(self.slider.setValue)
        self.mp = QMediaPlayer()
        self.mp.errorOccurred.connect(self._on_err)
        for key, lbl in [("k1", "L1"), ("k2", "L2")]:
            b = QPushButton(lbl)
            b.clicked.connect(lambda checked=False, k=key: self._pick(k))
        for i in range(0, len(ITEMS), 2):
            for k, lbl in ITEMS[i : i + 2]:
                b2 = QPushButton(lbl)
                b2.clicked.connect(lambda checked=False, t=k: self._pick(t))
        self.sig.emit({{"x": 1}})
        _m = QMenu(self)
        _pt = b.mapToGlobal(b.rect().bottomLeft())
        _ = _pt

    @pyqtSlot(str)
    def _pick(self, val: str) -> None:
        self.last = val

    def _on_err(self, error, msg: str) -> None:
        self.last = msg

    def _on_state(self, st: QMediaPlayer.PlaybackState) -> None:
        self.last = str(st)

    def _on_tray(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        self.last = str(reason)

    def _use_cur(self) -> str:
        if not self.cur:
            return ""
        return str(self.cur.get("url", ""))

    def paintEvent(self, event) -> None:
        pm = QPixmap(8, 8)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        g = QLinearGradient(0.0, 0.0, 8.0, 8.0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "WF")
        p.end()


def main() -> None:
    app = App()
    app._dispatch_cb(1, "42")
    app._dispatch_cb(2, "net")
    print(app.last)
    app._dispatch_cb(3, "")
    app._dispatch_cb(6, "")
    print(app.slider.value(), app.last, app._use_cur())
    print(sum(ord(c) for c in "Европа Плюс 106.2 FM"))
    print(hash("radio") == hash("radio"), hash("radio") != hash("other"))
    lines: list[str] = []
    with open({str(m3u)!r}, "r", encoding="utf-8") as fh:
        for ln in fh:
            lines.append(ln.strip())
    print(len(lines), lines[2])
    parsed = json.loads('[{{"u": "https://r", "n": ""}}, {{"n": "ok"}}]')
    urls: list[str] = []
    for it in parsed:
        urls.append((it.get("u") or it.get("n") or "").strip())
    print(",".join(urls))
    params: Dict[str, Any] = {{"limit": 10, "tag": "jazz"}}
    print(urllib.parse.urlencode(params))


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s269_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "net",
        "42 b https://x",
        "11271",
        "True True",
        "3 https://example.com/a",
        "https://r,ok",
        "limit=10&tag=jazz",
    ]


def test_stage269_strict_rejects_and_linux64_cross() -> None:
    with pytest.raises(CompileTypeError, match="Unknown function 'hash'"):
        compile_to_asm(
            "def main() -> None:\n    print(hash('a'))\n",
            target="win64",
            sdk_path=SDK_DIR,
        )

    with pytest.raises(UnsupportedFeatureError, match="for-loop iteration"):
        compile_to_asm(
            "import json\n"
            "def main() -> None:\n"
            "    d = json.loads('[1]')\n"
            "    for x in d:\n"
            "        print(x.as_int())\n",
            target="win64",
            sdk_path=SDK_DIR,
        )

    lin_src = (
        "from urllib.request import URLResponse\n"
        "from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer\n"
        "def main() -> None:\n"
        "    r = URLResponse(200, b'xyz', 'https://e')\n"
        "    mp = QMediaPlayer()\n"
        "    mp.setAudioOutput(QAudioOutput())\n"
        "    print(len(r.read(2)), sum(ord(c) for c in 'Привет'))\n"
    )
    _ir, res = compile_to_asm(lin_src, target="linux64", sdk_path=SDK_DIR, compat=True)
    assert "format ELF64" in res.asm
    assert "_pyfasm_sum_ord" in res.asm
