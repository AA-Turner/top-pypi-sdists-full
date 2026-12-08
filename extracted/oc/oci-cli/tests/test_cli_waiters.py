# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

from . import util
from . import test_config_container

import json
import services.core.src.oci_cli_virtual_network as oci_cli_virtual_network

import pytest

from tests.util import target_profile_region   # noqa: F401
from tests.util import target_config   # noqa: F401


@pytest.mark.slow
@pytest.mark.usefixtures("target_profile_region", "target_config")
@test_config_container.RecordReplayWithNoClickContext('cli_waiters')
def test_wait_for_instance_launch():

    vcn_ocid = None
    subnet_ocid = None
    instance_ocid = None

    try:
        vcn_name = util.random_name('cli_test_json_skeleton')
        cidr_block = "10.0.0.0/16"
        vcn_dns_label = util.random_name('vcn', insert_underscore=False)

        result = invoke([
            'network', 'vcn', 'create',
            '--compartment-id', util.COMPARTMENT_ID,
            '--display-name', vcn_name,
            '--cidr-block', cidr_block,
            '--dns-label', vcn_dns_label,
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        vcn_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        subnet_name = util.random_name('cli_test_compute_subnet')
        subnet_dns_label = util.random_name('subnet', insert_underscore=False)

        result = invoke([
            'network', 'subnet', 'create',
            '--compartment-id', util.COMPARTMENT_ID,
            '--availability-domain', util.availability_domain(),
            '--display-name', subnet_name,
            '--vcn-id', vcn_ocid,
            '--cidr-block', cidr_block,
            '--dns-label', subnet_dns_label,
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        subnet_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        image_id = util.oracle_linux_image()
        shape = 'VM.Standard3.Flex'
        hostname_label = util.random_name('bminstance', insert_underscore=False)
        private_ip = '10.0.0.15'

        result = invoke([
            'compute', 'instance', 'launch',
            '--compartment-id', util.COMPARTMENT_ID,
            '--availability-domain', util.availability_domain(),
            '--subnet-id', subnet_ocid,
            '--image-id', image_id,
            '--shape', shape,
            '--hostname-label', hostname_label,
            '--private-ip', private_ip,
            '--wait-for-state', 'RUNNING',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        instance_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'RUNNING'

        result = invoke(['compute', 'instance', 'get', '--instance-id', instance_ocid])
        util.validate_response(result)
        parsed_result = json.loads(result.output)
        assert parsed_result['data']['lifecycle-state'] == 'RUNNING'
    finally:
        if instance_ocid:
            result = invoke(['compute', 'instance', 'terminate', '--instance-id', instance_ocid, '--force'])
            util.validate_response(result, json_response_expected=False)
            util.wait_until(['compute', 'instance', 'get', '--instance-id', instance_ocid], 'TERMINATED',
                            max_wait_seconds=1200, succeed_if_not_found=True)

        if subnet_ocid:
            result = invoke(['network', 'subnet', 'delete', '--subnet-id', subnet_ocid, '--force', '--wait-for-state', 'TERMINATED'])
            util.validate_response(result, json_response_expected=False)

        if vcn_ocid:
            result = util.invoke_command(['network', 'vcn', 'delete', '--vcn-id', vcn_ocid, '--force', '--wait-for-state', 'TERMINATED'])
            util.validate_response(result, json_response_expected=False)


@pytest.mark.slow
@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('cli_waiters')
def test_wait_for_block_volumes():
    volume_id = None
    volume_backup_id = None

    try:
        result = invoke([
            'bv', 'volume', 'create',
            '--availability-domain', util.availability_domain(),
            '-c', util.COMPARTMENT_ID,
            '--display-name', 'testVolWithWaiters',
            '--size-in-gbs', '50',
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        volume_id = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        result = invoke(['bv', 'volume', 'get', '--volume-id', volume_id])
        util.validate_response(result)
        parsed_result = json.loads(result.output)
        assert parsed_result['data']['lifecycle-state'] == 'AVAILABLE'

        result = invoke([
            'bv', 'backup', 'create',
            '--volume-id', volume_id,
            '--display-name', 'testVolBackupWithWaiters',
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        volume_backup_id = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        result = invoke(['bv', 'backup', 'get', '--volume-backup-id', volume_backup_id])
        util.validate_response(result)
        parsed_result = json.loads(result.output)
        assert parsed_result['data']['lifecycle-state'] == 'AVAILABLE'
    finally:
        if volume_backup_id:
            result = invoke(['bv', 'backup', 'delete', '--volume-backup-id', volume_backup_id, '--force', '--wait-for-state', 'TERMINATED', '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS])
            util.validate_response(result, json_response_expected=False)

        if volume_id:
            result = invoke(['bv', 'volume', 'delete', '--volume-id', volume_id, '--force', '--wait-for-state', 'TERMINATED', '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS])
            util.validate_response(result, json_response_expected=False)


@pytest.mark.slow
@pytest.mark.usefixtures("target_config")
@test_config_container.RecordReplayWithNoClickContext('cli_waiters')
def test_wait_for_vcn_and_subresources():
    vcn_ocid = None
    security_list_ocid = None
    dhcp_options_ocid = None
    internet_gateway_ocid = None
    route_table_ocid = None

    try:
        vcn_name = util.random_name('cli_test_json_skeleton')
        cidr_block = "10.0.0.0/16"
        vcn_dns_label = util.random_name('vcn', insert_underscore=False)
        result = invoke([
            'network', 'vcn', 'create',
            '--compartment-id', util.COMPARTMENT_ID,
            '--display-name', vcn_name,
            '--cidr-block', cidr_block,
            '--dns-label', vcn_dns_label,
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        vcn_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        sl_name = util.random_name('cli_test_security_list')
        egress_rules = util.remove_outer_quotes(oci_cli_virtual_network.virtualnetwork_cli_extended.network_create_security_list_egress_security_rules_example)
        ingress_rules = util.remove_outer_quotes(oci_cli_virtual_network.virtualnetwork_cli_extended.network_create_security_list_ingress_security_rules_example)
        result = invoke([
            'network', 'security-list', 'create',
            '--compartment-id', util.COMPARTMENT_ID,
            '--display-name', sl_name,
            '--vcn-id', vcn_ocid,
            '--egress-security-rules', egress_rules,
            '--ingress-security-rules', ingress_rules,
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        security_list_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        dhcp_options_name = util.random_name('cli_test_dhcp_options')
        options = util.remove_outer_quotes(oci_cli_virtual_network.virtualnetwork_cli_extended.network_create_dhcp_options_options_example)
        result = invoke([
            'network', 'dhcp-options', 'create',
            '--compartment-id', util.COMPARTMENT_ID,
            '--vcn-id', vcn_ocid,
            '--display-name', dhcp_options_name,
            '--options', options,
            '--wait-for-state', 'AVAILABLE'
        ])
        util.validate_response(result, json_response_expected=False)
        dhcp_options_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        ig_name = util.random_name('cli_test_ig')
        result = invoke([
            'network', 'internet-gateway', 'create',
            '--compartment-id', util.COMPARTMENT_ID,
            '--is-enabled', "False",
            '--display-name', ig_name,
            '--vcn-id', vcn_ocid,
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        internet_gateway_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'

        rt_name = util.random_name('cli_test_route_table')
        rules = util.remove_outer_quotes(oci_cli_virtual_network.virtualnetwork_cli_extended.network_create_route_table_route_rules_example.format(ig_id=internet_gateway_ocid))
        result = invoke([
            'network', 'route-table', 'create',
            '--compartment-id', util.COMPARTMENT_ID,
            '--display-name', rt_name,
            '--vcn-id', vcn_ocid,
            '--route-rules', rules,
            '--wait-for-state', 'AVAILABLE',
            '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS
        ])
        util.validate_response(result, json_response_expected=False)
        route_table_ocid = util.get_json_from_mixed_string(result.output)['data']['id']
        assert util.get_json_from_mixed_string(result.output)['data']['lifecycle-state'] == 'AVAILABLE'
    finally:
        if security_list_ocid:
            result = invoke(['network', 'security-list', 'delete', '--security-list-id', security_list_ocid, '--force', '--wait-for-state', 'TERMINATED', '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS])
            util.validate_response(result, json_response_expected=False)

        if dhcp_options_ocid:
            result = invoke(['network', 'dhcp-options', 'delete', '--dhcp-id', dhcp_options_ocid, '--force', '--wait-for-state', 'TERMINATED', '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS])
            util.validate_response(result, json_response_expected=False)

        if route_table_ocid:
            result = invoke(['network', 'route-table', 'delete', '--rt-id', route_table_ocid, '--force', '--wait-for-state', 'TERMINATED', '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS])
            util.validate_response(result, json_response_expected=False)

        if internet_gateway_ocid:
            result = invoke(['network', 'internet-gateway', 'delete', '--ig-id', internet_gateway_ocid, '--force', '--wait-for-state', 'TERMINATED', '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS])
            util.validate_response(result, json_response_expected=False)

        if vcn_ocid:
            result = util.invoke_command(['network', 'vcn', 'delete', '--vcn-id', vcn_ocid, '--force', '--wait-for-state', 'TERMINATED', '--wait-interval-seconds', util.WAIT_INTERVAL_SECONDS])
            util.validate_response(result, json_response_expected=False)


def invoke(commands, debug=False, **args):
    if debug is True:
        commands = ['--debug'] + commands

    return util.invoke_command(commands, **args)
