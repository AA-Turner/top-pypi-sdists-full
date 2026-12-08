# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates.
#
# This software is dual-licensed to you under the Universal Permissive License
# (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl and Apache License
# 2.0 as shown at https://www.apache.org/licenses/LICENSE-2.0. You may choose
# either license.
#
# If you elect to accept the software under the Apache License, Version 2.0,
# the following applies:
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import pytest

from . import test_json_skeleton_command_coverage as coverage


@pytest.mark.parametrize('existing', [
    None,
    b'',
    b'fn, function, update, archive-function',
    b'fn, function, update, archive-function\n',
    b'fn, function, update, archive-function\r\n',
    b'fn, function, update, archive-function\n\n',
])
@pytest.mark.parametrize('failed_commands', [
    [],
    [['data-safe', 'registration-policy', 'create']],
    [['data-safe', 'registration-policy', 'create'], ['queue', 'queue-admin', 'queue', 'update']],
])
def test_append_failed_commands_preserves_entries(tmpdir, monkeypatch, existing, failed_commands):
    ignore_file = tmpdir.join('json_ignore_command_list.txt')
    if existing is not None:
        ignore_file.write_binary(existing)
    monkeypatch.setattr(coverage, 'IGNORE_COMMANDS_LOCATION', str(ignore_file))

    coverage.append_failed_commands_to_file(failed_commands)

    contents = ignore_file.read_binary()
    original = existing or b''
    assert contents[:len(original)] == original
    if not failed_commands:
        assert contents == original
    else:
        expected_lines = original.decode('ascii').splitlines()
        expected_lines.extend(', '.join(command) for command in failed_commands)
        assert contents.decode('ascii').splitlines() == expected_lines
        assert contents.endswith(b'\n')
