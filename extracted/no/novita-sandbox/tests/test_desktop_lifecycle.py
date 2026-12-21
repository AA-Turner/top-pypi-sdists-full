from types import SimpleNamespace
from unittest.mock import patch

import pytest

from novita_sandbox import Novita
from novita_sandbox.core import Sandbox
from novita_sandbox.desktop import Sandbox as DesktopSandbox


@pytest.mark.parametrize("auto_pause", [None, False, True])
def test_desktop_beta_create_forwards_legacy_auto_pause(auto_pause):
    captured = []

    def fake_create(cls, **kwargs):
        captured.append(kwargs.get("auto_pause"))
        return SimpleNamespace(
            commands=SimpleNamespace(run=lambda *args, **kwargs: None),
            _wait_and_verify=lambda *args, **kwargs: True,
            _start_xfce4=lambda: None,
            get_host=lambda port: f"{port}.test.invalid",
        )

    options = {"metadata": {"idle_timeout": "60"}}
    if auto_pause is not None:
        options["auto_pause"] = auto_pause

    with patch.object(Sandbox, "_create", classmethod(fake_create)):
        DesktopSandbox.beta_create(**options)
        Novita(api_key="test-key").desktop.beta_create(**options)

    assert captured == [auto_pause, auto_pause]
