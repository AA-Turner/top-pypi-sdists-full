# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

import json
import os
import pytest
import yaml

from . import test_config_container
from . import util
from tests.util import target_config   # noqa: F401


CASSETTE_LIBRARY_DIR = 'tests/fixtures/cassettes'
CRUD_VOLUME_CASSETTE = 'test_raw_request_test_crud_volume_via_raw_request.yml'


@pytest.mark.usefixtures("target_config")
def test_list_volumes_via_raw_request(blockstorage_client):
    endpoint = _raw_request_endpoint(blockstorage_client)
    with test_config_container.create_vcr().use_cassette('test_raw_request_test_list_volumes_via_raw_request.yml'):
        result = invoke([
            'raw-request',
            '--target-uri', '{}/volumes?compartmentId={}'.format(endpoint, util.COMPARTMENT_ID),
            '--http-method', 'GET'
        ])
        assert result.exit_code == 0
        parsed_result = json.loads(result.output)

        assert parsed_result['status'] == '200 OK'
        assert parsed_result['headers']
        assert 'opc-request-id' in parsed_result['headers'] and parsed_result['headers']['opc-request-id']
        assert isinstance(parsed_result['data'], list)


@pytest.mark.usefixtures("target_config")
def test_crud_volume_via_raw_request(blockstorage_client):
    endpoint = _raw_request_endpoint(blockstorage_client)
    with test_config_container.create_vcr().use_cassette(CRUD_VOLUME_CASSETTE):
        create_volume_details = {
            'compartmentId': util.COMPARTMENT_ID,
            'availabilityDomain': _availability_domain(CRUD_VOLUME_CASSETTE)
        }

        result = invoke([
            'raw-request',
            '--target-uri', '{}/volumes'.format(endpoint),
            '--request-body', json.dumps(create_volume_details),
            '--http-method', 'POST'
        ])
        assert result.exit_code == 0
        parsed_result = json.loads(result.output)

        assert parsed_result['status'] == '200 OK'
        assert parsed_result['headers']
        assert 'opc-request-id' in parsed_result['headers'] and parsed_result['headers']['opc-request-id']
        assert parsed_result['data']['id']
        assert parsed_result['data']['lifecycleState']
        assert parsed_result['data']['availabilityDomain'] == create_volume_details['availabilityDomain']

        volume_id = parsed_result['data']['id']

        get_command = [
            'raw-request',
            '--target-uri', '{}/volumes/{}'.format(endpoint, volume_id),
            '--http-method', 'GET'
        ]
        util.wait_until(get_command, 'AVAILABLE', state_property_name='lifecycleState')

        update_volume_details = {
            'displayName': 'CliRawRequestTest'
        }
        result = invoke([
            'raw-request',
            '--target-uri', '{}/volumes/{}'.format(endpoint, volume_id),
            '--request-body', json.dumps(update_volume_details),
            '--http-method', 'PUT'
        ])
        assert result.exit_code == 0
        parsed_result = json.loads(result.output)

        assert parsed_result['status'] == '200 OK'
        assert parsed_result['headers']
        assert 'opc-request-id' in parsed_result['headers'] and parsed_result['headers']['opc-request-id']
        assert parsed_result['data']['id'] == volume_id
        assert parsed_result['data']['lifecycleState'] == 'AVAILABLE'
        assert parsed_result['data']['displayName'] == update_volume_details['displayName']

        result = invoke([
            'raw-request',
            '--target-uri', '{}/volumes/{}'.format(endpoint, volume_id),
            '--http-method', 'DELETE'
        ])
        assert result.exit_code == 0
        parsed_result = json.loads(result.output)

        assert parsed_result['status'].startswith('204')
        assert not parsed_result['data']
        assert 'opc-request-id' in parsed_result['headers'] and parsed_result['headers']['opc-request-id']


@pytest.mark.usefixtures("target_config")
def test_bad_input_returns_response(compute_client):
    endpoint = _raw_request_endpoint(compute_client)
    with test_config_container.create_vcr().use_cassette('test_raw_request_test_bad_input_returns_response.yml'):
        result = invoke([
            'raw-request',
            '--target-uri', '{}/instances'.format(endpoint),
            '--request-body', json.dumps({}),
            '--http-method', 'POST'
        ])

        # Based on the intent of the command, even though the service returned an error from a command execution
        # perspective we report success since the command did successfully call the URI and received a response
        assert result.exit_code == 0

        parsed_result = json.loads(result.output)
        assert parsed_result['status'].startswith('400')
        assert parsed_result['headers']
        assert 'opc-request-id' in parsed_result['headers'] and parsed_result['headers']['opc-request-id']
        assert parsed_result['data']
        assert 'code' in parsed_result['data'] and parsed_result['data']['code']
        assert 'message' in parsed_result['data'] and parsed_result['data']['message']


@pytest.mark.usefixtures("target_config")
def test_bad_url_returns_non_zero_exit_code():
    with test_config_container.create_vcr().use_cassette('test_raw_request_test_bad_url_returns_non_zero_exit_code.yml'):
        result = invoke([
            'raw-request',
            '--target-uri', 'not-a-valid-url',
            '--http-method', 'GET'
        ])
        assert result.exit_code != 0


def invoke(commands, debug=False, ** args):
    if debug is True:
        commands = ['--debug'] + commands

    return util.invoke_command(commands, ** args)


def _raw_request_endpoint(client):
    # SDK clients may keep option tokens such as {dualStack?...} in base_client.endpoint.
    # This mirrors the SDK request path, which resolves those tokens before building the final URL.
    return client.base_client.handle_service_params_in_endpoint({}, {}, [])


def _availability_domain(cassette_name):
    if test_config_container.using_vcr_with_mock_responses():
        return _availability_domain_from_cassette(cassette_name)
    return util.availability_domain()


def _availability_domain_from_cassette(cassette_name):
    cassette_path = os.path.join(CASSETTE_LIBRARY_DIR, cassette_name)
    with open(cassette_path) as cassette_file:
        cassette = yaml.safe_load(cassette_file)

    for interaction in cassette.get('interactions', []):
        request_body = interaction.get('request', {}).get('body')
        if not request_body:
            continue
        try:
            availability_domain = json.loads(request_body).get('availabilityDomain')
        except ValueError:
            continue
        if availability_domain:
            return availability_domain

    raise AssertionError('Unable to derive availability domain from cassette: {}'.format(cassette_name))
