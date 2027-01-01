# Copyright 2021-2026 Cardiff University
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

"""Tests for :mod:`gwpy.timeseries.io.losc`."""

from unittest import mock

import pytest
from astropy.utils.data import download_file
from gwosc.locate import get_event_urls

from ...testing.errors import (
    pytest_skip_flaky_network,
    pytest_skip_network_error,
)
from ...utils.env import bool_env
from .. import (
    StateVector,
    TimeSeries,
)

GWPY_CACHE = bool_env("GWPY_CACHE", default=False)


@pytest.fixture(scope="module")
@pytest_skip_network_error
def gw150914_hdf5():
    """Download the GW150914 HDF5 file from GWOSC and return the local path to it."""
    url, = get_event_urls(
        "GW150914",
        version=3,
        detector="L1",
        duration=32,
        sample_rate=4096,
        format="hdf5",
    )
    return download_file(url, cache=GWPY_CACHE)


@pytest_skip_flaky_network
def test_read_hdf5_gwosc(gw150914_hdf5):
    """Test reading a GWOSC HDF5 file using the `TimeSeries.read` method."""
    data = TimeSeries.read(
        gw150914_hdf5,
        format="hdf5.gwosc",
    )
    assert data.span == (1126259447, 1126259479)
    assert data.name == "L1:Strain"
    assert data.max().value == pytest.approx(-4.60035111e-20)


@pytest_skip_flaky_network
def test_read_hdf5_gwosc_state(gw150914_hdf5):
    """Test reading a GWOSC HDF5 file using the `StateVector.read` method."""
    state = StateVector.read(
        gw150914_hdf5,
        format="hdf5.gwosc",
    )
    assert state.name == "L1:DQmask"
    assert state.max().value == 127


@pytest.mark.parametrize(("error", "result"), [
    # RuntimeError gets bundled into a ValueError
    (
        RuntimeError("badness"),
        pytest.RaisesExc(ValueError, match="last error: badness"),
    ),
    # TypeError gets propagated directly
    (
        TypeError("badness"),
        pytest.RaisesExc(TypeError, match="^badness"),
    ),
])
def test_fetch_error_handling(error, result):
    """Test that the fetcher handlers errors properly.

    Errors that probably represent transient network issues are bundled into a
    ValueError, with reference to the original message.
    Other errors are propagated directly, as they probably represent
    a bug in the code.
    """
    def bad_fetch(*args, **kwargs):  # noqa: ARG001
        raise error

    with (
        mock.patch(
            "gwpy.timeseries.io.losc._find_gwosc_datasets",
            return_value=["TEST"],
        ),
        mock.patch("gwpy.timeseries.io.losc._fetch_gwosc_dataset", bad_fetch),
        pytest.RaisesGroup(
            result,
            match="failed to get data",
        ),
    ):
        TimeSeries.get(
            "G1:strain",
            0,
            1,
            source="gwosc",
            format="hdf5",
            sample_rate=4096,
        )
