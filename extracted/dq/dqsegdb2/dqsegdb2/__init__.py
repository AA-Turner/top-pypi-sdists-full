# DQSEGDB2
# Copyright 2018-2026 Cardiff University
# SPDX-License-Identifier: GPL-3.0-or-later

"""A simplified Python implementation of the DQSEGDB API."""

from .query import (
    query_ifos,
    query_names,
    query_segments,
    query_versions,
)
from .requests import Session

try:
    from ._version import version as __version__
except ModuleNotFoundError:  # pragma: no cover
    # development mode
    __version__ = "dev"

__author__ = "Duncan Macleod <duncan.macleod@ligo.org>"
__credits__ = "Ryan Fisher, Gary Hemming"
