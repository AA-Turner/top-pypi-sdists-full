"""The removed semantic authoring surface gives migration guidance."""

import pytest

import segmentstream as s
from segmentstream.authoring._native_inspection import describe_definitions


@pytest.mark.parametrize("value", [None, [], ()])
def test_removed_argument_is_rejected_even_when_empty(value):
    with pytest.raises(ValueError, match="semantic_models was removed.* metrics in ontology/"):
        s.definitions(assets=[], semantic_models=value)


def test_pipeline_no_longer_emits_semantic_models():
    manifest = describe_definitions(s.definitions(assets=[]))
    assert manifest["version"] == 15
    assert "semanticModels" not in manifest
    assert "semanticModels" not in s.describe(s.definitions(assets=[]))
