# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

from . import util
from . import test_config_container

import json
import pytest
from tests.util import target_config   # noqa: F401


@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_list_volumes():
    result = invoke(['bv', 'volume', 'list', '--compartment-id', util.COMPARTMENT_ID, '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['bv', 'volume', 'list', '--compartment-id', util.COMPARTMENT_ID, '--limit', '1'])
    util.validate_response(result)
    if result.output != '':
        parsed_result = json.loads(result.output)
        if 'opc-next-page' in parsed_result:
            result = invoke(['bv', 'volume', 'list', '--compartment-id', util.COMPARTMENT_ID, '--page', parsed_result['opc-next-page']])
            util.validate_response(result)


@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_list_instances():
    result = invoke(['compute', 'instance', 'list', '--compartment-id', util.COMPARTMENT_ID, '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['compute', 'instance', 'list', '--compartment-id', util.COMPARTMENT_ID, '--all', '--page-size', '5'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['compute', 'instance', 'list', '--compartment-id', util.COMPARTMENT_ID, '--limit', '10'])
    util.validate_response(result)
    if result.output != '':
        parsed_result = json.loads(result.output)
        if 'opc-next-page' in parsed_result:
            result = invoke(['compute', 'instance', 'list', '--compartment-id', util.COMPARTMENT_ID, '--page', parsed_result['opc-next-page']])
            util.validate_response(result)

    result = invoke(['compute', 'instance', 'list', '--compartment-id', util.COMPARTMENT_ID, '--limit', '10', '--page-size', '1'])
    util.validate_response(result)
    if result.output != '':
        parsed_result = json.loads(result.output)
        if 'opc-next-page' in parsed_result:
            result = invoke(['compute', 'instance', 'list', '--compartment-id', util.COMPARTMENT_ID, '--page', parsed_result['opc-next-page']])
            util.validate_response(result)


@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_list_images():
    result = invoke(['compute', 'image', 'list', '--compartment-id', util.COMPARTMENT_ID, '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['compute', 'image', 'list', '--compartment-id', util.COMPARTMENT_ID, '--all', '--page-size', '5'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['compute', 'image', 'list', '--compartment-id', util.COMPARTMENT_ID, '--limit', '4'])
    util.validate_response(result)
    assert 'opc-next-page' in result.output

    result = invoke(['compute', 'image', 'list', '--compartment-id', util.COMPARTMENT_ID, '--limit', '4', '--page-size', '1'])
    util.validate_response(result)
    assert 'opc-next-page' in result.output


@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_iam_list_users():
    result = invoke_as_admin(['iam', 'user', 'list', '--compartment-id', util.TENANT_ID, '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke_as_admin(['iam', 'user', 'list', '--compartment-id', util.TENANT_ID, '--all', '--page-size', '13'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke_as_admin(['iam', 'user', 'list', '--compartment-id', util.TENANT_ID, '--limit', '5'])
    util.validate_response(result)
    assert len(json.loads(result.output)['data']) == 5
    assert 'opc-next-page' in result.output

    result = invoke_as_admin(['iam', 'user', 'list', '--compartment-id', util.TENANT_ID, '--limit', '5', '--page-size', '13'])
    util.validate_response(result)
    assert len(json.loads(result.output)['data']) == 5
    assert 'opc-next-page' in result.output


@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_iam_list_groups_for_user():
    result = invoke_as_admin(['iam', 'user', 'list-groups', '-c', util.TENANT_ID, '--user-id', util.ADMIN_USER_ID, '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke_as_admin(['iam', 'user', 'list-groups', '-c', util.TENANT_ID, '--user-id', util.ADMIN_USER_ID, '--all', '--page-size', '1'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke_as_admin(['iam', 'user', 'list-groups', '-c', util.TENANT_ID, '--user-id', util.ADMIN_USER_ID, '--limit', '15'])
    util.validate_response(result)

    result = invoke_as_admin(['iam', 'user', 'list-groups', '-c', util.TENANT_ID, '--user-id', util.ADMIN_USER_ID, '--limit', '10', '--page-size', '1'])
    util.validate_response(result)


@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_list_vcns():
    result = invoke(['network', 'vcn', 'list', '-c', util.COMPARTMENT_ID, '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['network', 'vcn', 'list', '-c', util.COMPARTMENT_ID, '--all', '--page-size', '2'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['network', 'vcn', 'list', '-c', util.COMPARTMENT_ID, '--limit', '5'])
    util.validate_response(result)
    if result.output != '':
        parsed_result = json.loads(result.output)
        if 'opc-next-page' in parsed_result:
            result = invoke(['network', 'vcn', 'list', '-c', util.COMPARTMENT_ID, '--page', parsed_result['opc-next-page']])
            util.validate_response(result)

    result = invoke(['network', 'vcn', 'list', '-c', util.COMPARTMENT_ID, '--limit', '5', '--page-size', '1'])
    util.validate_response(result)
    if result.output != '':
        parsed_result = json.loads(result.output)
        if 'opc-next-page' in parsed_result:
            result = invoke(['network', 'vcn', 'list', '-c', util.COMPARTMENT_ID, '--page', parsed_result['opc-next-page']])
            util.validate_response(result)


@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_list_subnet_and_private_ips():
    result = invoke(['network', 'vcn', 'list', '-c', util.COMPARTMENT_ID, '--all'])
    util.validate_response(result)

    if result.output == '':
        pytest.skip('No VCNs in the compartment {}'.format(util.COMPARTMENT_ID))

    vcns = json.loads(result.output)['data']

    subnet = None
    for v in vcns:
        result = invoke(['network', 'subnet', 'list', '-c', util.COMPARTMENT_ID, '--vcn-id', v['id'], '--all'])
        util.validate_response(result)
        if 'data' in result.output:
            subnet = json.loads(result.output)['data'][0]

    if not subnet:
        pytest.skip('No subnets found for any VCN in the compartment {}'.format(util.COMPARTMENT_ID))

    result = invoke(['network', 'private-ip', 'list', '--subnet-id', subnet['id'], '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['network', 'private-ip', 'list', '--subnet-id', subnet['id'], '--all', '--page-size', '1'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['network', 'private-ip', 'list', '--subnet-id', subnet['id'], '--limit', '1'])
    util.validate_response(result)


@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('list_with_all_results')
def test_bucket_list():
    # Grab the Object Storage namespace
    result = invoke(['os', 'ns', 'get'])
    util.validate_response(result)
    namespace = json.loads(result.output)['data']

    result = invoke(['os', 'bucket', 'list', '-c', util.COMPARTMENT_ID, '-ns', namespace, '--all'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['os', 'bucket', 'list', '-c', util.COMPARTMENT_ID, '-ns', namespace, '--all', '--page-size', '15'])
    util.validate_response(result)
    assert 'opc-next-page' not in result.output

    result = invoke(['os', 'bucket', 'list', '-c', util.COMPARTMENT_ID, '-ns', namespace, '--limit', '62'])
    util.validate_response(result)
    assert len(json.loads(result.output)['data']) == 62  # util.ensure_test_data creates many more buckets than this
    assert 'opc-next-page' in result.output

    result = invoke(['os', 'bucket', 'list', '-c', util.COMPARTMENT_ID, '-ns', namespace, '--limit', '83', '--page-size', '13'])
    util.validate_response(result)
    assert len(json.loads(result.output)['data']) == 83
    assert 'opc-next-page' in result.output


def invoke_as_admin(commands, debug=False, ** args):
    if debug is True:
        commands = ['--debug'] + commands

    util.set_admin_pass_phrase()
    result = util.invoke_command_as_admin(commands, ** args)
    util.unset_admin_pass_phrase()

    return result


def invoke(commands, debug=False, ** args):
    if debug is True:
        commands = ['--debug'] + commands

    return util.invoke_command(commands, ** args)
