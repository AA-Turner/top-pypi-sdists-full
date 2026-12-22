# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates.  All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

import itertools
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import oci
from click.testing import CliRunner
from oci_cli.cli_root import cli
from oci_cli import cli_util
from oci_cli import dynamic_loader

dynamic_loader.load_service('network-firewall')


HEADERS = ['User-Agent', 'Referer', 'X-Forwarded-For']
ACTIONS = [{'name': 'news', 'type': 'PRE_DEFINED_CATEGORY', 'action': 'ALERT'}]


class FakeClient:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        def call(**kwargs):
            self.calls.append((name, kwargs))
            return oci.Response(200, {}, {'ok': True}, None)
        return call


class AurlManualInputTests(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()
        self.tmp = tempfile.TemporaryDirectory(prefix='aurl cli inputs ')
        self.addCleanup(self.tmp.cleanup)
        self.client_patch = patch.object(cli_util, 'build_client', return_value=self.client)
        self.client_patch.start()
        self.addCleanup(self.client_patch.stop)
        self.network_patch = patch.object(socket.socket, 'connect', side_effect=AssertionError('Offline test attempted a network connection'))
        self.network_patch.start()
        self.addCleanup(self.network_patch.stop)

    def invoke(self, args, success=True):
        result = CliRunner().invoke(cli, ['network-firewall'] + args)
        if success:
            self.assertEqual(0, result.exit_code, result.output + str(result.exception))
        else:
            self.assertNotEqual(0, result.exit_code, result.output)
        return result

    def header_args(self, operation):
        args = ['url-filtering-profile', operation, '--network-firewall-policy-id', 'policy-test']
        if operation == 'create':
            args += ['--name', 'profile-test']
        else:
            args += ['--url-filtering-profile-name', 'profile-test', '--force', '--if-match', 'test-etag']
        return args + ['--actions', json.dumps(ACTIONS)]

    def details(self, operation):
        return self.client.calls[-1][1][operation + '_url_filtering_profile_details']

    def write_json(self, value):
        path = Path(self.tmp.name) / 'input with spaces.json'
        path.write_text(json.dumps(value))
        return 'file://' + str(path)

    def test_all_header_combinations_create_and_update(self):
        for operation in ['create', 'update']:
            for size in range(1, 4):
                for values in itertools.combinations(HEADERS, size):
                    with self.subTest(operation=operation, values=values):
                        self.invoke(self.header_args(operation) + ['--log-http-headers', json.dumps(values)])
                        self.assertEqual(list(values), self.details(operation)['logHttpHeaders'])
                        self.assertEqual(ACTIONS, self.details(operation)['actions'])
                        if operation == 'update':
                            self.assertEqual('test-etag', self.client.calls[-1][1]['if_match'])

    def test_header_file_input_create_and_update(self):
        for operation in ['create', 'update']:
            with self.subTest(operation=operation):
                self.invoke(self.header_args(operation) + ['--log-http-headers', self.write_json(HEADERS)])
                self.assertEqual(HEADERS, self.details(operation)['logHttpHeaders'])

    def test_header_from_json_inline_and_file(self):
        for operation in ['create', 'update']:
            for file_input in [False, True]:
                with self.subTest(operation=operation, file_input=file_input):
                    data = {'networkFirewallPolicyId': 'policy-test', 'actions': ACTIONS, 'logHttpHeaders': HEADERS}
                    data['name' if operation == 'create' else 'urlFilteringProfileName'] = 'profile-test'
                    args = ['url-filtering-profile', operation, '--from-json', self.write_json(data) if file_input else json.dumps(data)]
                    if operation == 'update':
                        args += ['--force']
                    self.invoke(args)
                    self.assertEqual(HEADERS, self.details(operation)['logHttpHeaders'])

    def test_omitted_headers_and_explicit_false_preserved(self):
        for operation in ['create', 'update']:
            with self.subTest(operation=operation):
                self.invoke(self.header_args(operation) + ['--is-log-container-page-only', 'false', '--safe-search-enabled', 'false'])
                self.assertNotIn('logHttpHeaders', self.details(operation))
                self.assertIs(False, self.details(operation)['isLogContainerPageOnly'])
                self.assertIs(False, self.details(operation)['safeSearchEnabled'])

    def test_header_malformed_json_rejected_without_client_call(self):
        for operation in ['create', 'update']:
            with self.subTest(operation=operation):
                self.invoke(self.header_args(operation) + ['--log-http-headers', '["User-Agent"'], success=False)
        self.assertFalse(self.client.calls)

    def test_header_param_and_full_input_skeletons(self):
        for operation in ['create', 'update']:
            with self.subTest(operation=operation):
                result = self.invoke(['url-filtering-profile', operation, '--generate-param-json-input', 'log-http-headers'])
                self.assertIsInstance(json.loads(result.output), list)
                result = self.invoke(['url-filtering-profile', operation, '--generate-full-command-json-input'])
                self.assertIsInstance(json.loads(result.output)['logHttpHeaders'], list)
        self.assertFalse(self.client.calls)

    def test_bulk_inline_and_file_are_json_arrays(self):
        data = [{'name': 'bulk-profile', 'actions': ACTIONS, 'logHttpHeaders': HEADERS}]
        for file_input in [False, True]:
            with self.subTest(file_input=file_input):
                self.invoke(['url-filtering-profile', 'bulk-upload', '--network-firewall-policy-id', 'policy-test', '--bulk-upload-url-filtering-profiles-details', self.write_json(data) if file_input else json.dumps(data), '--if-match', 'bulk-etag'])
                name, kwargs = self.client.calls[-1]
                self.assertEqual('bulk_upload_url_filtering_profiles', name)
                self.assertEqual(data, json.loads(kwargs['bulk_upload_url_filtering_profiles_details']))
                self.assertEqual('bulk-etag', kwargs['if_match'])

    def test_bulk_from_json_preserves_array(self):
        data = [{'name': 'bulk-profile', 'actions': ACTIONS}]
        values = {'networkFirewallPolicyId': 'policy-test', 'bulkUploadUrlFilteringProfilesDetails': data}
        self.invoke(['url-filtering-profile', 'bulk-upload', '--from-json', json.dumps(values)])
        self.assertEqual(data, json.loads(self.client.calls[-1][1]['bulk_upload_url_filtering_profiles_details']))

    def test_bulk_invalid_json_and_missing_file_do_not_call_client(self):
        for value in ['[', 'file://' + str(Path(self.tmp.name) / 'missing.json')]:
            with self.subTest(value=value):
                self.invoke(['url-filtering-profile', 'bulk-upload', '--network-firewall-policy-id', 'policy-test', '--bulk-upload-url-filtering-profiles-details', value], success=False)
        self.assertFalse(self.client.calls)

    def test_bulk_skeleton_contains_profile_array(self):
        result = self.invoke(['url-filtering-profile', 'bulk-upload', '--generate-param-json-input', 'bulk-upload-url-filtering-profiles-details'])
        data = json.loads(result.output)
        self.assertIsInstance(data, list)
        self.assertIn('name', data[0])
        self.assertIn('actions', data[0])
        self.assertFalse(self.client.calls)

    def test_security_rule_profile_inputs_create_and_update(self):
        for operation, mode, action in itertools.product(['create', 'update'], ['inline', 'file', 'from-json'], ['ALLOW', 'INSPECT']):
            with self.subTest(operation=operation, mode=mode, action=action):
                condition = {'service': ['web_services'], 'url': ['custom_sites']}
                profiles = {'urlFilteringProfileName': 'aurl_profile'}
                values = {'networkFirewallPolicyId': 'policy-test', 'action': action, 'condition': condition, 'inspectionProfiles': profiles}
                values['name' if operation == 'create' else 'securityRuleName'] = 'aurl_rule'
                args = ['security-rule', operation]
                if action == 'INSPECT':
                    values['inspection'] = 'INTRUSION_PREVENTION'
                if mode == 'from-json':
                    args += ['--from-json', json.dumps(values)]
                else:
                    args += ['--network-firewall-policy-id', 'policy-test', '--name' if operation == 'create' else '--security-rule-name', 'aurl_rule', '--action', action]
                    args += ['--condition', self.write_json(condition) if mode == 'file' else json.dumps(condition)]
                    # Each file must retain its own contents until Click reads it.
                    if mode == 'file':
                        profiles_path = Path(self.tmp.name) / 'profiles.json'
                        profiles_path.write_text(json.dumps(profiles))
                        profiles_input = 'file://' + str(profiles_path)
                    else:
                        profiles_input = json.dumps(profiles)
                    args += ['--inspection-profiles', profiles_input]
                    if action == 'INSPECT':
                        args += ['--inspection', 'INTRUSION_PREVENTION']
                if operation == 'update':
                    args += ['--force', '--if-match', 'rule-etag']
                self.invoke(args)
                kwargs = self.client.calls[-1][1]
                details = kwargs[operation + '_security_rule_details']
                self.assertEqual(condition, details['condition'])
                self.assertEqual(profiles, details['inspectionProfiles'])
                self.assertEqual(action, details['action'])
                if action == 'INSPECT':
                    self.assertEqual('INTRUSION_PREVENTION', details['inspection'])
                if operation == 'update':
                    self.assertEqual('rule-etag', kwargs['if_match'])

    def test_decryption_rule_extended_condition_inputs(self):
        for operation, mode, action in itertools.product(['create', 'update'], ['inline', 'file', 'from-json'], ['NO_DECRYPT', 'DECRYPT']):
            with self.subTest(operation=operation, mode=mode, action=action):
                condition = {'services': ['web_services'], 'url': ['custom_sites'], 'predefinedUrlCategory': ['news']}
                values = {'networkFirewallPolicyId': 'policy-test', 'action': action, 'condition': condition}
                values['name' if operation == 'create' else 'decryptionRuleName'] = 'category_rule'
                if action == 'DECRYPT':
                    values.update(decryptionProfile='forward_proxy_profile', secret='forward_proxy_secret')
                args = ['decryption-rule', operation]
                if mode == 'from-json':
                    args += ['--from-json', json.dumps(values)]
                else:
                    args += ['--network-firewall-policy-id', 'policy-test', '--name' if operation == 'create' else '--decryption-rule-name', 'category_rule', '--action', action, '--condition', self.write_json(condition) if mode == 'file' else json.dumps(condition)]
                    if action == 'DECRYPT':
                        args += ['--decryption-profile', 'forward_proxy_profile', '--secret', 'forward_proxy_secret']
                if operation == 'update':
                    args += ['--force', '--if-match', 'rule-etag']
                self.invoke(args)
                kwargs = self.client.calls[-1][1]
                details = kwargs[operation + '_decryption_rule_details']
                self.assertEqual(condition, details['condition'])
                self.assertEqual(action, details['action'])
                if action == 'DECRYPT':
                    self.assertEqual('forward_proxy_profile', details['decryptionProfile'])
                    self.assertEqual('forward_proxy_secret', details['secret'])
                if operation == 'update':
                    self.assertEqual('rule-etag', kwargs['if_match'])

    def test_rule_bulk_preserves_aurl_fields(self):
        rules = {
            'security-rule': {'name': 'aurl_rule', 'action': 'INSPECT', 'inspection': 'INTRUSION_PREVENTION', 'condition': {'service': ['web_services']}, 'inspectionProfiles': {'urlFilteringProfileName': 'aurl_profile'}},
            'decryption-rule': {'name': 'category_rule', 'action': 'DECRYPT', 'condition': {'services': ['web_services'], 'url': ['custom_sites'], 'predefinedUrlCategory': ['news']}, 'decryptionProfile': 'forward_proxy_profile', 'secret': 'forward_proxy_secret'},
        }
        for group, mode in itertools.product(rules, ['inline', 'file', 'from-json']):
            with self.subTest(group=group, mode=mode):
                details = [rules[group]]
                parameter = 'bulk-upload-' + group + 's-details'
                args = [group, 'bulk-upload']
                if mode == 'from-json':
                    key = 'bulkUpload' + ''.join(word.title() for word in group.split('-')) + 'sDetails'
                    args += ['--from-json', json.dumps({'networkFirewallPolicyId': 'policy-test', key: details})]
                else:
                    args += ['--network-firewall-policy-id', 'policy-test', '--' + parameter, self.write_json(details) if mode == 'file' else json.dumps(details)]
                self.invoke(args + ['--if-match', 'bulk-etag'])
                kwargs = self.client.calls[-1][1]
                self.assertEqual(details, json.loads(kwargs[parameter.replace('-', '_')]))
                self.assertEqual('bulk-etag', kwargs['if_match'])

    def test_rule_json_skeletons_expose_aurl_fields(self):
        for operation in ['create', 'update']:
            result = self.invoke(['security-rule', operation, '--generate-param-json-input', 'inspection-profiles'])
            self.assertIn('urlFilteringProfileName', json.loads(result.output))
            result = self.invoke(['decryption-rule', operation, '--generate-param-json-input', 'condition'])
            self.assertTrue({'services', 'url', 'predefinedUrlCategory'}.issubset(json.loads(result.output)))
        for group in ['security-rule', 'decryption-rule']:
            result = self.invoke([group, 'bulk-upload', '--generate-param-json-input', 'bulk-upload-' + group + 's-details'])
            item = json.loads(result.output)[0]
            if group == 'security-rule':
                self.assertIn('urlFilteringProfileName', item['inspectionProfiles'])
            else:
                self.assertTrue({'services', 'url', 'predefinedUrlCategory'}.issubset(item['condition']))
        self.assertFalse(self.client.calls)

    def test_existing_bulk_file_inputs_still_expand(self):
        for group, plural in [('application', 'applications'), ('application-group', 'application-groups'), ('address-list', 'address-lists'), ('service-list', 'service-lists'), ('service', 'services'), ('security-rule', 'security-rules'), ('decryption-rule', 'decryption-rules'), ('mapped-secret', 'mapped-secrets'), ('decryption-profile', 'decryption-profiles'), ('url-list', 'url-lists'), ('tunnel-inspection-rule', 'tunnel-inspection-rules'), ('nat-rule', 'nat-rules')]:
            with self.subTest(group=group):
                data = [{'name': 'existing-component'}]
                discriminators = {'application': {'type': 'ICMP'}, 'service': {'type': 'TCP_SERVICE'}, 'mapped-secret': {'source': 'OCI_VAULT', 'type': 'SSL_FORWARD_PROXY'}, 'decryption-profile': {'type': 'SSL_FORWARD_PROXY'}, 'tunnel-inspection-rule': {'protocol': 'VXLAN'}, 'nat-rule': {'type': 'NATV4'}}
                data[0].update(discriminators.get(group, {}))
                key = 'bulk-upload-' + plural + '-details'
                self.invoke([group, 'bulk-upload', '--network-firewall-policy-id', 'policy-test', '--' + key, self.write_json(data)])
                self.assertEqual(data, json.loads(self.client.calls[-1][1][key.replace('-', '_')]))


if __name__ == '__main__':
    unittest.main(verbosity=2)
