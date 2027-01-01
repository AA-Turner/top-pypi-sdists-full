"""Skip a test of an optional backend where that backend's package is not installed.

Only the absence of the package itself is a reason to skip. With PyTorch,
Transformers and Numba installed this file changes nothing. What must work
without them is asserted by tests/test_v144_launch_hardening.py and
scripts/smoke_wheel.py, neither of which depends on this rule.
"""

import importlib.util

import pytest

ABSENT = {name for name in ("torch", "transformers", "numba") if importlib.util.find_spec(name) is None}


def _skip_if_absent(outcome):
    error = outcome.excinfo and outcome.excinfo[1]
    if isinstance(error, ImportError) and (error.name or "").partition(".")[0] in ABSENT:
        outcome.force_exception(pytest.skip.Exception(f"requires the optional package {error.name}"))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_setup(item):
    _skip_if_absent((yield))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    _skip_if_absent((yield))
