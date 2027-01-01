# DQSEGDB2
# Copyright 2022-2026 Cardiff University
# SPDX-License-Identifier: GPL-3.0-or-later

"""Utilities for dqsegdb2."""

import os

DEFAULT_SEGMENT_SERVER_ENV = "DEFAULT_SEGMENT_SERVER"

# set initial default
DEFAULT_SEGMENT_SERVER = os.environ.setdefault(
    DEFAULT_SEGMENT_SERVER_ENV,
    "https://segments.igwn.org",
)


def get_default_host() -> str:
    """Return the default host as configured in the environment.

    Returns
    -------
    host : `str`
        The default host for the segment server, as configured in the
        environment variable `DEFAULT_SEGMENT_SERVER`.
    """
    return os.environ[DEFAULT_SEGMENT_SERVER_ENV]
