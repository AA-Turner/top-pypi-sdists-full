# Copyright 2018-2026 Cardiff University
#
# This file is part of GWpy.
#
# GWpy is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# GWpy is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with GWpy.  If not, see <http://www.gnu.org/licenses/>.

"""Utilities for testing `gwpy.plot`."""

from __future__ import annotations

from io import BytesIO
from typing import (
    TYPE_CHECKING,
    cast,
)

import pytest
from matplotlib import pyplot
from matplotlib._pylab_helpers import Gcf
from matplotlib.axes import Axes

from .. import Plot

if TYPE_CHECKING:
    from matplotlib.figure import Figure


def figure_is_open(fig: Figure) -> bool:
    """Return `True` if ``fig`` is still registered with pyplot.

    `Plot` registers itself with pyplot without setting ``fig.number``,
    so `~matplotlib.pyplot.fignum_exists` can't be used.
    """
    return any(
        manager.canvas.figure is fig
        for manager in Gcf.get_all_fig_managers()
    )


@pytest.mark.usefixtures("usetex")
class _Base:
    """Base class for tests of `Plot` and `Axes`."""

    @staticmethod
    def save(fig):
        """Save a figure to a 'file' in memory."""
        out = BytesIO()
        fig.savefig(out)
        return fig


class FigureTestBase(_Base):
    """Base class for tests of `Plot`."""

    FIGURE_CLASS: type[Plot] = Plot

    @pytest.fixture
    @classmethod
    def fig(cls):
        """Yield a new instance of `.FIGURE_CLASS`.

        This fixture checks that the figure can be rendered as a PNG (in memory)
        before the test function finishes.
        """
        with cast("Plot", pyplot.figure(FigureClass=cls.FIGURE_CLASS)) as fig:
            yield fig
            cls.save(fig)


class AxesTestBase(_Base):
    """Base class for tests of `Axes`."""

    AXES_CLASS: type[Axes] = Axes

    @pytest.fixture
    @classmethod
    def ax(cls):
        """Yield a new instance of `.AXES_CLASS`.

        This fixture checks that the figure can be rendered as a PNG (in memory)
        before the test function finishes.
        """
        figure_klass = getattr(cls, "FIGURE_CLASS", Plot)
        fig = cast("Plot", pyplot.figure(FigureClass=figure_klass))
        with fig:
            yield fig.add_subplot(projection=cls.AXES_CLASS.name)
            cls.save(fig)
