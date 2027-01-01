"""Stage 268 tests: Qt6/PySide6/PyQt6 photo editor lowering & stdlib coverage
(main41.py Image Studio & main42.py Image Studio Pro).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file, compile_to_asm
from pyfasmc.errors import CompileTypeError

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
def test_stage268_pil_pathlib_qt_strict_win64(tmp_path: Path) -> None:
    folder = tmp_path / "pics"
    folder.mkdir()
    (folder / "a.png").write_bytes(b"1")
    (folder / "b.jpg").write_bytes(b"2")
    src = f"""
from pathlib import Path
from PIL import Image
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QWidget,
)


def main() -> None:
    img = Image.new("RGBA", (4, 2), (20, 40, 60, 255))
    img.putpixel_packed(0, 0, (255 << 24) | (100 << 16) | (150 << 8) | 200)
    r_ch = img.getchannel("R")
    hist = img.histogram()
    rot = img.rotate(90, expand=True)
    crp = img.crop((0, 0, 2, 1))
    raw = crp.tobytes("raw", "RGBA")
    print(r_ch.getpixel_packed(0, 0) & 255, len(hist), hist[100], rot.width, rot.height, len(raw))

    names = sorted(p.name() for p in Path({str(folder)!r}).iterdir())
    print(",".join(names))

    app = QApplication()
    app.setStyleSheet("QWidget {{ color: #fff; }}")
    w = QWidget()
    w.setObjectName("CanvasHost")
    w.setMinimumHeight(130)
    w.setMaximumWidth(800)
    v = QGraphicsView(parent=w)
    sc = QGraphicsScene(v)
    v.setScene(sc)
    rc = QRectF.from_points(QPointF(10.0, 20.0), QPointF(30.0, 50.0))
    ri = QGraphicsRectItem.from_rect(rc.intersected(QRectF(0.0, 0.0, 25.0, 40.0)))
    ri.setPen(QPen(QColor.from_hex("#4f8cff"), 1.5, Qt.DashLine))
    sc.addItem(ri)
    sc.setSceneRectF(rc)
    qi = QImage.from_bytes(raw, 2, 1, 8, QImage.Format_RGBA8888).copy()
    px = QPixmap.fromImage(qi)
    sc.removeItem(ri)
    print(
        w.objectName(),
        int(ri.rect().width()),
        int(ri.rect().height()),
        px.width(),
        len(sc.items()),
    )


if __name__ == "__main__":
    main()
"""
    proc = _build_and_run(tmp_path, "s268_strict", src, compat=False)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "100 768 1 2 4 8",
        "a.png,b.jpg",
        "CanvasHost 15 20 2 0",
    ]


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage268_compat_qt_lowering_win64(tmp_path: Path) -> None:
    src = """
import sys
from PIL import Image
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QColor, QPainter, QPainterPath, QPen, QBrush
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsView,
    QMainWindow,
    QPushButton,
    QSlider,
    QToolBar,
    QVBoxLayout,
    QWidget,
)


class Canvas(QGraphicsView):
    zoom_changed = Signal(float)
    crop_ready = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene_obj = QGraphicsScene(self)
        self.setScene(self.scene_obj)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.zoom_changed.emit(1.25)

    def wheelEvent(self, event):
        _d = event.angleDelta().y()


class Proc:
    def __init__(self):
        self.base_image: Image.Image | None = Image.new("RGB", (2, 1), (100, 120, 140))

    def push_history(self):
        pass

    def apply_transform(self, func):
        if self.base_image is None:
            return
        self.push_history()
        self.base_image = func(self.base_image)


class AppWin(QMainWindow):
    def __init__(self):
        super().__init__()
        self.proc = Proc()
        self.canvas = Canvas()
        self.hist_r: list[float] = []
        self.hist_g: list[float] = []
        self.hist_b: list[float] = []
        self.hist_r, self.hist_g, self.hist_b = [], [], []
        self.last_k = ""
        self.last_v = -1
        self.last_ready = False
        self.canvas.crop_ready.connect(self._on_crop_ready)

        central = QWidget()
        lay = QVBoxLayout(central)
        tb = QToolBar("T")
        self._add_action(tb, "Left", Qt.Key.Key_Left, self._on_btn)
        self._add_slider(lay, "brightness", 0, 100, 50)
        lay.addWidget(self._make_button("Flip", self._on_btn))
        self.setCentralWidget(central)

    def _make_button(self, text: str, callback) -> QPushButton:
        btn = QPushButton(text)
        btn.clicked.connect(callback)
        return btn

    def _add_action(self, toolbar: QToolBar, text: str, shortcut, callback):
        action = QAction(text, self)
        action.setShortcut(shortcut)
        action.triggered.connect(callback)
        toolbar.addAction(action)

    def _add_slider(self, layout: QVBoxLayout, key: str, min_v: int, max_v: int, default_v: int):
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(min_v, max_v)
        s.setValue(default_v)
        s.valueChanged.connect(lambda v, k=key: self._on_slider(k, v))
        layout.addWidget(s)

    def _on_slider(self, key: str, value: int):
        self.last_k = key
        self.last_v = value

    def _on_crop_ready(self, ready: bool):
        self.last_ready = ready

    def _on_btn(self):
        self.proc.apply_transform(lambda img: img.transpose(Image.Transpose.FLIP_LEFT_RIGHT))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("#4f8cff"), 1.5))
        path = QPainterPath()
        path.moveTo(0.0, 0.0)
        path.lineTo(1.0, 1.0)
        p.fillPath(path, QBrush(QColor(1, 2, 3, 40)))
        p.drawPath(path)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyleSheet("QMainWindow { background: #111; }")
    win = AppWin()
    win._dispatch_cb(1, "true")
    win._dispatch_cb(3, "77")
    win._dispatch_cb(4, "")
    rgb = Image.new("RGB", (2, 1), (100, 120, 140))
    r, g, b = rgb.split()
    r = r.point(lambda i: max(0, min(255, int(i + 20.0))))
    out = Image.merge("RGB", (r, g, b))
    print(win.last_ready, win.last_k, win.last_v, out.getpixel_packed(0, 0) >> 16 & 255)
    print(app.main_widget is None)
    win.show()
    print(app.main_widget is win)
"""
    proc = _build_and_run(tmp_path, "s268_compat", src, compat=True)
    assert proc.returncode == 0, proc.stderr + proc.stdout
    assert proc.stdout.strip().splitlines() == [
        "True brightness 77 120",
        "True",
        "True",
    ]


def test_stage268_strict_rejects_untyped_tuple_empty_lists() -> None:
    src = """
class Box:
    def __init__(self) -> None:
        self.a: list[int] = []
        self.b: list[int] = []

    def reset(self) -> None:
        self.a, self.b = [], []


def main() -> None:
    b = Box()
    b.reset()
"""
    with pytest.raises(CompileTypeError, match="Cannot infer element type of empty list"):
        compile_to_asm(src, target="win64", sdk_path=SDK_DIR, compat=False)


def test_stage268_linux64_cross_compile() -> None:
    src = """
from pathlib import Path
from PIL import Image


def main() -> None:
    img = Image.new("RGBA", (2, 2), (10, 20, 30, 255))
    r = img.getchannel("R")
    h = img.histogram()
    c = img.crop((0, 0, 1, 1)).rotate(90, expand=True)
    print(r.width, len(h), len(c.tobytes("raw", "RGBA")), Path(".").is_dir())
"""
    _ir, res = compile_to_asm(src, target="linux64", sdk_path=SDK_DIR, compat=False)
    assert "format ELF64" in res.asm
