# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

import oci_cli


def test_camelize_empty_string():
    assert '' == oci_cli.string_utils.camelize('')


def test_camelize_all_lower_case_string():
    assert 'abc' == oci_cli.string_utils.camelize('abc')


def test_camelize_all_caps_string():
    assert 'aBC' == oci_cli.string_utils.camelize('ABC')


def test_camelize_string():
    assert 'quickBrownFox' == oci_cli.string_utils.camelize('quick-brown-fox')
    assert 'quickBrownFox' == oci_cli.string_utils.camelize('quick_brown_fox')
    assert 'quickBrownFox' == oci_cli.string_utils.camelize('quick_Brown_Fox')
    assert 'quickBrownFox' == oci_cli.string_utils.camelize('quick-brown-Fox')


def test_camelize_already_camelized():
    assert 'quickBrownFox' == oci_cli.string_utils.camelize('quickBrownFox')


def test_underscore_empty_string():
    assert '' == oci_cli.string_utils.underscore('')


def test_underscore_all_lower_case_string():
    assert 'abc' == oci_cli.string_utils.underscore('abc')


def test_underscore_camel_string():
    assert 'quick_brown_fox' == oci_cli.string_utils.underscore('quickBrownFox')


def test_underscore_already_underscored_string():
    assert 'quick_brown_fox' == oci_cli.string_utils.underscore('quick_brown_fox')


def test_underscore_snake_string():
    assert 'quick_brown_fox' == oci_cli.string_utils.underscore('quick-brown-fox')
