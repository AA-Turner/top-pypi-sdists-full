import os

import pytest


def pytest_addoption(parser):
    parser.addoption("--ams-v2-entry-url", default=None, help="Explicit owned loopback V2 target")
    parser.addoption("--ams-v2-entry-origin", default=None, help="Exact approved Origin for the owned V2 target")
    parser.addoption("--appointments-live", action="store_true", help="Select owned DEV write pilot")
    parser.addoption("--session-live", action="store_true", help="Select session connectivity smoke")
    parser.addoption("--rppg-live", action="store_true", help="Select rPPG connectivity smoke")
    parser.addoption("--ehr-live", action="store_true", help="Select owned EHR record readback smoke")
    parser.addoption("--graph-live", action="store_true", help="Select configured Graph reference lookup smoke")
    parser.addoption("--vitals-live", action="store_true", help="Select owned Vitals write/readback smoke")
    parser.addoption("--telehealth-live", action="store_true", help="Select configured Telehealth channel/token smoke")
    parser.addoption("--dependents-live", action="store_true", help="Select owned dependent lifecycle smoke")
    parser.addoption("--intake-live", action="store_true", help="Select owned intake storage/readback smoke")
    parser.addoption("--practitioner-live", action="store_true", help="Select owned practitioner profile smoke")
    parser.addoption("--fieldagent-live", action="store_true", help="Select owned field-agent onboarding smoke")
    parser.addoption("--mcp-live", action="store_true", help="Select configured MCP patient-read smoke")
    parser.addoption("--m2m-live", action="store_true", help="Select owned TenantAdmin M2M token lifecycle")


def pytest_collection_modifyitems(config, items):
    """Live tests are selected by the `live` marker, never by their names.

    CI runs `-m 'not live'`. A test in a default-discovered `test_*live*.py` module without the
    marker would run in the pull request lane, so fail collection instead of letting it slip
    through. Native live modules such as `ehr_live.py` are not discovered by default: the launcher
    runs them explicitly, so they are out of the guard's reach.
    """
    unmarked = [
        item.nodeid
        for item in items
        if item.path.name.startswith("test_")
        and "live" in item.path.stem.lower()
        and item.get_closest_marker("live") is None
    ]
    if unmarked:
        raise pytest.UsageError("Tests in *live* modules must be marked @pytest.mark.live: " + ", ".join(unmarked))


@pytest.fixture
def child_env():
    """Environment for a child Python process started by a test.

    Keeps the parent's operating-system variables (Windows cannot initialise its network
    stack, and Python fails with WinError 10106, when SYSTEMROOT is missing) but drops every
    HC_* setting, so a developer's own live configuration cannot leak into a test that
    expects an unconfigured run.
    """

    def build(**overrides):
        env = {key: value for key, value in os.environ.items() if not key.startswith("HC_")}
        env.update(overrides)
        return env

    return build
