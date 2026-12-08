# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

import oci_cli
import oci
from mock import patch
from tests import util
import random
from . import test_config_container
from conftest import runner

runner = runner()


# A utility class which intercepts response from service to inject ConnectTimeout on the first attempt
# It also counts the number of retrying attempts
class NewTestRetry:
    def __init__(self, orig, max_attempts=5):
        self.attempts = 0
        self.orig = orig
        self.max_attempts = max_attempts

    def reset(self, max_attempts=5):
        self.attempts = 0
        self.max_attempts = max_attempts

    def hack_response(self, *args, **kwargs):
        self.attempts += 1
        if self.attempts % self.max_attempts != 0:
            # Raise ConnectTimeout for max-1 attempts
            raise oci.exceptions.ConnectTimeout
        # Do nothing for the second time, just return response
        return self.orig(*args, **kwargs)


def test_retry_simple_commands(config_file):
    with test_config_container.create_vcr().use_cassette('test_cli_retries_test_retry_simple_commands.yml'):
        command_list = [['os', 'ns', 'get'], ['iam', 'user', 'list']]
        for command in command_list:
            test_retry = NewTestRetry(oci.base_client.BaseClient.call_api)
            with patch.object(oci.base_client.BaseClient, 'call_api', side_effect=test_retry.hack_response, autospec=True) as mock_call_api:
                mock_call_api.__name__ = "call_api"

                # Default attempts = 5
                result = invoke(runner, config_file, 'ADMIN', command)
                validate_response(result)
                assert test_retry.attempts == 5

                for attempts in [3, 6]:
                    test_retry.reset(attempts)
                    invoke(runner, config_file, 'ADMIN', command + ['--max-retries', str(attempts)])
                    validate_response(result)
                    assert test_retry.attempts == attempts

                # No retry
                test_retry.reset(2)
                result = invoke(runner, config_file, 'ADMIN', command + ['--no-retry'])
                assert 'ConnectTimeout' in str(result.exception)
                assert test_retry.attempts == 1


def test_retry_binary_commands(config_file, config_profile):
    with test_config_container.create_vcr().use_cassette('test_cli_retries_test_retry_binary_commands.yml'):
        CONTENT_INPUT_FILE = 'tests/resources/content_input.txt'
        command_list = [['data-science', 'model', 'create-model-artifact', '--model-id', 'asdf', '--model-artifact-file', CONTENT_INPUT_FILE]]
        for command in command_list:
            test_retry = NewTestRetry(oci.base_client.BaseClient.call_api)
            with patch.object(oci.base_client.BaseClient, 'call_api', side_effect=test_retry.hack_response, autospec=True) as mock_call_api:
                mock_call_api.__name__ = "call_api"

                # Default attempts = 1
                test_retry.reset(2)
                result = invoke(runner, config_file, config_profile, command)
                assert 'ConnectTimeout' in str(result.exception)
                assert test_retry.attempts == 1

                for attempts in [3, 6]:
                    test_retry.reset(attempts)
                    invoke(runner, config_file, config_profile, command + ['--max-retries', str(attempts)])
                    assert 'ConnectTimeout' in str(result.exception)
                    assert test_retry.attempts == 1


def test_retry_object_put(config_file, config_profile):

    CONTENT_INPUT_FILE = 'tests/resources/content_input.txt'
    bucket_name = 'cli_temp_bucket_' + str(random.randint(0, 1000000))
    object_name = 'a'
    command_list = [['os', 'object', 'put', '-ns', util.NAMESPACE, '-bn', bucket_name, '--name', object_name, '--file', CONTENT_INPUT_FILE]]

    # bucket create
    result = invoke(runner, config_file, config_profile, ['os', 'bucket', 'create', '-ns', util.NAMESPACE, '--compartment-id', util.COMPARTMENT_ID, '--name', bucket_name])
    validate_response(result)

    for command in command_list:
        test_retry = NewTestRetry(oci.base_client.BaseClient.call_api)
        with patch.object(oci.base_client.BaseClient, 'call_api', side_effect=test_retry.hack_response, autospec=True) as mock_call_api:
            mock_call_api.__name__ = "call_api"

            # Default attempts = 5
            result = invoke(runner, config_file, config_profile, command)
            validate_response(result, progress_bar_expected=True)
            # HEAD and PUT calls, hence 2*5
            assert test_retry.attempts == 10

            for attempts in [3, 6]:
                test_retry.reset(attempts)
                result = invoke(runner, config_file, config_profile, command + ['--max-retries', str(attempts), '--force'])
                validate_response(result, progress_bar_expected=True)
                assert test_retry.attempts == attempts

    # object delete
    result = invoke(runner, config_file, config_profile, ['os', 'object', 'delete', '-ns', util.NAMESPACE, '-bn', bucket_name, '--name', object_name, '--force'])
    validate_response(result, json_response_expected=False)

    # bucket delete
    result = invoke(runner, config_file, config_profile, ['os', 'bucket', 'delete', '-ns', util.NAMESPACE, '--name', bucket_name, '--force'])
    validate_response(result)


def invoke(runner, config_file, config_profile, params, debug=False, root_params=None, strip_progress_bar=True, strip_multipart_stderr_output=True, ** args):
    root_params = root_params or []
    if debug is True:
        result = runner.invoke(oci_cli.cli, root_params + ['--debug', '--config-file', config_file, '--profile', config_profile] + params, ** args)
    else:
        result = runner.invoke(oci_cli.cli, root_params + ['--config-file', config_file, '--profile', config_profile] + params, ** args)

    return result


def validate_response(result, json_response_expected=True, progress_bar_expected=False):
    util.validate_response(result, json_response_expected=json_response_expected, progress_bar_expected=progress_bar_expected)
