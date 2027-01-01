"""Every provider the SDK's presets fix, shared with the console's brand icons."""

import json
import os
from pathlib import Path

from pydantic import BaseModel

import segmentstream_connections

FIXTURE = Path(__file__).resolve().parents[3] / "tests/fixtures/connection-presets.json"


def _preset_provider(declaration: object) -> str | None:
    if not isinstance(declaration, type) or not issubclass(declaration, BaseModel):
        return None
    provider = getattr(declaration, "provider", None)
    if isinstance(provider, str):
        return provider
    field = declaration.model_fields.get("provider")
    return field.default if field is not None and isinstance(field.default, str) else None


def test_shared_preset_providers_fixture():
    providers = {
        provider
        for name in segmentstream_connections.__all__
        if (provider := _preset_provider(getattr(segmentstream_connections, name))) is not None
    }
    rendered = json.dumps({"providers": sorted(providers)}, indent=2) + "\n"
    if os.environ.get("SEGMENTSTREAM_UPDATE_FIXTURES") == "1":
        FIXTURE.write_text(rendered)
    assert FIXTURE.read_text() == rendered
