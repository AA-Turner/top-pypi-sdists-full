"""Pure-FASM `matplotlib.figure` vector plot engine rendering directly onto a Surface."""

from __future__ import annotations

import math

import numpy as np
from pygame import draw as pg_draw
from pygame._core import Font, Surface


def _hex_digit(ch: str) -> int:
    if ch == "0":
        return 0
    if ch == "1":
        return 1
    if ch == "2":
        return 2
    if ch == "3":
        return 3
    if ch == "4":
        return 4
    if ch == "5":
        return 5
    if ch == "6":
        return 6
    if ch == "7":
        return 7
    if ch == "8":
        return 8
    if ch == "9":
        return 9
    lc: str = ch.lower()
    if lc == "a":
        return 10
    if lc == "b":
        return 11
    if lc == "c":
        return 12
    if lc == "d":
        return 13
    if lc == "e":
        return 14
    if lc == "f":
        return 15
    return 0


def parse_hex_color(spec: str) -> tuple[int, int, int]:
    if len(spec) >= 7 and spec[0] == "#":
        r: int = _hex_digit(spec[1]) * 16 + _hex_digit(spec[2])
        g: int = _hex_digit(spec[3]) * 16 + _hex_digit(spec[4])
        b: int = _hex_digit(spec[5]) * 16 + _hex_digit(spec[6])
        return r, g, b
    if len(spec) == 4 and spec[0] == "#":
        r2: int = _hex_digit(spec[1]) * 17
        g2: int = _hex_digit(spec[2]) * 17
        b2: int = _hex_digit(spec[3]) * 17
        return r2, g2, b2
    return 255, 255, 255


def _nice_step(span: float, target_ticks: int) -> float:
    if span <= 0.0:
        return 1.0
    raw: float = span / float(target_ticks)
    e_val: int = math.floor(math.log10(raw))
    pw: float = 1.0
    ei: int = e_val
    while ei > 0:
        pw = pw * 10.0
        ei -= 1
    while ei < 0:
        pw = pw * 0.1
        ei += 1
    norm: float = raw / pw
    if norm <= 1.5:
        return 1.0 * pw
    if norm <= 3.5:
        return 2.0 * pw
    if norm <= 7.5:
        return 5.0 * pw
    return 10.0 * pw


def _fmt_tick(v: float) -> str:
    av: float = v if v >= 0.0 else -v
    if av < 1e-10:
        return "0"
    if av >= 1.0 and abs(v - int(v + (0.5 if v >= 0.0 else -0.5))) < 1e-6:
        return str(int(v + (0.5 if v >= 0.0 else -0.5)))
    if av >= 100.0:
        return f"{v:.0f}"
    if av >= 1.0:
        return f"{v:.1f}"
    return f"{v:.2f}"


class TextObj:
    text: str
    color: tuple[int, int, int]
    fontsize: int
    bold: bool

    def __init__(self, text: str = "", fontsize: int = 10, bold: bool = False) -> None:
        self.text = text
        self.color = (248, 250, 252)
        self.fontsize = fontsize
        self.bold = bold

    def set_color(self, color: str) -> None:
        self.color = parse_hex_color(color)

    def set_text(self, text: str) -> None:
        self.text = text


class AxisObj:
    label: TextObj

    def __init__(self) -> None:
        self.label = TextObj("", 11, True)


class Spine:
    visible: bool
    color: tuple[int, int, int]

    def __init__(self) -> None:
        self.visible = True
        self.color = (51, 65, 85)

    def set_visible(self, v: bool) -> None:
        self.visible = v

    def set_color(self, color: str) -> None:
        self.color = parse_hex_color(color)


class LegendFrame:
    facecolor: tuple[int, int, int]
    edgecolor: tuple[int, int, int]
    alpha: float

    def __init__(self) -> None:
        self.facecolor = (30, 41, 59)
        self.edgecolor = (51, 65, 85)
        self.alpha = 0.92

    def set_facecolor(self, color: str) -> None:
        self.facecolor = parse_hex_color(color)

    def set_edgecolor(self, color: str) -> None:
        self.edgecolor = parse_hex_color(color)

    def set_alpha(self, alpha: float) -> None:
        self.alpha = alpha


class Legend:
    frame: LegendFrame
    texts: list[TextObj]
    loc: str
    frameon: bool
    fontsize: float

    def __init__(
        self, loc: str = "upper right", frameon: bool = True, fontsize: float = 9.0
    ) -> None:
        self.frame = LegendFrame()
        self.texts = []
        self.loc = loc
        self.frameon = frameon
        self.fontsize = fontsize

    def get_frame(self) -> LegendFrame:
        return self.frame

    def get_texts(self) -> list[TextObj]:
        return self.texts


class Line2D:
    kind: str  # "curve", "hline", "vline", "markers"
    xs: list[float]
    ys: list[float]
    hline_y: float
    vline_x: float
    color: tuple[int, int, int]
    edge_color: tuple[int, int, int]
    linewidth: float
    linestyle: str
    marker: str
    markersize: float
    markeredgewidth: float
    alpha: float
    visible: bool
    zorder: int
    label: str

    def __init__(
        self,
        kind: str,
        linewidth: float = 1.5,
        linestyle: str = "-",
        marker: str = "",
        markersize: float = 6.0,
        markeredgewidth: float = 1.5,
        alpha: float = 1.0,
        visible: bool = True,
        zorder: int = 1,
        label: str = "",
    ) -> None:
        self.kind = kind
        self.xs = []
        self.ys = []
        self.hline_y = 0.0
        self.vline_x = 0.0
        self.color = (59, 130, 246)
        self.edge_color = (17, 24, 39)
        self.linewidth = linewidth
        self.linestyle = linestyle
        self.marker = marker
        self.markersize = markersize
        self.markeredgewidth = markeredgewidth
        self.alpha = alpha
        self.visible = visible
        self.zorder = zorder
        self.label = label

    def set_data_arr(self, xs: np.NdArray, ys: np.NdArray) -> None:
        self.xs = xs.tolist()
        self.ys = ys.tolist()

    def set_data_list(self, xs: list[float], ys: list[float]) -> None:
        self.xs = list(xs)
        self.ys = list(ys)

    def set_xdata(self, xs: list[float]) -> None:
        if xs:
            self.vline_x = xs[0]
        self.xs = list(xs)

    def set_color(self, color: str) -> None:
        self.color = parse_hex_color(color)

    def set_markeredgecolor(self, color: str) -> None:
        self.edge_color = parse_hex_color(color)

    def set_visible(self, v: bool) -> None:
        self.visible = v


class Annotation:
    text: str
    xy: tuple[float, float]
    offset_x: int
    offset_y: int
    ha: str
    va: str
    color: tuple[int, int, int]
    fontsize: float
    bold: bool
    visible: bool

    def __init__(
        self,
        text: str = "",
        xy: tuple[float, float] = (0.0, 0.0),
        xytext: tuple[int, int] = (0, 0),
        ha: str = "center",
        va: str = "bottom",
        fontsize: float = 9.0,
        bold: bool = True,
        visible: bool = False,
    ) -> None:
        self.text = text
        self.xy = xy
        self.offset_x = xytext[0]
        self.offset_y = xytext[1]
        self.ha = ha
        self.va = va
        self.color = (248, 250, 252)
        self.fontsize = fontsize
        self.bold = bold
        self.visible = visible

    def set_position(self, pos: tuple[int, int]) -> None:
        self.offset_x = pos[0]
        self.offset_y = pos[1]

    def set_ha(self, ha: str) -> None:
        self.ha = ha

    def set_va(self, va: str) -> None:
        self.va = va

    def set_verticalalignment(self, va: str) -> None:
        self.va = va

    def set_text(self, text: str) -> None:
        self.text = text

    def set_color(self, color: str) -> None:
        self.color = parse_hex_color(color)

    def set_visible(self, v: bool) -> None:
        self.visible = v


class Axes:
    facecolor: tuple[int, int, int]
    tick_color: tuple[int, int, int]
    grid_enabled: bool
    grid_color: tuple[int, int, int]
    grid_alpha: float
    xlim_lo: float
    xlim_hi: float
    ylim_lo: float
    ylim_hi: float
    xaxis: AxisObj
    yaxis: AxisObj
    title: TextObj
    spines: dict[str, Spine]
    lines: list[Line2D]
    annots: list[Annotation]
    leg: Legend

    def __init__(self) -> None:
        self.facecolor = (17, 24, 39)
        self.tick_color = (148, 163, 184)
        self.grid_enabled = True
        self.grid_color = (30, 41, 59)
        self.grid_alpha = 0.85
        self.xlim_lo = -5.0
        self.xlim_hi = 5.0
        self.ylim_lo = -5.0
        self.ylim_hi = 5.0
        self.xaxis = AxisObj()
        self.yaxis = AxisObj()
        self.title = TextObj("", 13, True)
        self.spines = {
            "top": Spine(),
            "right": Spine(),
            "left": Spine(),
            "bottom": Spine(),
        }
        self.lines = []
        self.annots = []
        self.leg = Legend()

    def set_facecolor(self, color: str) -> None:
        self.facecolor = parse_hex_color(color)

    def tick_params(
        self,
        colors: str = "#94A3B8",
        labelsize: int = 9,
        axis: str = "both",
        rotation: float = 0.0,
    ) -> None:
        _ls: int = labelsize
        _ax: str = axis
        _rot: float = rotation
        self.tick_color = parse_hex_color(colors)

    def grid(
        self,
        visible: bool = True,
        linestyle: str = "-",
        linewidth: float = 0.8,
        alpha: float = 0.85,
        color: str = "",
    ) -> None:
        _ls: str = linestyle
        _lw: float = linewidth
        self.grid_enabled = visible
        self.grid_alpha = alpha
        if len(color) > 0:
            self.grid_color = parse_hex_color(color)

    def axhline(self, y: float = 0.0, linewidth: float = 1.0, zorder: int = 1) -> Line2D:
        ln: Line2D = Line2D("hline", linewidth=linewidth, zorder=zorder)
        ln.hline_y = y
        self.lines.append(ln)
        return ln

    def axvline(
        self,
        x: float = 0.0,
        linewidth: float = 1.0,
        linestyle: str = "-",
        alpha: float = 1.0,
        visible: bool = True,
        zorder: int = 1,
        label: str = "",
    ) -> Line2D:
        ln: Line2D = Line2D(
            "vline",
            linewidth=linewidth,
            linestyle=linestyle,
            alpha=alpha,
            visible=visible,
            zorder=zorder,
            label=label,
        )
        ln.vline_x = x
        self.lines.append(ln)
        return ln

    def plot_arr(
        self,
        xs: np.NdArray,
        ys: np.NdArray,
        linewidth: float = 2.0,
        linestyle: str = "-",
        marker: str = "",
        markersize: float = 6.0,
        markeredgewidth: float = 1.5,
        zorder: int = 3,
        label: str = "",
    ) -> Line2D:
        ln: Line2D = Line2D(
            "curve" if len(marker) == 0 else "markers",
            linewidth=linewidth,
            linestyle=linestyle,
            marker=marker,
            markersize=markersize,
            markeredgewidth=markeredgewidth,
            zorder=zorder,
            label=label,
        )
        ln.set_data_arr(xs, ys)
        self.lines.append(ln)
        return ln

    def plot_list(
        self,
        xs: list[float],
        ys: list[float],
        linewidth: float = 2.0,
        linestyle: str = "none",
        marker: str = "o",
        markersize: float = 7.0,
        markeredgewidth: float = 1.5,
        zorder: int = 5,
        label: str = "",
    ) -> Line2D:
        ln: Line2D = Line2D(
            "markers" if len(marker) > 0 else "curve",
            linewidth=linewidth,
            linestyle=linestyle,
            marker=marker,
            markersize=markersize,
            markeredgewidth=markeredgewidth,
            zorder=zorder,
            label=label,
        )
        ln.set_data_list(xs, ys)
        self.lines.append(ln)
        return ln

    def annotate(
        self,
        text: str,
        xy: tuple[float, float] = (0.0, 0.0),
        xytext: tuple[int, int] = (0, 0),
        textcoords: str = "offset points",
        ha: str = "center",
        va: str = "bottom",
        fontsize: float = 9.0,
        fontweight: str = "bold",
        visible: bool = False,
        zorder: int = 7,
    ) -> Annotation:
        _tc: str = textcoords
        _zo: int = zorder
        an: Annotation = Annotation(
            text=text,
            xy=xy,
            xytext=xytext,
            ha=ha,
            va=va,
            fontsize=fontsize,
            bold=(fontweight == "bold"),
            visible=visible,
        )
        self.annots.append(an)
        return an

    def legend(
        self, loc: str = "upper right", frameon: bool = True, fontsize: float = 8.5
    ) -> Legend:
        self.leg = Legend(loc=loc, frameon=frameon, fontsize=fontsize)
        for ln in self.lines:
            if len(ln.label) > 0:
                self.leg.texts.append(TextObj(ln.label, 11, False))
        return self.leg

    def set_xlabel(self, text: str, fontsize: int = 10, fontweight: str = "bold") -> None:
        self.xaxis.label.text = text
        self.xaxis.label.fontsize = fontsize + 2
        self.xaxis.label.bold = fontweight == "bold"

    def set_ylabel(self, text: str, fontsize: int = 10, fontweight: str = "bold") -> None:
        self.yaxis.label.text = text
        self.yaxis.label.fontsize = fontsize + 2
        self.yaxis.label.bold = fontweight == "bold"

    def set_title(
        self,
        text: str,
        fontsize: int = 12,
        fontweight: str = "bold",
        pad: float = 0.0,
    ) -> None:
        _p: float = pad
        self.title.text = text
        self.title.fontsize = fontsize + 2
        self.title.bold = fontweight == "bold"

    def bar(
        self,
        x: list[float],
        height: list[float],
        width: float = 0.8,
        bottom: list[float] | None = None,
        label: str = "",
        color: str = "",
    ) -> Line2D:
        _w: float = width
        _b: list[float] | None = bottom
        ln: Line2D = Line2D("bar", label=label)
        ln.xs = list(x)
        ln.ys = list(height)
        if len(color) > 0:
            ln.color = parse_hex_color(color)
        self.lines.append(ln)
        return ln

    def barh(
        self,
        y: list[float],
        width: list[float],
        height: float = 0.8,
        label: str = "",
        color: str = "",
    ) -> Line2D:
        _h: float = height
        ln: Line2D = Line2D("barh", label=label)
        ln.xs = list(width)
        ln.ys = list(y)
        if len(color) > 0:
            ln.color = parse_hex_color(color)
        self.lines.append(ln)
        return ln

    def plot(
        self,
        xs: list[str],
        ys: list[float],
        marker: str = "",
        linewidth: float = 2.0,
        label: str = "",
        color: str = "",
    ) -> Line2D:
        ln: Line2D = Line2D("curve", linewidth=linewidth, marker=marker, label=label)
        idx_xs: list[float] = []
        i: int = 0
        while i < len(xs):
            idx_xs.append(float(i))
            i += 1
        ln.xs = idx_xs
        ln.ys = list(ys)
        if len(color) > 0:
            ln.color = parse_hex_color(color)
        self.lines.append(ln)
        return ln

    def fill_between(
        self,
        x: list[float],
        y: list[float],
        alpha: float = 0.4,
        color: str = "",
        label: str = "",
    ) -> Line2D:
        ln: Line2D = Line2D("fill", alpha=alpha, label=label)
        ln.xs = list(x)
        ln.ys = list(y)
        if len(color) > 0:
            ln.color = parse_hex_color(color)
        self.lines.append(ln)
        return ln

    def scatter(
        self,
        x: list[float],
        y: list[float],
        s: float = 50.0,
        label: str = "",
        color: str = "",
    ) -> Line2D:
        ln: Line2D = Line2D("markers", markersize=s, label=label)
        ln.xs = list(x)
        ln.ys = list(y)
        if len(color) > 0:
            ln.color = parse_hex_color(color)
        self.lines.append(ln)
        return ln

    def hist(
        self,
        x: list[float],
        bins: int = 10,
        color: str = "",
        edgecolor: str = "",
        alpha: float = 0.8,
    ) -> Line2D:
        _bn: int = bins
        _ec: str = edgecolor
        ln: Line2D = Line2D("hist", alpha=alpha)
        ln.ys = list(x)
        if len(color) > 0:
            ln.color = parse_hex_color(color)
        self.lines.append(ln)
        return ln

    def pie(
        self,
        x: list[float],
        labels: list[str] | None = None,
        autopct: str = "",
        colors: list[str] | None = None,
        startangle: float = 0.0,
        wedgeprops: dict[str, str] | None = None,
    ) -> None:
        _x: list[float] = x
        _lb: list[str] | None = labels
        _ap: str = autopct
        _cl: list[str] | None = colors
        _sa: float = startangle
        _wp: dict[str, str] | None = wedgeprops
        return

    def set_xticks(self, ticks: list[float]) -> None:
        _t: list[float] = ticks
        return

    def set_xticklabels(
        self,
        labels: list[str],
        rotation: float = 0.0,
        ha: str = "center",
    ) -> None:
        _lb: list[str] = labels
        _rt: float = rotation
        _ha: str = ha
        return

    def set_yticks(self, ticks: list[float]) -> None:
        _t: list[float] = ticks
        return

    def set_yticklabels(self, labels: list[str]) -> None:
        _lb: list[str] = labels
        return

    def set_xlim(self, lo: float, hi: float) -> None:
        self.xlim_lo = lo
        self.xlim_hi = hi if hi > lo else lo + 1.0

    def set_ylim(self, lo: float, hi: float) -> None:
        self.ylim_lo = lo
        self.ylim_hi = hi if hi > lo else lo + 1.0


class Figure:
    width_in: float
    height_in: float
    dpi: int
    facecolor: tuple[int, int, int]
    axes: Axes

    def __init__(
        self,
        figsize: tuple[float, float] = (6.4, 5.2),
        dpi: int = 100,
        layout: str = "constrained",
    ) -> None:
        _ly: str = layout
        self.width_in = figsize[0]
        self.height_in = figsize[1]
        self.dpi = dpi
        self.facecolor = (17, 24, 39)
        self.axes = Axes()

    def add_subplot(self, spec: int = 111) -> Axes:
        _sp: int = spec
        self.axes = Axes()
        return self.axes

    def set_facecolor(self, color: str) -> None:
        self.facecolor = parse_hex_color(color)

    def clear(self) -> None:
        self.axes.lines.clear()
        self.axes.annots.clear()

    def tight_layout(self) -> None:
        return

    def savefig(self, path: str, dpi: int = 100, bbox_inches: str = "") -> None:
        _p: str = path
        _d: int = dpi
        _b: str = bbox_inches
        return

    def render_to_surface(self, width: int, height: int) -> Surface:
        w: int = width if width > 80 else 80
        h: int = height if height > 80 else 80
        surf: Surface = Surface(w, h)
        surf.fill(self.facecolor[0], self.facecolor[1], self.facecolor[2])
        ax: Axes = self.axes

        pad_l: int = 62
        pad_r: int = 24
        pad_t: int = 38
        pad_b: int = 44
        pw: int = w - pad_l - pad_r
        ph: int = h - pad_t - pad_b
        if pw < 20 or ph < 20:
            return surf

        surf.rect(pad_l, pad_t, pw, ph, ax.facecolor[0], ax.facecolor[1], ax.facecolor[2])

        x0: float = ax.xlim_lo
        x1: float = ax.xlim_hi
        y0: float = ax.ylim_lo
        y1: float = ax.ylim_hi
        dx_s: float = x1 - x0
        dy_s: float = y1 - y0
        if dx_s <= 0.0:
            dx_s = 1.0
        if dy_s <= 0.0:
            dy_s = 1.0

        f_tick: Font = Font("Lucida Sans Unicode", 11, False)
        f_lbl: Font = Font("Lucida Sans Unicode", 13, True)
        f_title: Font = Font("Lucida Sans Unicode", 15, True)
        f_annot: Font = Font("Lucida Sans Unicode", 11, True)
        f_leg: Font = Font("Lucida Sans Unicode", 11, False)

        # Grid + ticks
        x_step: float = _nice_step(dx_s, 7)
        y_step: float = _nice_step(dy_s, 6)
        tx: float = math.ceil(x0 / x_step) * x_step
        while tx <= x1 + x_step * 0.001:
            px: int = pad_l + int((tx - x0) / dx_s * pw)
            if pad_l <= px <= pad_l + pw:
                if ax.grid_enabled:
                    surf.line(
                        px,
                        pad_t,
                        px,
                        pad_t + ph,
                        ax.grid_color[0],
                        ax.grid_color[1],
                        ax.grid_color[2],
                    )
                t_s: Surface = f_tick.render(
                    _fmt_tick(tx), ax.tick_color[0], ax.tick_color[1], ax.tick_color[2]
                )
                surf.blit(t_s, px - t_s.width // 2, pad_t + ph + 6)
            tx += x_step

        ty: float = math.ceil(y0 / y_step) * y_step
        while ty <= y1 + y_step * 0.001:
            py: int = pad_t + ph - int((ty - y0) / dy_s * ph)
            if pad_t <= py <= pad_t + ph:
                if ax.grid_enabled:
                    surf.line(
                        pad_l,
                        py,
                        pad_l + pw,
                        py,
                        ax.grid_color[0],
                        ax.grid_color[1],
                        ax.grid_color[2],
                    )
                t_sy: Surface = f_tick.render(
                    _fmt_tick(ty), ax.tick_color[0], ax.tick_color[1], ax.tick_color[2]
                )
                surf.blit(t_sy, pad_l - t_sy.width - 7, py - t_sy.height // 2)
            ty += y_step

        # Horizontal & vertical axes + dashed symmetry line
        for ln in ax.lines:
            if not ln.visible:
                continue
            if ln.kind == "hline" and y0 <= ln.hline_y <= y1:
                py_h: int = pad_t + ph - int((ln.hline_y - y0) / dy_s * ph)
                surf.line(pad_l, py_h, pad_l + pw, py_h, ln.color[0], ln.color[1], ln.color[2])
            elif ln.kind == "vline" and x0 <= ln.vline_x <= x1:
                px_v: int = pad_l + int((ln.vline_x - x0) / dx_s * pw)
                if ln.linestyle == "--":
                    yy: int = pad_t
                    while yy < pad_t + ph:
                        y_end: int = yy + 7 if yy + 7 <= pad_t + ph else pad_t + ph
                        surf.line(px_v, yy, px_v, y_end, ln.color[0], ln.color[1], ln.color[2])
                        yy += 12
                else:
                    surf.line(px_v, pad_t, px_v, pad_t + ph, ln.color[0], ln.color[1], ln.color[2])

        # Smooth curve polylines (clipped to plot area)
        for ln in ax.lines:
            if not ln.visible or ln.kind != "curve":
                continue
            n_pts: int = len(ln.xs)
            if len(ln.ys) < n_pts:
                n_pts = len(ln.ys)
            lw_i: int = int(ln.linewidth + 0.5)
            if lw_i < 1:
                lw_i = 1
            i: int = 0
            while i + 1 < n_pts:
                cx0: int = pad_l + int((ln.xs[i] - x0) / dx_s * pw)
                cy0: int = pad_t + ph - int((ln.ys[i] - y0) / dy_s * ph)
                cx1: int = pad_l + int((ln.xs[i + 1] - x0) / dx_s * pw)
                cy1: int = pad_t + ph - int((ln.ys[i + 1] - y0) / dy_s * ph)
                if (
                    pad_t <= cy0 <= pad_t + ph
                    and pad_t <= cy1 <= pad_t + ph
                    and pad_l <= cx0 <= pad_l + pw
                    and pad_l <= cx1 <= pad_l + pw
                ):
                    pg_draw.line(surf, ln.color, (cx0, cy0), (cx1, cy1), lw_i)
                i += 1

        # Spines
        if ax.spines["left"].visible:
            lc_s: tuple[int, int, int] = ax.spines["left"].color
            surf.line(pad_l, pad_t, pad_l, pad_t + ph, lc_s[0], lc_s[1], lc_s[2])
        if ax.spines["bottom"].visible:
            bc_s: tuple[int, int, int] = ax.spines["bottom"].color
            surf.line(pad_l, pad_t + ph, pad_l + pw, pad_t + ph, bc_s[0], bc_s[1], bc_s[2])

        # Scatter markers (circles & diamonds)
        for ln in ax.lines:
            if not ln.visible or ln.kind != "markers":
                continue
            n_m: int = len(ln.xs)
            if len(ln.ys) < n_m:
                n_m = len(ln.ys)
            mr: int = int(ln.markersize * 0.65)
            if mr < 4:
                mr = 4
            j: int = 0
            while j < n_m:
                mx: int = pad_l + int((ln.xs[j] - x0) / dx_s * pw)
                my: int = pad_t + ph - int((ln.ys[j] - y0) / dy_s * ph)
                if pad_l <= mx <= pad_l + pw and pad_t <= my <= pad_t + ph:
                    if ln.marker == "D":
                        dr: int = mr + 1
                        pts: list[tuple[int, int]] = [
                            (mx, my - dr),
                            (mx + dr, my),
                            (mx, my + dr),
                            (mx - dr, my),
                        ]
                        pg_draw.polygon(surf, ln.color, pts)
                        pg_draw.lines(surf, ln.edge_color, True, pts, 2)
                    else:
                        surf.circle(
                            mx,
                            my,
                            mr + 1,
                            ln.edge_color[0],
                            ln.edge_color[1],
                            ln.edge_color[2],
                        )
                        surf.circle(mx, my, mr - 1, ln.color[0], ln.color[1], ln.color[2])
                j += 1

        # Annotations
        for an in ax.annots:
            if not an.visible or len(an.text) == 0:
                continue
            ax_p: int = pad_l + int((an.xy[0] - x0) / dx_s * pw) + an.offset_x
            ay_p: int = pad_t + ph - int((an.xy[1] - y0) / dy_s * ph) - an.offset_y
            a_s: Surface = f_annot.render(an.text, an.color[0], an.color[1], an.color[2])
            if an.ha == "right":
                ax_p -= a_s.width
            elif an.ha == "center":
                ax_p -= a_s.width // 2
            if an.va == "bottom":
                ay_p -= a_s.height
            elif an.va == "center":
                ay_p -= a_s.height // 2
            surf.blit(a_s, ax_p, ay_p)

        # Title and axis labels
        if len(ax.title.text) > 0:
            ts: Surface = f_title.render(
                ax.title.text, ax.title.color[0], ax.title.color[1], ax.title.color[2]
            )
            surf.blit(ts, pad_l + (pw - ts.width) // 2, 9)
        if len(ax.xaxis.label.text) > 0:
            xs_s: Surface = f_lbl.render(
                ax.xaxis.label.text,
                ax.xaxis.label.color[0],
                ax.xaxis.label.color[1],
                ax.xaxis.label.color[2],
            )
            surf.blit(xs_s, pad_l + (pw - xs_s.width) // 2, h - xs_s.height - 5)
        if len(ax.yaxis.label.text) > 0:
            ys_s: Surface = f_lbl.render(
                ax.yaxis.label.text,
                ax.yaxis.label.color[0],
                ax.yaxis.label.color[1],
                ax.yaxis.label.color[2],
            )
            surf.blit(ys_s, 6, pad_t + (ph - ys_s.height) // 2)

        # Legend box (upper right)
        leg_items: list[Line2D] = [ln for ln in ax.lines if len(ln.label) > 0]
        if leg_items and ax.leg.frameon:
            lh: int = 18
            lw_box: int = 126
            box_h: int = len(leg_items) * lh + 10
            bx: int = pad_l + pw - lw_box - 10
            by: int = pad_t + 10
            lf: LegendFrame = ax.leg.frame
            surf.rect_ex(
                bx,
                by,
                lw_box,
                box_h,
                lf.facecolor[0],
                lf.facecolor[1],
                lf.facecolor[2],
                235,
                0,
                6,
            )
            surf.rect_ex(
                bx,
                by,
                lw_box,
                box_h,
                lf.edgecolor[0],
                lf.edgecolor[1],
                lf.edgecolor[2],
                255,
                1,
                6,
            )
            li: int = 0
            while li < len(leg_items):
                it: Line2D = leg_items[li]
                ry: int = by + 6 + li * lh
                if it.kind == "markers":
                    if it.marker == "D":
                        dp: list[tuple[int, int]] = [
                            (bx + 15, ry + 3),
                            (bx + 20, ry + 8),
                            (bx + 15, ry + 13),
                            (bx + 10, ry + 8),
                        ]
                        pg_draw.polygon(surf, it.color, dp)
                    else:
                        surf.circle(bx + 15, ry + 8, 4, it.color[0], it.color[1], it.color[2])
                elif it.linestyle == "--":
                    surf.line(
                        bx + 8, ry + 8, bx + 13, ry + 8, it.color[0], it.color[1], it.color[2]
                    )
                    surf.line(
                        bx + 16, ry + 8, bx + 22, ry + 8, it.color[0], it.color[1], it.color[2]
                    )
                else:
                    pg_draw.line(surf, it.color, (bx + 8, ry + 8), (bx + 22, ry + 8), 2)
                lt_col: tuple[int, int, int] = (248, 250, 252)
                if li < len(ax.leg.texts):
                    lt_col = ax.leg.texts[li].color
                lt_s: Surface = f_leg.render(it.label, lt_col[0], lt_col[1], lt_col[2])
                surf.blit(lt_s, bx + 28, ry)
                li += 1

        return surf
