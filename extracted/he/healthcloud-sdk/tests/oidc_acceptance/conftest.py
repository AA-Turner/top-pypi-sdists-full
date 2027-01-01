"""Explicit owned-provider references; infrastructure is provisioned outside pytest."""

from pathlib import Path
from urllib.parse import urlsplit

import pytest


def pytest_addoption(parser):
    parser.addoption("--patient-oidc-fixture-url", help="Owned local Keycloak origin, never DEV")
    parser.addoption("--patient-oidc-fixture-password-file", type=Path, help="Absolute private synthetic password file")


@pytest.fixture
def owned_oidc(request):
    base = request.config.getoption("--patient-oidc-fixture-url")
    if base is None:
        pytest.skip("Requires a separately provisioned owned local Keycloak public-client fixture")
    parsed = urlsplit(base)
    assert parsed.scheme == "http" and parsed.hostname == "127.0.0.1" and parsed.port
    assert parsed.path in {"", "/"} and not parsed.query and not parsed.fragment and not parsed.username
    password_file = request.config.getoption("--patient-oidc-fixture-password-file")
    assert password_file and password_file.is_absolute()
    password = password_file.read_text().strip()
    assert len(password) >= 16
    return base.rstrip("/"), password
