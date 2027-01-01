# Copyright 2014-2017 Louisiana State University
#           2017-2026 Cardiff University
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

"""Tests for :mod:`gwpy.timeseries.io.gwf.framecpp`."""

import numpy
import pytest

from ...detector import Channel
from ...segments import Segment
from ...testing.utils import (
    assert_quantity_sub_equal,
    assert_segmentlist_equal,
)
from ...timeseries import TimeSeries

pytest.importorskip("LDAStools.frameCPP")

RNG = numpy.random.default_rng()


@pytest.fixture
def int32ts():
    """Create a new `TimeSeries` with dtype ``"int32"``."""
    return TimeSeries(
        numpy.arange(10, dtype="int32"),
        name="G1:test",
        unit="m",
        channel=Channel(
            "G1:test",
            sample_rate=1,
            dtype="int32",
            unit="m",
        ),
    )


def _write_with_adc_scaling(ts, target, slope=1.0, bias=0.0):
    """Write a `TimeSeries` to a file with custom ADC scaling."""
    from gwpy.io.gwf import framecpp as gwf_framecpp

    # Create a frame
    frame = gwf_framecpp.create_frame(
        time=ts.t0.value,
        duration=ts.duration.value,
        ifos={ts.channel.ifo},
    )

    # Create FrAdcData with specified slope and bias (if we can)
    try:
        frdata = gwf_framecpp.create_fradcdata(
            ts,
            gwf_framecpp.gpstime_to_gps(frame.GetGTime()),
            slope=slope,
            bias=bias,
        )
    except AttributeError as exc:  # python-ldas-tools-framecpp < 3.1
        pytest.skip(str(exc))

    # Attach the FrVect
    frdata.AppendData(gwf_framecpp.create_frvect(ts))

    # Attach the FrAdcData to the frame
    frame.AppendFrAdcData(frdata)

    # Write the frame to the target file
    gwf_framecpp.write_frames(target, [frame])


def test_read_adc_scaling_false(int32ts, tmp_path):
    """Test reading an ADC with ``adc_scaling=False``.

    This asserts that the returned unit is ``counts``.
    """
    tmp = tmp_path / "test.gwf"
    _write_with_adc_scaling(int32ts, tmp, slope=2.0, bias=0.0)

    new = type(int32ts).read(tmp, int32ts.name, type="adc", adc_scaling=False)

    assert new.dtype == int32ts.dtype
    assert new.unit == "ct"


def test_read_adc_scaling_type_change(int32ts, tmp_path):
    """Test that applying scaling changes the dtype."""
    tmp = tmp_path / "test.gwf"
    _write_with_adc_scaling(int32ts, tmp, slope=2.0, bias=0.0)

    new = type(int32ts).read(tmp, int32ts.name, type="adc", adc_scaling=True)
    assert new.dtype == numpy.dtype("float64")
    assert_quantity_sub_equal(int32ts * 2, new)


def test_read_adc_scaling_deprecated_scaled(int32ts, tmp_path):
    """Test that using the deprecated ``scaled`` argument works."""
    tmp = tmp_path / "test.gwf"
    _write_with_adc_scaling(int32ts, tmp)

    with pytest.warns(
        DeprecationWarning,
        match="The 'scaled' keyword argument is deprecated",
    ):
        new = type(int32ts).read(tmp, int32ts.name, type="adc", scaled=False)
    assert_quantity_sub_equal(int32ts, new)


def test_read_write_frvect_name(tmp_path):
    """Test against regression of https://gitlab.com/gwpy/gwpy/-/issues/1206."""
    data = TimeSeries(
        RNG.uniform(size=10),
        channel="X1:TEST",
        name="test",
    )
    tmp = tmp_path / "test.gwf"
    data.write(tmp, format="gwf", backend="framecpp", type="proc")
    new = type(data).read(tmp, "test")
    assert_quantity_sub_equal(data, new, exclude=("channel",))


def test_write_multiple_frames(int32ts, tmp_path):
    """Test use of multiple frames in one frame file."""
    from LDAStools import frameCPP

    from gwpy.timeseries.io.gwf.framecpp import get_toc_segments

    # Write some test data with multiple frames
    tmp = tmp_path / "test.gwf"
    int32ts.write(tmp, format="gwf", backend="framecpp", frame_duration=6)

    # Read the frames back in and check that we get the expected number of frames
    stream = frameCPP.IFrameFStream(str(tmp))
    framesegments = get_toc_segments(stream.GetTOC())
    assert_segmentlist_equal(
        framesegments,
        [Segment(0, 6), Segment(6, 10)],
    )

    # Check that the data match
    new = type(int32ts).read(tmp, int32ts.name, format="gwf")
    assert_quantity_sub_equal(int32ts, new)
