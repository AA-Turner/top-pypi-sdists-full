import importlib
from http import HTTPStatus
from unittest.mock import AsyncMock

import pytest

from novita_sandbox.core.api.client.models.error import Error
from novita_sandbox.core.api.client.types import Response


@pytest.mark.asyncio
@pytest.mark.parametrize("asynchronous", [False, True])
@pytest.mark.parametrize("status", [401, 500])
async def test_get_raises_for_parsed_api_errors(monkeypatch, asynchronous, status):
    module = importlib.import_module(
        "novita_sandbox.core.template_async.main" if asynchronous
        else "novita_sandbox.core.template_sync.main"
    )
    response = Response(status_code=HTTPStatus(status), content=b'', headers={},
                        parsed=Error(code=status, message="synthetic failure"))
    monkeypatch.setattr(module, "get_api_client", lambda *args, **kwargs: object())
    if asynchronous:
        monkeypatch.setattr(module.get_templates_template_id, "asyncio_detailed", AsyncMock(return_value=response))
    else:
        monkeypatch.setattr(module.get_templates_template_id, "sync_detailed", lambda **kwargs: response)
    with pytest.raises(Exception):
        if asynchronous:
            await module.AsyncTemplate.get("template-id", api_key="synthetic-key")
        else:
            module.Template.get("template-id", api_key="synthetic-key")
