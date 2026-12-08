# coding: utf-8
# Copyright (c) 2016, 2026, Oracle and/or its affiliates. All rights reserved.
# This software is dual-licensed to you under the Universal Permissive License (UPL) 1.0 as shown at https://oss.oracle.com/licenses/upl or Apache License 2.0 as shown at http://www.apache.org/licenses/LICENSE-2.0. You may choose either license.

from oci_cli.file_filters import BaseFileFilterCollection
from oci_cli.file_filters import SingleTypeFileFilterCollection

import pytest


def test_invalid_filter_type():
    with pytest.raises(RuntimeError):
        SingleTypeFileFilterCollection('dir-root', 'superman')


def test_no_filters():
    filter_collection = SingleTypeFileFilterCollection('dir-root', 'include')
    with pytest.raises(RuntimeError):
        filter_collection.get_action('dir-root/blah.txt')


def test_single_filter_include_with_simple_wildcard():
    single_filter_with_simple_wildcard(BaseFileFilterCollection.INCLUDE, BaseFileFilterCollection.EXCLUDE)


def test_single_filter_exclude_with_simple_wildcard():
    single_filter_with_simple_wildcard(BaseFileFilterCollection.EXCLUDE, BaseFileFilterCollection.INCLUDE)


def single_filter_with_simple_wildcard(filter_type, opposite_filter_type):
    filter_collection = SingleTypeFileFilterCollection('dir-root', filter_type)
    filter_collection.add_filter('*.txt')

    assert filter_type == filter_collection.get_action('dir-root/test.txt')
    assert filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/blah.txt')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/test.txt')
    assert opposite_filter_type == filter_collection.get_action('dir-root/test.pdf')


def test_single_filter_include_with_subfolder_wildcard():
    single_filter_with_subfolder_wildcard(BaseFileFilterCollection.INCLUDE, BaseFileFilterCollection.EXCLUDE)


def test_single_filter_exclude_with_subfolder_wildcard():
    single_filter_with_subfolder_wildcard(BaseFileFilterCollection.EXCLUDE, BaseFileFilterCollection.INCLUDE)


def single_filter_with_subfolder_wildcard(filter_type, opposite_filter_type):
    filter_collection = SingleTypeFileFilterCollection('dir-root', filter_type)
    filter_collection.add_filter('subfolder/subfolder2/*.png')

    assert filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/test.png')
    assert filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/subfolder3/lower-level.png')
    assert opposite_filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/textile.txt')
    assert opposite_filter_type == filter_collection.get_action('dir-root/subfolder/no-match.png')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/test.png')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/subfolder3/lower-level.png')


def test_single_filter_include_with_exact_match():
    single_filter_with_exact_match(BaseFileFilterCollection.INCLUDE, BaseFileFilterCollection.EXCLUDE)


def test_single_filter_exclude_with_exact_match():
    single_filter_with_exact_match(BaseFileFilterCollection.EXCLUDE, BaseFileFilterCollection.INCLUDE)


def single_filter_with_exact_match(filter_type, opposite_filter_type):
    filter_collection = SingleTypeFileFilterCollection('dir-root', filter_type)
    filter_collection.add_filter('my-folder/a-specific-item.zip')

    assert filter_type == filter_collection.get_action('dir-root/my-folder/a-specific-item.zip')
    assert opposite_filter_type == filter_collection.get_action('dir-root/intermediate-folder/my-folder/a-specific-item.zip')
    assert opposite_filter_type == filter_collection.get_action('dir-root/a-specific-item.zip')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/my-folder/a-specific-item.zip')


def test_multiple_filter_include_with_simple_wildcard():
    multiple_filter_with_simple_wildcard(BaseFileFilterCollection.INCLUDE, BaseFileFilterCollection.EXCLUDE)


def test_multiple_filter_exclude_with_simple_wildcard():
    multiple_filter_with_simple_wildcard(BaseFileFilterCollection.EXCLUDE, BaseFileFilterCollection.INCLUDE)


def multiple_filter_with_simple_wildcard(filter_type, opposite_filter_type):
    filter_collection = SingleTypeFileFilterCollection('dir-root', filter_type)
    filter_collection.add_filter('*.txt')
    filter_collection.add_filter('*.pdf')

    assert filter_type == filter_collection.get_action('dir-root/test.txt')
    assert filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/blah.txt')
    assert filter_type == filter_collection.get_action('dir-root/test.pdf')
    assert filter_type == filter_collection.get_action('dir-root/subfolder/test.pdf')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/test.txt')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/blah.txt')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/test.pdf')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/test.pdf')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/test.png')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/subfolder3/lower-level.png')


def test_multiple_filter_include_with_subfolder_wildcard():
    multiple_filter_with_subfolder_wildcard(BaseFileFilterCollection.INCLUDE, BaseFileFilterCollection.EXCLUDE)


def test_multiple_filter_exclude_with_subfolder_wildcard():
    multiple_filter_with_subfolder_wildcard(BaseFileFilterCollection.EXCLUDE, BaseFileFilterCollection.INCLUDE)


def multiple_filter_with_subfolder_wildcard(filter_type, opposite_filter_type):
    filter_collection = SingleTypeFileFilterCollection('dir-root', filter_type)
    filter_collection.add_filter('subfolder/*.bak')
    filter_collection.add_filter('subfolder/subfolder2/*.png')

    assert filter_type == filter_collection.get_action('dir-root/subfolder/include.bak')
    assert filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/subfolder3/include2.bak')
    assert filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/include.png')
    assert filter_type == filter_collection.get_action('dir-root/subfolder/subfolder2/subfolderXYZ/include.png')
    assert opposite_filter_type == filter_collection.get_action('dir-root/subfolder2/not-included.bak')
    assert opposite_filter_type == filter_collection.get_action('dir-root/subfolder/not-included.png')
    assert opposite_filter_type == filter_collection.get_action('dir-root/not-included.bak')
    assert opposite_filter_type == filter_collection.get_action('dir-root/not-included.png')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/include.bak')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/subfolder3/include2.bak')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/include.png')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/subfolder/subfolder2/subfolderXYZ/include.png')


def test_mutiple_filter_include_with_exact_match():
    multiple_filter_with_exact_match(BaseFileFilterCollection.INCLUDE, BaseFileFilterCollection.EXCLUDE)


def test_mutiple_filter_exclude_with_exact_match():
    multiple_filter_with_exact_match(BaseFileFilterCollection.EXCLUDE, BaseFileFilterCollection.INCLUDE)


def multiple_filter_with_exact_match(filter_type, opposite_filter_type):
    filter_collection = SingleTypeFileFilterCollection('dir-root', filter_type)
    filter_collection.add_filter('my-folder/a-specific-item.zip')
    filter_collection.add_filter('only-this-text-file.txt')

    assert filter_type == filter_collection.get_action('dir-root/only-this-text-file.txt')
    assert filter_type == filter_collection.get_action('dir-root/my-folder/a-specific-item.zip')
    assert opposite_filter_type == filter_collection.get_action('dir-root/subfolder/only-this-text-file.txt')
    assert opposite_filter_type == filter_collection.get_action('dir-root/a-specific-item.zip')
    assert opposite_filter_type == filter_collection.get_action('dir-root/my-folder/another-subfolder/a-specific-item.zip')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/only-this-text-file.txt')
    assert opposite_filter_type == filter_collection.get_action('not-dir-root/my-folder/a-specific-item.zip')


def test_other_fnmatch_filters_include():
    other_fnmatch_filters(BaseFileFilterCollection.INCLUDE, BaseFileFilterCollection.EXCLUDE)


def test_other_fnmatch_filters_exclude():
    other_fnmatch_filters(BaseFileFilterCollection.EXCLUDE, BaseFileFilterCollection.INCLUDE)


def other_fnmatch_filters(filter_type, opposite_filter_type):
    # Sanity test for our usage of: https://docs.python.org/3.6/library/fnmatch.html
    filter_collection = SingleTypeFileFilterCollection('the-dir-root', filter_type)
    filter_collection.add_filter('?uperman.txt')
    filter_collection.add_filter('myfolder/[bcm]atman.txt')  # batman, catman, matman
    filter_collection.add_filter('*/[!h]ello.png')  # Any subfolder level, .png file that isn't hello.png

    assert filter_type == filter_collection.get_action('the-dir-root/superman.txt')
    assert filter_type == filter_collection.get_action('the-dir-root/duperman.txt')
    assert filter_type == filter_collection.get_action('the-dir-root/1uperman.txt')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/ssuperman.txt')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/subfolder/superman.txt')

    assert filter_type == filter_collection.get_action('the-dir-root/myfolder/batman.txt')
    assert filter_type == filter_collection.get_action('the-dir-root/myfolder/catman.txt')
    assert filter_type == filter_collection.get_action('the-dir-root/myfolder/matman.txt')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/myfolder/zatman.txt')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/intermediate/myfolder/batman.txt')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/intermediate/myfolder/catman.txt')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/intermediate/myfolder/matman.txt')

    assert filter_type == filter_collection.get_action('the-dir-root/folder/zello.png')
    assert filter_type == filter_collection.get_action('the-dir-root/subfolder/subfolder2/zello.png')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/zello.png')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/hello.png')
    assert opposite_filter_type == filter_collection.get_action('the-dir-root/subfolder/subfolder2/hello.png')
