import importlib
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
async def test_image_create_preserves_start_command_without_ready_command(monkeypatch, asynchronous):
    module = importlib.import_module(
        "novita_sandbox.core.sandbox_async.main" if asynchronous
        else "novita_sandbox.core.sandbox_sync.main"
    )
    sandbox_cls = module.AsyncSandbox if asynchronous else module.Sandbox
    templates = importlib.import_module("novita_sandbox.core")
    template_cls = templates.AsyncTemplate if asynchronous else templates.Template
    captured = []

    def build(builder, *args, **kwargs):
        assert "build_logs" not in kwargs
        captured.append(builder)
        return SimpleNamespace(template_id="built-template")

    monkeypatch.setattr(template_cls, "exists", AsyncMock(return_value=False) if asynchronous else lambda *a, **k: False)
    monkeypatch.setattr(template_cls, "build", AsyncMock(side_effect=build) if asynchronous else build)
    monkeypatch.setattr(sandbox_cls, "_create", AsyncMock(return_value=object()) if asynchronous else lambda **k: object())
    options = dict(image="registry.example.test/team/image:1", build={"cmd":"python app.py", "build_logs":True, "on_build_logs":lambda entry: None}, api_key="synthetic-key")
    if asynchronous:
        await sandbox_cls.create(**options)
    else:
        sandbox_cls.create(**options)
    assert captured[0]._template._start_cmd == "python app.py"
    assert captured[0]._template._ready_cmd == "true"


def test_oci_errors_are_public():
    package = importlib.import_module("novita_sandbox")
    assert issubclass(package.RegistryAuthenticationException, Exception)
    assert issubclass(package.InvalidImageReferenceException, Exception)
