from typing import Any

import pytest

from mistralai.evaluations.optimization import describe


async def test_generate_metadata_truncates_long_description(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_complete(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        return {"name": "Shorter answers", "description": "x" * (describe._MAX_DESCRIPTION_CHARS + 500)}

    monkeypatch.setattr(describe, "_complete", fake_complete)

    name, description = await describe.generate_metadata(
        client=None,
        model="mistral-small-latest",
        steer=None,
        system_name="system",
        system_params={},
        objectives=[],
    )

    assert name == "Shorter answers"
    assert description == "x" * describe._MAX_DESCRIPTION_CHARS
