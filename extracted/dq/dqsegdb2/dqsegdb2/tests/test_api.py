# DQSEGDB2
# Copyright 2018-2026 Cardiff University
# SPDX-License-Identifier: GPL-3.0-or-later

"""Tests for `dqsegdb.api`."""

import pytest

from dqsegdb2 import api


def test_ifos_path():
    """Test the path for querying available IFOs."""
    assert api.ifos_path() == "/dq"


def test_flags_path():
    """Test the path for querying available flags."""
    assert api.flags_path("X1") == "/dq/X1"


def test_versions_path():
    """Test the path for querying available versions of a flag."""
    assert api.versions_path("X1", "TEST") == "/dq/X1/TEST"


def test_resources_path():
    """Test the path for querying available resources of a flag version."""
    assert api.resources_path("X1", "TEST", 9) == "/dq/X1/TEST/9"


def test_resources_path_params():
    """Test the path for querying resources of a flag version with query parameters."""
    assert api.resources_path(
        "X1",
        "TEST",
        9,
        s=1234,
        e=5678,
    ) == "/dq/X1/TEST/9?s=1234&e=5678"


def test_metadata_path():
    """Test the path for querying metadata of a flag version."""
    assert api.metadata_path("X1", "TEST", 9) == "/dq/X1/TEST/9/metadata"


def test_metadata_path_params():
    """Test the path for querying metadata of a flag version with query parameters."""
    assert api.metadata_path(
        "X1",
        "TEST",
        9,
        s=1234,
        e=5678,
    ) == "/dq/X1/TEST/9/metadata?s=1234&e=5678"


@pytest.mark.parametrize(("ifo", "flag", "version", "params", "expected"), [
    ("X1", "TEST", 9, {}, "/dq/X1/TEST/9/active"),
    ("X1", "TEST", 9, {"s": 1234}, "/dq/X1/TEST/9/active?s=1234"),
    ("X1", "TEST", 9, {"e": 5678}, "/dq/X1/TEST/9/active?e=5678"),
    ("X1", "TEST", 9, {"s": 1234, "e": 5678}, "/dq/X1/TEST/9/active?s=1234&e=5678"),
])
def test_active_path(
    ifo: str,
    flag: str,
    version: int,
    params: dict,
    expected: str,
):
    """Test the path for querying active segments of a flag version."""
    assert api.active_path(ifo, flag, version, **params) == expected


@pytest.mark.parametrize(("ifo", "flag", "version", "params", "expected"), [
    ("X1", "TEST", 9, {}, "/dq/X1/TEST/9/known"),
    ("X1", "TEST", 9, {"s": 1234}, "/dq/X1/TEST/9/known?s=1234"),
    ("X1", "TEST", 9, {"e": 5678}, "/dq/X1/TEST/9/known?e=5678"),
    ("X1", "TEST", 9, {"s": 1234, "e": 5678}, "/dq/X1/TEST/9/known?s=1234&e=5678"),
])
def test_known_path(
    ifo: str,
    flag: str,
    version: int,
    params: dict,
    expected: str,
):
    """Test the path for querying known segments of a flag version."""
    assert api.known_path(ifo, flag, version, **params) == expected


@pytest.mark.parametrize(("ifo", "flag", "version", "params", "expected"), [
    ("X1", "TEST", 9, {}, "/dq/X1/TEST/9/insert_history"),
    ("X1", "TEST", 9, {"s": 1234}, "/dq/X1/TEST/9/insert_history?s=1234"),
])
def test_insert_history_path(
    ifo: str,
    flag: str,
    version: int,
    params: dict,
    expected: str,
):
    """Test the path for inserting history segments of a flag version."""
    assert api.insert_history_path(ifo, flag, version, **params) == expected


def test_report_path():
    """Test the path for querying report information."""
    assert api.report_path() == "/report"


def test_report_flags_path():
    """Test the path for querying report information about flags."""
    assert api.report_flags_path() == "/report/flags"


def test_report_coverage_path():
    """Test the path for querying report information about coverage."""
    assert api.report_coverage_path() == "/report/coverage"


def test_report_db_path():
    """Test the path for querying report information about the database."""
    assert api.report_db_path() == "/report/db"


def test_report_process_path():
    """Test the path for querying report information about processing."""
    assert api.report_process_path() == "/report/process"


@pytest.mark.parametrize(("params", "expected"), [
    ({}, "/report/known"),
    ({"s": 1234}, "/report/known?s=1234"),
    ({"e": 5678}, "/report/known?e=5678"),
    ({"s": 1234, "e": 5678}, "/report/known?s=1234&e=5678"),
])
def test_report_known_path_params(
    params: dict,
    expected: str,
):
    """Test the path for querying report information about known segments."""
    assert api.report_known_path(**params) == expected


@pytest.mark.parametrize(("params", "expected"), [
    ({}, "/report/active"),
    ({"s": 1234}, "/report/active?s=1234"),
    ({"e": 5678}, "/report/active?e=5678"),
    ({"s": 1234, "e": 5678}, "/report/active?s=1234&e=5678"),
])
def test_report_active_path_params(
    params: dict,
    expected: str,
):
    """Test the path for querying report information about active segments."""
    assert api.report_active_path(**params) == expected
