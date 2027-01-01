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

"""I/O utilities for reading `TimeSeries` from a `list` of file paths."""

from __future__ import annotations

import glob
import logging
from io import BytesIO
from typing import TYPE_CHECKING

from igwn_segments import infinity

from ...io.cache import (
    file_segment,
    read_cache,
    sieve as sieve_cache,
    write_cache,
)
from ...io.utils import Readable
from ...segments import Segment

if TYPE_CHECKING:
    from collections.abc import (
        Callable,
        Iterable,
    )

    from ...io.utils import FileSystemPath
    from ...time import LIGOTimeGPS

logger = logging.getLogger(__name__)

inf = infinity()

__author__ = "Duncan Macleod <duncan.macleod@ligo.org>"


def _parse_span(
    start: LIGOTimeGPS | None,
    end: LIGOTimeGPS | None,
) -> Segment:
    """Parse start and end times into a `Segment`."""
    if start is None:
        start = -inf
    if end is None:
        end = +inf
    return Segment(start, end)


def preformat_cache(
    cache: Readable | Iterable[FileSystemPath],
    start: LIGOTimeGPS | None = None,
    end: LIGOTimeGPS | None = None,
    sort: Callable = file_segment,
) -> list[str]:
    """Preprocess a `list` of file paths for reading.

    This function does the following:

    1. read the list of paths cache file (if necessary),
    2. sort the cache in time order (if possible),
    3. sieve the cache to only include data we need.

    Parameters
    ----------
    cache : `list`, `str`, `pathlib.Path`, `file`
        List of file paths, or a reference to a cache file.

    start : `~gwpy.time.LIGOTimeGPS`, `float`, `str`, optional
        GPS start time of required data, defaults to start of data found;
        any input parseable by `~gwpy.time.to_gps` is fine.

    end : `~gwpy.time.LIGOTimeGPS`, `float`, `str`, optional
        GPS end time of required data, defaults to end of data found;
        any input parseable by `~gwpy.time.to_gps` is fine.

    sort : `callable`, optional
        A callable key function by which to sort the file paths.

    Returns
    -------
    modcache : `list`
        A parsed, sieved list of paths based on the input arguments.

    See Also
    --------
    gwpy.io.cache.read_cache
        For details of how the sorting and sieving is implemented
    """
    # if given a list of paths, write it to a file-like structure
    # so that we can use read_cache to do all the work
    if not isinstance(cache, Readable):
        cachef = BytesIO()
        write_cache(cache, cachef)
        cachef.seek(0)
        cache = cachef

    # need start and end times to sieve the cache
    span = _parse_span(start, end)

    # read the cache
    return read_cache(
        cache,
        coltype=type(start),
        sort=sort,
        segment=span,
    )


def glob_cache(
    pattern: str,
    start: LIGOTimeGPS | None = None,
    end: LIGOTimeGPS | None = None,
    sort: Callable | None = None,
    *,
    strict_t010150: bool = False,
    recursive: bool = True,
    **glob_kwargs,
) -> list[str]:
    """Discover a list of files to read by globbing a directory.

    .. versionadded:: 4.1.0

    Parameters
    ----------
    pattern : `str`
        A glob pattern to match files.

    start : `~gwpy.time.LIGOTimeGPS`, `float`, `str`, optional
        GPS start time of required data, defaults to start of data found;
        any input parseable by `~gwpy.time.to_gps` is fine.

    end : `~gwpy.time.LIGOTimeGPS`, `float`, `str`, optional
        GPS end time of required data, defaults to end of data found;
        any input parseable by `~gwpy.time.to_gps` is fine.

    sort : `callable`, optional
        A callable key function by which to sort the file paths.
        The default (`None`) is to sort by the file name.

    strict_t010150 : `bool`, optional
        If True, only include files that match the LIGO-T010150 file naming convention.

    recursive : `bool`, optional
        If True, search recursively into subdirectories.
        This argument is passed to `glob.glob`.

    glob_kwargs
        Other keyword arguments to pass to `glob.glob`.

    Returns
    -------
    cache : `list`
        A list of file paths that match the glob pattern
        and fall within the specified time range.

    Raises
    ------
    ValueError
        If no files are found matching the glob pattern within the specified time range.
    """
    paths = glob.glob(pattern, recursive=recursive, **glob_kwargs)
    span = _parse_span(start, end)
    cache = sieve_cache(
        paths,
        segment=span,
        strict=strict_t010150,
        include_invalid=True,
    )
    if len(cache):
        logger.debug("Found %d files matching pattern '%s'", len(cache), pattern)
    else:
        msg = f"No files found matching pattern '{pattern}'"
        raise ValueError(msg)
    cache.sort(key=sort)
    return cache
