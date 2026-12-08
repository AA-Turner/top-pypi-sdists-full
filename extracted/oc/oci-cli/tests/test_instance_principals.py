# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

import json
import os
import pytest

from . import util
from oci.config import DEFAULT_LOCATION
from oci_cli import cli_constants
import shutil

TEMP_LOCATION = os.path.join('~', '.oci', 'tmp', 'config')


@pytest.mark.skip('to test master build')
@pytest.mark.instance_principals
def test_instance_principals():
    try:
        if os.path.exists(DEFAULT_LOCATION):
            shutil.move(DEFAULT_LOCATION, TEMP_LOCATION)
        os.environ[cli_constants.OCI_CLI_AUTH_ENV_VAR] = cli_constants.OCI_CLI_AUTH_INSTANCE_PRINCIPAL

        result = util.invoke_command_with_auth(['iam', 'availability-domain', 'list'])
        response = json.loads(result.output)
        assert response['data'][0]['compartment-id'] == util.TENANT_ID

        result = util.invoke_command_with_auth(['os', 'ns', 'get'])
        response = json.loads(result.output)
        assert response['data'] == util.NAMESPACE

    finally:
        if os.environ.get(cli_constants.OCI_CLI_AUTH_ENV_VAR) is not None:
            os.environ.pop(cli_constants.OCI_CLI_AUTH_ENV_VAR)
        if os.path.exists(TEMP_LOCATION):
            shutil.move(TEMP_LOCATION, DEFAULT_LOCATION)
