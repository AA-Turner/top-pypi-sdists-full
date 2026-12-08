# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

# import oci_cli
import unittest
import shutil
from . import util
import os
import tempfile
import pytest
from tests import test_config_container
from tests.util import target_config   # noqa: F401
CASSETTE_LIBRARY_DIR = 'tests/fixtures/cassettes'


@pytest.mark.usefixtures("target_config")
@pytest.mark.skip('Temporary skip')
class TestSetup(unittest.TestCase):

    METRICS_PATH = ""
    temp_dir = None

    def setUp(self):
        TestSetup.temp_dir = tempfile.TemporaryDirectory()
        TestSetup.METRICS_PATH = TestSetup.temp_dir.name

    def tearDown(self):
        if TestSetup.temp_dir:
            TestSetup.temp_dir.cleanup()
        else:
            shutil.rmtree(TestSetup.METRICS_PATH)

    @util.log_test
    def test_all_operations(self):
        self.subtest_enable_disable_metrics()
        os.environ["OCI_CLI_METRICS_PATH"] = TestSetup.METRICS_PATH
        self.subtest_count_num_invocations()
        # self.subtest_count_num_slow_invocations()
        self.subtest_count_num_conn_failures()
        # self.subtest_count_num_auth_failures()
        del os.environ["OCI_CLI_METRICS_PATH"]

    @util.log_test
    @test_config_container.RecordReplay('tests', cassette_library_dir=CASSETTE_LIBRARY_DIR)
    def subtest_enable_disable_metrics(self):
        num_invocations_path = os.path.join(TestSetup.METRICS_PATH, "num_invocations")
        self.invoke(['os', 'ns', 'get'])
        self.assertFalse(os.path.exists(num_invocations_path))
        os.environ["OCI_CLI_METRICS_PATH"] = TestSetup.METRICS_PATH
        self.invoke(['os', 'ns', 'get'])
        self.assertTrue(os.path.exists(num_invocations_path))
        with open(num_invocations_path) as f:
            count = int(f.read())
        self.assertTrue(count == 1)
        os.remove(num_invocations_path)
        del os.environ["OCI_CLI_METRICS_PATH"]
        self.invoke(['os', 'ns', 'get'])
        self.assertFalse(os.path.exists(num_invocations_path))

    @util.log_test
    @test_config_container.RecordReplay('tests', cassette_library_dir=CASSETTE_LIBRARY_DIR)
    def subtest_count_num_invocations(self):
        num_invocations_path = os.path.join(TestSetup.METRICS_PATH, "num_invocations")
        self.invoke(['os', 'ns', 'get'])
        with open(num_invocations_path) as f:
            count = int(f.read())
        self.assertTrue(count == 1)
        self.invoke(['os', 'ns', 'get'])
        with open(num_invocations_path) as f:
            count = int(f.read())
        self.assertTrue(count == 2)
        with open(num_invocations_path, 'w+') as f:
            f.write("asdf\n")
        self.invoke(['os', 'ns', 'get'])
        with open(num_invocations_path) as f:
            count = int(f.read())
        self.assertTrue(count == 1)

    @util.log_test
    def subtest_count_num_conn_failures(self):
        num_conn_failures_path = os.path.join(TestSetup.METRICS_PATH, "num_conn_failures")
        temp_file = tempfile.NamedTemporaryFile()
        self.assertFalse(os.path.exists(num_conn_failures_path))
        self.invoke(['os', 'ns', 'get', '--cert-bundle', temp_file.name])
        self.assertTrue(os.path.exists(num_conn_failures_path))
        with open(num_conn_failures_path) as f:
            count = int(f.read())
        self.assertTrue(count == 1)
        temp_file.close()

    def invoke(self, commands, debug=False, ** args):
        return util.invoke_command(commands, ** args)


if __name__ == '__main__':
    unittest.main()
