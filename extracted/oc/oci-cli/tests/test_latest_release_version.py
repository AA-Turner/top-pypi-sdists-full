# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

import unittest
import requests
import oci_cli
import pytest
from tests import util
from importlib import reload
from tests import test_config_container
from tests.util import target_config   # noqa: F401
CASSETTE_LIBRARY_DIR = 'tests/fixtures/cassettes'


@pytest.mark.usefixtures("target_config")
class TestHelp(unittest.TestCase):
    def setUp(self):
        pass

    @test_config_container.RecordReplay('tests', cassette_library_dir=CASSETTE_LIBRARY_DIR)
    def test_cli_latest_version(self):
        # Check for HTTP/URL Error
        result = util.invoke_command(['--latest-version'])
        assert "Unable to access Pypi." not in result.output

        # Check for warning if an update if required
        oci_cli.version.__version__ = '2.11.1'
        oci_cli.cli_root = reload(oci_cli.cli_root)
        result = util.invoke_command(['--latest-version'])
        response = requests.get(oci_cli.cli_constants.OCI_CLI_PYPI_URL)
        latest_version = response.json()['info']['version']
        assert "You are using OCI CLI version 2.11.1, however version {} is available.".format(latest_version) in result.output

        # Check for warning if current version is latest
        oci_cli.version.__version__ = '2.12.8'
        oci_cli.cli_root = reload(oci_cli.cli_root)
        result = util.invoke_command(['--latest-version'])
        out = result.output.strip('\n')
        assert out == oci_cli.version.__version__
