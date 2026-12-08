# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

from click import Context
from oci_cli.cli_root import cli
from oci_cli.cli_util import build_client
from tests import util


REALM_SPECIFIC_ENDPOINT = 'realm_specific_endpoint'
REALM_SPECIFIC_ENDPOINT_OPTION = '--realm-specific-endpoint'
CLI_RC_FILE_OPTION = '--cli-rc-file'
CLI_RC_FILE_PATH = 'tests/resources/default_files/realm_specific_endpoint_default'
NO_RETRY_OPTION = '--no-retry'

OBJECT_STORAGE = 'object_storage'
IAM = 'identity'
OBJECT_STORAGE_ENDPOINT = 'https://objectstorage.us-phoenix-1.oraclecloud.com'
IAM_ENDPOINT = 'https://identity.us-phoenix-1.oci.oraclecloud.com'


def test_os_command_without_options():
    assert 0 == invoke_os_command().exit_code


def test_iam_command_without_options():
    assert 0 == invoke_iam_command().exit_code


# def test_os_command_with_realm_specific_endpoint_in_config():
#     result = invoke_os_command([CLI_RC_FILE_OPTION, CLI_RC_FILE_PATH, NO_RETRY_OPTION])
#     assert 1 == result.exit_code

    # TODO: check if it's set as the realm-specific endpoint when os introduces the endpoint
    # assert OBJECT_STORAGE_ENDPOINT not in client.base_client.endpoint


# def test_os_command_with_realm_specific_endpoint_option():
#     result = invoke_os_command([REALM_SPECIFIC_ENDPOINT_OPTION, NO_RETRY_OPTION])
#     assert 1 == result.exit_code

    # TODO: check if it's set as the realm-specific endpoint when os introduces the endpoint
    # assert OBJECT_STORAGE_ENDPOINT not in client.base_client.endpoint


def test_os_endpoint_realm_specific_endpoint_option_as_none():
    ctx = set_up_context(None)
    assert ctx.obj[REALM_SPECIFIC_ENDPOINT] is None

    client = build_client(OBJECT_STORAGE, OBJECT_STORAGE, ctx)
    assert client.base_client.client_level_realm_specific_endpoint_template_enabled is None
    assert OBJECT_STORAGE_ENDPOINT in client.base_client.endpoint


def test_os_endpoint_realm_specific_endpoint_option_as_false():
    ctx = set_up_context(False)
    assert ctx.obj[REALM_SPECIFIC_ENDPOINT] is False

    client = build_client(OBJECT_STORAGE, OBJECT_STORAGE, ctx)
    assert client.base_client.client_level_realm_specific_endpoint_template_enabled is False
    assert OBJECT_STORAGE_ENDPOINT in client.base_client.endpoint


def test_os_endpoint_realm_specific_endpoint_option_as_true():
    ctx = set_up_context(True)
    assert ctx.obj[REALM_SPECIFIC_ENDPOINT] is True

    client = build_client(OBJECT_STORAGE, OBJECT_STORAGE, ctx)
    assert client.base_client.client_level_realm_specific_endpoint_template_enabled is True

    # TODO: check if it's set as the realm-specific endpoint when os introduces the endpoint
    # assert OBJECT_STORAGE_ENDPOINT not in client.base_client.endpoint


def test_iam_command_with_realm_specific_endpoint_in_config():
    result = invoke_iam_command([CLI_RC_FILE_OPTION, CLI_RC_FILE_PATH])
    assert 0 == result.exit_code


def test_iam_command_with_realm_specific_endpoint_option():
    result = invoke_iam_command([REALM_SPECIFIC_ENDPOINT_OPTION])
    assert 0 == result.exit_code


def test_iam_endpoint_realm_specific_endpoint_option_as_none():
    ctx = set_up_context(None, False)
    assert ctx.obj[REALM_SPECIFIC_ENDPOINT] is None

    client = build_client(IAM, IAM, ctx)
    assert client.base_client.client_level_realm_specific_endpoint_template_enabled is None
    assert IAM_ENDPOINT in client.base_client.endpoint


def test_iam_endpoint_realm_specific_endpoint_option_as_false():
    ctx = set_up_context(False, False)
    assert ctx.obj[REALM_SPECIFIC_ENDPOINT] is False

    client = build_client(IAM, IAM, ctx)
    assert client.base_client.client_level_realm_specific_endpoint_template_enabled is False
    assert IAM_ENDPOINT in client.base_client.endpoint


def test_iam_endpoint_realm_specific_endpoint_option_as_true():
    ctx = set_up_context(True, False)
    assert ctx.obj[REALM_SPECIFIC_ENDPOINT] is True

    client = build_client(IAM, IAM, ctx)
    assert client.base_client.client_level_realm_specific_endpoint_template_enabled is True

    # the identity service should use the region-wide endpoint even if the --realm-specific-endpoint
    # option is used, because this feature is not supported by the identity team
    assert IAM_ENDPOINT in client.base_client.endpoint


def set_up_context(realm_specific_endpoint, is_os=True):
    context_obj = {'canned_queries': {}, 'global_command_alias': {}, 'command_sequence_alias': {},
                   'parameter_aliases': {},
                   'settings': {}, 'config_file': 'internal_resources/config', 'default_values_from_file': {},
                   'profile': 'DEFAULT',
                   'cli_rc_file': '~/.oci/oci_cli_rc', 'request_id': None, 'region': None,
                   'endpoint': OBJECT_STORAGE_ENDPOINT if is_os else IAM_ENDPOINT,
                   REALM_SPECIFIC_ENDPOINT: realm_specific_endpoint, 'cert_bundle': None, 'enable_dual_stack': None,
                   'output': 'json', 'query': None, 'raw_output': None, 'generate_full_command_json_input': None,
                   'generate_param_json_input': None, 'debug': None, 'auth': 'api_key', 'auth_purpose': None,
                   'proxy': None,
                   'no_retry': None, 'max_attempts': None, 'input_params_to_complex_types': {}, 'output_type': None,
                   'connection_timeout': None, 'read_timeout': None}
    return Context(cli, parent=None, info_name=cli.name, obj=context_obj)


def invoke_os_command(args=[]):
    return util.invoke_command(['os', 'ns', 'get'] + args)


def invoke_iam_command(args=[]):
    return util.invoke_command(['iam', 'availability-domain', 'list'] + args)
