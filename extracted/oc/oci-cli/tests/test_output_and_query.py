# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

from . import util
import json
import pytest
from tests.util import target_config   # noqa: F401


@pytest.mark.usefixtures("target_config")
def temp_disable_test_default_output_format_is_json():
    params = [
        'iam', 'region', 'list'
    ]

    result = invoke(params)
    util.validate_response(result)


@pytest.mark.usefixtures("target_config")
def test_table_output_format():
    params = [
        'iam', 'region', 'list',
        '--output', 'table'
    ]

    result = invoke(params)
    validate_table(result, 2)


@pytest.mark.usefixtures("target_config")
def test_basic_query_param():
    params = [
        'iam', 'region', 'list',
        '--query', 'data[0:1]',
        '--output', 'json'
    ]

    result = invoke(params)
    json_result = json.loads(result.output)
    assert len(json_result) == 1


@pytest.mark.usefixtures("target_config")
def test_table_from_primitive_service_response():
    params = [
        'os', 'ns', 'get',
        '--output', 'table'
    ]

    result = invoke(params)

    assert 'Column1' in result.output

    validate_table(result, 1)


@pytest.mark.usefixtures("target_config")
def test_table_from_primitive_query_response():
    params = [
        'os', 'ns', 'get',
        '--query', 'data',
        '--output', 'table'
    ]

    result = invoke(params)

    assert 'Column1' in result.output

    validate_table(result, 1)


@pytest.mark.usefixtures("target_config")
def test_table_from_service_response_with_list_of_objects():
    params = [
        'os', 'bucket', 'list',
        '-ns', util.NAMESPACE,
        '-c', util.COMPARTMENT_ID,
        '--output', 'table'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)

    validate_table(result)


@pytest.mark.usefixtures("target_config")
def test_table_from_query_response_with_list_of_objects():
    params = [
        'os', 'bucket', 'list',
        '-ns', util.NAMESPACE,
        '-c', util.COMPARTMENT_ID,
        '--output', 'table',
        '--query', 'data[*].{name:name, namespace: namespace}'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)

    validate_table(result, 2)


@pytest.mark.usefixtures("target_config")
def test_table_from_service_response_with_single_object():
    params = [
        'iam', 'user', 'get',
        '--user-id', util.ADMIN_USER_ID,
        '--output', 'table',
        '--profile', 'ADMIN'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)

    validate_table(result)


@pytest.mark.usefixtures("target_config")
def test_table_from_query_response_with_single_object():
    params = [
        'os', 'bucket', 'list',
        '-ns', util.NAMESPACE,
        '-c', util.COMPARTMENT_ID,
        '--output', 'table',
        '--query', 'data[0]'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)

    validate_table(result)


@pytest.mark.usefixtures("target_config")
def test_table_from_query_response_with_list_of_lists():
    params = [
        'os', 'bucket', 'list',
        '-ns', util.NAMESPACE,
        '-c', util.COMPARTMENT_ID,
        '--output', 'table',
        '--query', 'data[*].[name, namespace]'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)
    assert 'Column1' in result.output
    assert 'Column2' in result.output

    validate_table(result, 2)


@pytest.mark.usefixtures("target_config")
def test_table_output_includes_next_page_token():
    params = [
        'os', 'bucket', 'list',
        '-ns', util.NAMESPACE,
        '-c', util.COMPARTMENT_ID,
        '--output', 'table',
        '--limit', '1'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)
    assert 'opc-next-page' in result.output

    validate_table(result)


@pytest.mark.usefixtures("target_config")
def test_invalid_query_returns_error():
    params = [
        'os', 'bucket', 'list',
        '-ns', util.NAMESPACE,
        '-c', util.COMPARTMENT_ID,
        '--output', 'table',
        '--query', 'data[}]{'
    ]

    result = invoke(params)
    assert result.exit_code != 0
    assert 'ParseError:' in result.output


@pytest.mark.usefixtures("target_config")
def test_empty_query_output_returns_message():
    params = [
        'os', 'bucket', 'list',
        '-ns', util.NAMESPACE,
        '-c', util.COMPARTMENT_ID,
        '--output', 'table',
        '--query', 'foo'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)
    assert "Query returned empty result, no output to show." in result.output


@pytest.mark.usefixtures("target_config")
def test_raw_output_option():
    params = [
        'os', 'ns', 'get', '--query', 'data'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)
    assert result.output.strip().startswith('"')
    assert result.output.strip().endswith('"')

    params = [
        'os', 'ns', 'get', '--query', 'data', '--raw-output'
    ]

    result = invoke(params)
    util.validate_response(result, json_response_expected=False)
    assert not result.output.strip().startswith('"')
    assert not result.output.strip().endswith('"')


def invoke(params, debug=False, ** args):
    commands = params

    if debug is True:
        commands = ['--debug'] + commands

    return util.invoke_command(commands, ** args)


def validate_table(output, number_of_columns=None):
    # Table assertions need the command's stdout, not the merged CliRunner output.
    output = util.get_result_stdout(output) if hasattr(output, 'output') else output
    assert output.startswith('+---')

    if number_of_columns:
        col_count = output.splitlines()[0].count('+') - 1
        assert col_count == number_of_columns
