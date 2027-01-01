"""Pure-FASM `matplotlib.backends.backend_tkagg` embedding Figure into a CTk canvas widget."""

from __future__ import annotations

from customtkinter import CTkBaseClass, CTkCanvasWidget
from pygame._core import Surface

from matplotlib.figure import Figure


class FigureCanvasTkAgg:
    fig: Figure
    widget: CTkCanvasWidget
    dirty: bool

    def __init__(self, fig: Figure, master: CTkBaseClass) -> None:
        self.fig = fig
        self.widget = CTkCanvasWidget(master, fig)
        self.dirty = True

    def get_tk_widget(self) -> CTkCanvasWidget:
        return self.widget

    def draw(self) -> None:
        self.draw_idle()

    def draw_idle(self) -> None:
        self.dirty = True
        self.widget.mark_dirty()

    def render(self, w: int, h: int) -> Surface:
        return self.fig.render_to_surface(w, h)
