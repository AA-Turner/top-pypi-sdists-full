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

"""Tests for :mod:`gwpy.plot`."""

import numpy
import pytest

from ...segments import (
    Segment,
    SegmentList,
)
from ...testing import utils
from ...types import (
    Array2D,
    Series,
)
from .. import Plot
from .utils import (
    FigureTestBase,
    figure_is_open,
)

RNG = numpy.random.default_rng(seed=0)


# -- test classes --------------------

class TestPlot(FigureTestBase):
    """Tests of `gwpy.plot.Plot`."""

    FIGURE_CLASS = Plot

    def test_init(self):
        """Test `Plot()` initialisation."""
        with self.FIGURE_CLASS(figsize=(4, 3), dpi=100) as plot:
            assert tuple(plot.get_size_inches()) == (4., 3.)

    def test_init_empty(self):
        """Test empty `Plot()` initialisation."""
        with self.FIGURE_CLASS(geometry=(2, 2)) as plot:
            assert len(plot.axes) == 4
            assert plot.axes[-1].get_subplotspec().get_geometry() == (2, 2, 3, 3)

    def test_init_with_data(self):
        """Test `Plot()` with data."""
        with self.FIGURE_CLASS([1, 2, 3, 4]) as plot:
            assert len(plot.axes) == 1
            utils.assert_array_equal(
                plot.gca().lines[-1].get_ydata(),
                numpy.array([1, 2, 3, 4]),
            )

    def test_plot_series(self):
        """Test `Plot(<Series> ...)`."""
        a = Series(range(10), dx=.1)
        with self.FIGURE_CLASS(a) as plot:
            ax = plot.gca()
            line = ax.lines[0]
            assert len(plot.axes) == 1
            assert len(ax.lines) == 1
            utils.assert_array_equal(line.get_xdata(), a.xindex.value)
            utils.assert_array_equal(line.get_ydata(), a.value)

    def test_plot_multiple_series(self):
        """Test `Plot(<Series>, <Series>, ...)`."""
        a = Series(range(10), dx=.1)
        b = Series(range(10), dx=.1)
        with self.FIGURE_CLASS(a, b) as plot:
            assert len(plot.axes) == 1
            assert len(plot.axes[0].lines) == 2

    def test_plot_multiple_series_separate(self):
        """Test `Plot(<Series>, <Series>, separate=True), ...)`."""
        a = Series(range(10), dx=.1)
        b = Series(range(10), dx=.1)
        with self.FIGURE_CLASS(
            a,
            b,
            separate=True,
            sharex=True,
            sharey=True,
        ) as plot:
            assert len(plot.axes) == 2
            for i, ax in enumerate(plot.axes):
                assert ax.get_subplotspec().get_geometry() == (2, 1, i, i)
                assert len(ax.lines) == 1
            assert plot.axes[1]._sharex is plot.axes[0]

    def test_plot_array2d_imshow(self):
        """Test `Plot(<Array2D>, method="imshow")`."""
        array = Array2D(RNG.random(size=(10, 10)), dx=.1, dy=.2)
        with self.FIGURE_CLASS(array, method="imshow") as plot:
            assert len(plot.axes[0].images) == 1
            image = plot.axes[0].images[0]
            utils.assert_array_equal(image.get_array(), array.value.T)

    def test_save(self, fig, tmp_path):
        """Test `Plot.save`."""
        tmp = tmp_path / "plot.png"
        fig.save(str(tmp))
        assert tmp.is_file()

    def test_close(self):
        """Test `Plot.close` when not used as a context manager."""
        plot = self.FIGURE_CLASS()
        assert figure_is_open(plot)
        plot.close()
        assert not figure_is_open(plot)

    def test_context_manager(self):
        """Test that `Plot` closes itself when used as a context manager."""
        with self.FIGURE_CLASS() as plot:
            assert isinstance(plot, self.FIGURE_CLASS)
            assert figure_is_open(plot)
        assert not figure_is_open(plot)

    def test_context_manager_exception(self):
        """Test that `Plot` closes, but doesn't suppress, on error."""
        with (
            pytest.raises(RuntimeError, match="test"),
            self.FIGURE_CLASS() as plot,
        ):
            raise RuntimeError("test")
        assert not figure_is_open(plot)

    def test_get_axes(self, fig):
        """Test `Plot.get_axes`."""
        fig.add_subplot(2, 1, 1, projection="rectilinear")
        fig.add_subplot(2, 1, 2, projection="polar")
        assert fig.get_axes() == fig.axes
        assert fig.get_axes(projection="polar") == fig.axes[1:]

    def test_colorbar(self, fig):
        """Test `Plot.colorbar`."""
        ax = fig.gca()
        array = Array2D(RNG.random(size=(10, 10)), dx=.1, dy=.2)
        image = ax.imshow(array)
        cbar = fig.colorbar(vmin=2, vmax=4, fraction=0.)
        assert cbar.mappable is image
        assert cbar.mappable.get_clim() == (2., 4.)

    def test_add_segments_bar(self, fig):
        """Test `Plot.add_segments_bar`."""
        ax = fig.add_subplot(xscale="auto-gps", epoch=150)
        ax.set_xlim(100, 200)
        ax.set_xlabel("test")
        segs = SegmentList([Segment(10, 110), Segment(150, 400)])
        segax = fig.add_segments_bar(segs)
        assert segax._sharex is ax
        assert ax.get_xlabel() == ""
        for ax_ in (ax, segax):
            assert ax_.get_xlim() == (100, 200)
            assert ax_.get_epoch() == 150.

        # check that it works again
        segax = fig.add_segments_bar(segs, ax=ax)

    def test_add_segments_bar_location_error(self, fig):
        """Test `Plot.add_segments_bar` error handling."""
        with pytest.raises(
            ValueError,
            match="segments can only be positoned at 'top' or 'bottom'",
        ):
            fig.add_segments_bar([], location="left")
