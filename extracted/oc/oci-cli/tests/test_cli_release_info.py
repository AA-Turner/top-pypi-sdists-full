# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.


import unittest
from tests import util
import oci_cli
import re
import pytest
from tests.util import target_config   # noqa: F401
from oci._vendor import requests
from importlib import reload
from tests import test_config_container
CASSETTE_LIBRARY_DIR = 'tests/fixtures/cassettes'

expected_output2 = """2.12.8-------------------Added~~~~~*SupportforconfiguringVMinstancesforscheduledmaintenanceorhypervisorrebootsintheComputeservice*``ocicomputeinstancelaunch--availability-config'{"recoveryAction":"STOP_INSTANCE"}'``*``ocicomputeinstanceupdate--availability-config'{"recoveryAction":"STOP_INSTANCE"}'``*SupportforcustombootvolumesizeandothernodepoolupdatesintheContainerEngineforKubernetesservice*``ocicenode-poolcreate--node-source-details``withbootVolumeSizeInGBsinthecomplextype*``ocicenode-poolcreate--node-boot-volume-size-in-gbs``shortcut*``ocicenode-poolupdate--node-source-details``withbootVolumeSizeInGBsinthecomplextype*``ocicenode-poolupdate--node-source-details--node-shape--node-metadata--ssh-public-key``*SupportforDataGuardonExadataCloudatCustomerVMclustersintheDatabaseservice*``ocidbdata-guard-associationcreatefrom-existing-vm-cluster``Fixed~~~~~*Multipartuploadusing``ociosobjectbulk-upload``mayfailwithSSLbadwriteerror"""
expected_output1 = """2.12.8-------------------Added~~~~~*SupportforconfiguringVMinstancesforscheduledmaintenanceorhypervisorrebootsintheComputeservice*``ocicomputeinstancelaunch--availability-config'{"recoveryAction":"STOP_INSTANCE"}'``*``ocicomputeinstanceupdate--availability-config'{"recoveryAction":"STOP_INSTANCE"}'``*SupportforcustombootvolumesizeandothernodepoolupdatesintheContainerEngineforKubernetesservice*``ocicenode-poolcreate--node-source-details``withbootVolumeSizeInGBsinthecomplextype*``ocicenode-poolcreate--node-boot-volume-size-in-gbs``shortcut*``ocicenode-poolupdate--node-source-details``withbootVolumeSizeInGBsinthecomplextype*``ocicenode-poolupdate--node-source-details--node-shape--node-metadata--ssh-public-key``*SupportforDataGuardonExadataCloudatCustomerVMclustersintheDatabaseservice*``ocidbdata-guard-associationcreatefrom-existing-vm-cluster``Fixed~~~~~*Multipartuploadusing``ociosobjectbulk-upload``mayfailwithSSLbadwriteerror2.12.7-------------------Added~~~~~*SupportforadditionallistfilteringintheDataCatalogservice*``ocidata-catalog<objecttypewithincatalog>list--display-name-contains``*``ocidata-catalogjob-definitionlist--job-execution-state``*SupportfornewdbworkloadtypeAJDintheAutonomousDatabaseservice*``ocidbautonomous-database--db-workloadAJD``*Supportforscriptdirectoryoptionfornon-interactiveinstallationsonMac,Linux,andWindowsOS.(`Issue282<https://github.com/oracle/oci-cli/issues/282>`__)(`Issue305<https://github.com/oracle/oci-cli/issues/305>`__)*``"""


@pytest.mark.usefixtures("target_config")
class TestHelp(unittest.TestCase):
    def setUp(self):
        pass

    @test_config_container.RecordReplay('tests', cassette_library_dir=CASSETTE_LIBRARY_DIR)
    def test_cli_release_info(self):
        # Check for HTTP/URL Error
        result = util.invoke_command(['oci', '--release-info'])
        assert "Error" not in result.output

        # What happens when you provide the current version explicitly? It will ignore anything after --relesae-info
        result = util.invoke_command(['oci', '--release-info', '2.12.0'])
        assert "Error" not in result.output

        # What happens if you provide a non-number input? It will ignore anything after --relesae-info
        result = util.invoke_command(['oci', '--release-info', 'test'])
        assert "Error" not in result.output

        # Check for a version that is not found in Changelog
        oci_cli.version.__version__ = '2.11.5'
        oci_cli.cli_root = reload(oci_cli.cli_root)
        result = util.invoke_command(['oci', '--release-info'])
        assert "Version 2.11.5 not found" in result.output

        # Change the current  version prior to the latest version and verify that the command returns the exact string of the changelog for the new version
        # Please manually change the version number and expected_output if you regenarte the cassettes
        oci_cli.version.__version__ = '2.12.7'
        oci_cli.cli_root = reload(oci_cli.cli_root)
        result = util.invoke_command(['oci', '--release-info'])
        text = result.output
        text = ''.join([s for s in text.splitlines() if s])
        assert expected_output2 == text.replace(" ", "")

        # Change the current version 2 version prior to the latest version and verify that the command returns the
        # exact string of the changelog for the new version Please manually change the version number and
        # expected_output if you regenarte the cassettes
        oci_cli.version.__version__ = '2.12.6'
        oci_cli.cli_root = reload(oci_cli.cli_root)
        result = util.invoke_command(['oci', '--release-info'])
        text = result.output
        text = ''.join([s for s in text.splitlines() if s])
        assert expected_output1 in text.replace(" ", "")

        # Update current version to latest release version
        response = requests.get(oci_cli.cli_constants.CHANGE_LOG_URL)
        latest_release_version = \
            re.findall(r'^(\d+(?:\.\d+)+) +- +\d{4}-\d{2}-\d{2}\r?\n((?:(?!\d+\.\d).*(?:\r?\n|$))*)', response.content.decode("utf-8"), re.M)[0][
                0].strip()
        oci_cli.version.__version__ = str(latest_release_version)
        oci_cli.cli_root = reload(oci_cli.cli_root)
        result = util.invoke_command(['oci', '--release-info'])
        assert "is up to date with latest release" in result.output

        oci_cli.version.__version__ = '2.12.6'
        oci_cli.cli_constants.CHANGE_LOG_URL = "https://raw.githubusercontent.com/oracle/oci-cli/master/CHANGELOG.rstt"
        oci_cli.cli_root = reload(oci_cli.cli_root)
        result = util.invoke_command(['oci', '--release-info'])
        assert "Unable to access Github. HTTP Error : " in result.output
