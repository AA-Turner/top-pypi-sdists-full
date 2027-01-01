# -*- coding: utf-8 -*-
"""A Rust panic fails one call as a RuntimeError, never the process (#12612).

The release profile unwinds and every entry point of the binding runs under a
`catch_unwind` backstop, so a panic in the core reaches Python as an ordinary
`Exception` (what the engine's call sites catch), not pyo3's `PanicException`
(a `BaseException`), and never aborts the interpreter.
"""

import pytest

from words2num2 import _rust, words2num_sentence


def test_a_panic_is_a_runtime_error():
    with pytest.raises(RuntimeError, match="internal error"):
        _rust._panic_for_test()


def test_a_panic_is_caught_by_except_exception():
    caught = None
    try:
        _rust._panic_for_test()
    except Exception as e:  # noqa: BLE001 - the engine's own catch
        caught = e
    assert isinstance(caught, RuntimeError)


def test_the_module_still_works_after_a_panic():
    with pytest.raises(RuntimeError):
        _rust._panic_for_test()
    assert words2num_sentence("twenty five") == "25"
