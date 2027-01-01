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

"""Unit tests for :mod:`gwpy.io.gwf.framecpp`."""

import pytest

from ...testing.utils import TEST_GWF_FILE
from .. import gwf as io_gwf

__author__ = "Duncan Macleod <duncan.macleod@ligo.org>"

frameCPP = pytest.importorskip("LDAStools.frameCPP")  # noqa: N816
gwf_framecpp = pytest.importorskip("gwpy.io.gwf.framecpp")


def test_detector_by_prefix():
    """Test that we map detectors by prefix properly."""
    h1 = gwf_framecpp.DETECTOR_BY_PREFIX["H1"]
    if len(h1.prefix) > 2:
        # Work around https://git.ligo.org/computing/ldastools/LDAS_Tools/-/work_items/444
        assert h1.prefix.startswith("H1")
    else:
        assert h1.prefix == "H1"
    assert h1.name == "LHO_4k"
    assert (h1.longitude, h1.latitude) == (-2.08406, 0.810795)


def test_deprecated_detectors_attribute():
    """Test that we can still access the deprecated `detector` attribute.

    The values in the dict are effectively meaningless.
    """
    with pytest.warns(DeprecationWarning, match="deprecated"):
        assert isinstance(gwf_framecpp.DETECTORS["H1"], int)


def test_open_gwf_r():
    """Test `open_gwf()` for reading."""
    open_gwf = io_gwf.get_backend_function("open_gwf", backend="frameCPP")
    assert isinstance(open_gwf(TEST_GWF_FILE), frameCPP.IFrameFStream)


def test_open_gwf_w(tmp_path):
    """Test `open_gwf()` for writing."""
    open_gwf = io_gwf.get_backend_function("open_gwf", backend="frameCPP")
    tmp = tmp_path / "test.gwf"
    assert isinstance(open_gwf(tmp, mode="w"), frameCPP.OFrameFStream)


def test_open_gwf_w_file_url(tmp_path):
    """Test `open_gwf()` for writing with a file:// URL."""
    open_gwf = io_gwf.get_backend_function("open_gwf", backend="frameCPP")
    # check that we can use a file:// URL as well
    tmp = tmp_path / "test.gwf"
    assert isinstance(
        open_gwf(tmp.as_uri(), mode="w"),
        frameCPP.OFrameFStream,
    )


def test_open_gwf_a_error():
    """Test that `open_gwf()` raises an error for append mode."""
    open_gwf = io_gwf.get_backend_function("open_gwf", backend="frameCPP")
    with pytest.raises(
        ValueError,
        match="mode must be either 'r' or 'w'",
    ):
        open_gwf("test", mode="a")


def test_create_frame():
    """Test `create_frame()`."""
    create_frame = io_gwf.get_backend_function(
        "create_frame",
        backend="frameCPP",
    )
    frame = create_frame(
        time=100.,
        duration=1.5,
        name="gwpy_test",
        run=-100,
        ifos=["H1", "L1"],
    )
    assert isinstance(frame, frameCPP.FrameH)
    assert gwf_framecpp.gpstime_to_gps(frame.GetGTime()) == 100.0
    #assert frame.GetDt() == 1.5  <-- no swig->python translation
    #assert frame.GetRun() == -100
    assert frame.GetName() == "gwpy_test"
    detectors = frame.detectProc
    assert len(detectors) == 2
    assert detectors[0].name == "LHO_4k"


def test_create_frvect(noisy_sinusoid):
    """Test `create_frvect()`."""
    create_frvect = io_gwf.get_backend_function(
        "create_frvect",
        backend="frameCPP",
    )
    vect = create_frvect(noisy_sinusoid)
    assert vect.nData == noisy_sinusoid.size
    assert vect.nBytes == noisy_sinusoid.nbytes
    assert vect.name == noisy_sinusoid.name
    assert vect.unitY == noisy_sinusoid.unit
    xdim = vect.GetDim(0)
    assert xdim.unitX == noisy_sinusoid.xunit
    assert xdim.dx == noisy_sinusoid.dx.value
    assert xdim.startX == noisy_sinusoid.x0.value
