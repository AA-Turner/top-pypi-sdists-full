"""Stage 282 tests: GUI clipping, HiDPI QPainter/QIcon rendering, Qt6 layout
(`QFrame`/`QGraphicsView`/`QVideoWidget`, `QScrollArea`, `QSplitter`,
`QTableWidget`, pure `_measure_layout_wh`), and `customtkinter` `_layout_pack`
proportional overflow splitting.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from pyfasmc.compiler import build_file

ROOT = Path(__file__).resolve().parents[1]
SDK_DIR = ROOT / "sdk"
HAS_WIN64_FASM = os.name == "nt" and (SDK_DIR / "bin" / "fasm.exe").is_file()


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage282_surface_clip_and_hidpi_painter_win64(tmp_path: Path) -> None:
    src = """
from pygame._core import Surface, Rect
from _qt6_core import (
    QColor,
    QBrush,
    QPen,
    QPixmap,
    QPainter,
    QPainterPath,
    QIcon,
    QPushButton,
    _push_clip,
    _pop_clip,
    _get_icon_surface,
)


def main() -> int:
    s: Surface = Surface(64, 64)
    s.fill(0, 0, 0)
    had, prev = _push_clip(s, 10, 10, 20, 20)
    # Clipped unrounded filled rect
    s.rect(0, 0, 64, 64, 255, 0, 0)
    # Clipped rounded rect crossing edge (temp Surface + blit + free)
    s.rect_ex(5, 5, 40, 40, 0, 255, 0, 255, 0, 6)
    # Completely rejected rect outside clip
    s.rect_ex(40, 40, 10, 10, 0, 0, 255, 255, 0, 0)
    _pop_clip(s, had, prev)
    r_in, g_in, b_in = s.get_at(20, 20)
    r_out, g_out, b_out = s.get_at(2, 2)
    r_far, g_far, b_far = s.get_at(45, 45)
    print("CLIP_IN", r_in, g_in, b_in)
    print("CLIP_OUT", r_out, g_out, b_out)
    print("CLIP_FAR", r_far, g_far, b_far)

    # Nested clip intersection
    h1, p1 = _push_clip(s, 10, 10, 30, 30)
    h2, p2 = _push_clip(s, 25, 25, 30, 30)
    cr: Rect = s.get_clip()
    print("NEST_CLIP", cr.x, cr.y, cr.w, cr.h)
    _pop_clip(s, h2, p2)
    _pop_clip(s, h1, p1)
    print("CLIP_RESTORED", 1 if not s._has_clip else 0)

    # HiDPI 2x QPixmap + QPainter.scale + filled-only drawPath
    pm: QPixmap = QPixmap(48, 48)
    pm.setDevicePixelRatio(2.0)
    pm.fillStyle(0)
    p: QPainter = QPainter(pm)
    p.setBrushObj(QBrush(QColor(255, 255, 255, 255)))
    p.setPenStyle(0)
    p.scale(1.0, 1.0)
    path: QPainterPath = QPainterPath()
    path.moveTo(4.0, 4.0)
    path.lineTo(20.0, 12.0)
    path.lineTo(4.0, 20.0)
    path.closeSubpath()
    p.drawPath(path)
    p.end()

    # Center of triangle in 2x coordinates is around (20, 24)
    pr, pg, pb, pa = pm.surf.get_at_rgba(20, 24) if pm.surf is not None else (0, 0, 0, 0)
    # Far corner (44, 44) must stay transparent
    fr, fg, fb, fa = pm.surf.get_at_rgba(44, 44) if pm.surf is not None else (0, 0, 0, 0)
    print("HIDPI_FILL", pr, pg, pb, pa)
    print("HIDPI_EMPTY", fr, fg, fb, fa)

    # QIcon downscale cache matches logical 24x24 size
    ic: QIcon = QIcon.from_pixmap(pm)
    ds = _get_icon_surface(ic, pm)
    dw: int = ds.width if ds is not None else 0
    dh: int = ds.height if ds is not None else 0
    print("ICON_SCALED", dw, dh)
    dr, dg, db, da = ds.get_at_rgba(10, 12) if ds is not None else (0, 0, 0, 0)
    print("ICON_PX", dr, dg, db, da)

    btn: QPushButton = QPushButton("")
    btn.setIcon(ic)
    print("BTN_ICON_NULL", 1 if btn.icon_obj is None or btn.icon_obj.isNull() else 0)

    # Stroked-only drawPath + thick line
    pm2: QPixmap = QPixmap(32, 32)
    pm2.fillStyle(0)
    painter2: QPainter = QPainter(pm2)
    pen: QPen = QPen(QColor(255, 0, 0, 255), 2.0)
    painter2.setPenObj(pen)
    painter2.setBrushStyle(0)
    painter2.drawLine(2, 16, 30, 16)
    painter2.end()
    lr1, _lg1, _lb1 = pm2.surf.get_at(16, 16) if pm2.surf is not None else (0, 0, 0)
    lr2, _lg2, _lb2 = pm2.surf.get_at(16, 17) if pm2.surf is not None else (0, 0, 0)
    print("THICK_LINE", lr1, lr2)
    return 0


main()
"""
    script = tmp_path / "s282_paint.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s282_paint.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15, check=False)
    assert proc.returncode == 0, proc.stderr
    lines = dict(
        (ln.split(" ", 1)[0], ln.split(" ", 1)[1]) for ln in proc.stdout.strip().splitlines()
    )
    assert lines["CLIP_IN"] == "0 255 0"
    assert lines["CLIP_OUT"] == "0 0 0"
    assert lines["CLIP_FAR"] == "0 0 0"
    assert lines["NEST_CLIP"] == "25 25 15 15"
    assert lines["CLIP_RESTORED"] == "1"
    assert lines["HIDPI_FILL"] == "255 255 255 255"
    assert lines["HIDPI_EMPTY"] == "0 0 0 0"
    assert lines["ICON_SCALED"] == "24 24"
    assert lines["ICON_PX"] == "255 255 255 255"
    assert lines["BTN_ICON_NULL"] == "0"
    assert lines["THICK_LINE"] == "255 255"


@pytest.mark.skipif(not HAS_WIN64_FASM, reason="Win64 FASM not available")
def test_stage282_qt6_layout_and_ctk_overflow_win64(tmp_path: Path) -> None:
    src = """
import customtkinter as ctk
from _qt6_core import (
    QFrame,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QVBoxLayout,
    QVideoWidget,
    QWidget,
    Qt,
    _is_expanding_kind,
    _layout_widget,
    _measure_layout_wh,
    _measure_widget,
)


def main() -> int:
    # 1. Expanding kinds include graphicsview and videowidget
    print("EXP_GV", 1 if _is_expanding_kind("graphicsview") else 0)
    print("EXP_VW", 1 if _is_expanding_kind("videowidget") else 0)

    # 2. Image Studio pattern: QGraphicsView + QFrame side panel in QHBoxLayout
    root: QWidget = QWidget()
    root.abs_x = 0
    root.abs_y = 0
    root.abs_w = 1000
    root.abs_h = 600
    hlay: QHBoxLayout = QHBoxLayout(root)
    hlay.setContentsMargins(0, 0, 0, 0)
    hlay.setSpacing(0)
    gv: QGraphicsView = QGraphicsView()
    hlay.addWidget(gv, 1)
    side: QFrame = QFrame()
    side.setFixedWidth(290)
    svlay: QVBoxLayout = QVBoxLayout(side)
    sa: QScrollArea = QScrollArea()
    inner: QWidget = QWidget()
    ilay: QVBoxLayout = QVBoxLayout(inner)
    ilay.setContentsMargins(0, 0, 0, 0)
    ilay.setSpacing(10)
    i: int = 0
    while i < 12:
        card: QFrame = QFrame()
        card.setFixedHeight(74)
        ilay.addWidget(card)
        i += 1
    sa.setWidget(inner)
    svlay.addWidget(sa)
    hlay.addWidget(side)
    _measure_widget(root)
    _layout_widget(root)
    print("GV_WH", gv.abs_w, gv.abs_h)
    print("SIDE_WH", side.abs_w, side.abs_h)
    # 12 * 74 + 11 * 10 = 998 -> scroll inner must NOT crush to sa.abs_h
    print("SCROLL_INNER_GT", 1 if inner.abs_h > sa.abs_h and inner.abs_h >= 990 else 0)
    first_card = ilay.items[0].widget
    print("CARD_H", first_card.abs_h if first_card is not None else 0)

    # 3. Fixed-height QFrame inside QHBoxLayout must keep fixed_h
    bar: QWidget = QWidget()
    bar.abs_x = 0
    bar.abs_y = 0
    bar.abs_w = 400
    bar.abs_h = 200
    blay: QHBoxLayout = QHBoxLayout(bar)
    blay.setContentsMargins(0, 0, 0, 0)
    pill: QFrame = QFrame()
    pill.setFixedHeight(40)
    blay.addWidget(pill, 1)
    _measure_widget(bar)
    _layout_widget(bar)
    print("FIXED_H_FRAME", pill.abs_h)

    # 4. Pure _measure_layout_wh must not mutate owner meas_w/meas_h
    ow: QWidget = QWidget()
    ow.meas_w = 123
    ow.meas_h = 45
    olay: QVBoxLayout = QVBoxLayout()
    olay.setContentsMargins(5, 5, 5, 5)
    olay.setSpacing(4)
    lbl: QLabel = QLabel("Hello")
    lbl.setFixedSize(80, 20)
    sub: QHBoxLayout = QHBoxLayout()
    sub.setContentsMargins(0, 0, 0, 0)
    sub_lbl: QLabel = QLabel("Sub")
    sub_lbl.setFixedSize(60, 25)
    sub.addWidget(sub_lbl)
    olay.addWidget(lbl)
    olay.addLayout(sub)
    _measure_widget(lbl)
    _measure_widget(sub_lbl)
    mw, mh = _measure_layout_wh(olay)
    print("PURE_MEAS", ow.meas_w, ow.meas_h, mw, mh)

    # 5. QSplitter honors setStretchFactor
    sp: QSplitter = QSplitter(Qt.Horizontal)
    sp.abs_x = 0
    sp.abs_y = 0
    sp.abs_w = 404
    sp.abs_h = 100
    p1: QWidget = QWidget()
    p2: QWidget = QWidget()
    sp.addWidget(p1)
    sp.addWidget(p2)
    sp.setStretchFactor(0, 1)
    sp.setStretchFactor(1, 3)
    _layout_widget(sp)
    print("SPLIT_WS", p1.abs_w, p2.abs_w)

    # 6. QTableWidget stores column widths
    tb: QTableWidget = QTableWidget(2, 3)
    tb.setColumnWidth(0, 180)
    tb.setColumnWidth(2, 90)
    print("COL_WS", tb.col_widths.get(0, 0), tb.col_widths.get(2, 0))

    # 7. QVideoWidget is expanding
    vw: QVideoWidget = QVideoWidget()
    print("VW_KIND", vw.kind)

    # 8. CustomTkinter _layout_pack proportional split on overflowing expand siblings
    app: ctk.CTk = ctk.CTk()
    c1: ctk.CTkFrame = ctk.CTkFrame(app, width=500, height=100)
    c2: ctk.CTkFrame = ctk.CTkFrame(app, width=500, height=100)
    c1.pack_side = "left"
    c2.pack_side = "left"
    c1.pack_expand = True
    c2.pack_expand = True
    c1.pack_weight = 1
    c2.pack_weight = 1
    c1.pack_fill = "both"
    c2.pack_fill = "both"
    ctk._layout_pack([c1, c2], 0, 0, 600, 200)
    print("CTK_SPLIT", c1.abs_w, c2.abs_w)
    return 0


main()
"""
    script = tmp_path / "s282_layout.py"
    script.write_text(src, encoding="utf-8")
    exe = tmp_path / "s282_layout.exe"
    build_file(
        script,
        exe,
        target="win64",
        opt_level=2,
        sdk_path=SDK_DIR,
        cache_dir=tmp_path / "cache",
        use_cache=False,
        compat=True,
    )
    proc = subprocess.run([str(exe)], capture_output=True, text=True, timeout=15, check=False)
    assert proc.returncode == 0, proc.stderr
    lines = dict(
        (ln.split(" ", 1)[0], ln.split(" ", 1)[1]) for ln in proc.stdout.strip().splitlines()
    )
    assert lines["EXP_GV"] == "1"
    assert lines["EXP_VW"] == "1"
    assert lines["GV_WH"] == "710 600"
    assert lines["SIDE_WH"] == "290 600"
    assert lines["SCROLL_INNER_GT"] == "1"
    assert lines["CARD_H"] == "74"
    assert lines["FIXED_H_FRAME"] == "40"
    assert lines["PURE_MEAS"] == "123 45 90 59"
    assert lines["SPLIT_WS"] == "100 300"
    assert lines["COL_WS"] == "180 90"
    assert lines["VW_KIND"] == "videowidget"
    assert lines["CTK_SPLIT"] == "300 300"
