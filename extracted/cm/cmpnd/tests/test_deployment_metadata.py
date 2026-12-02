"""Contract tests for deployment artifact metadata decoding."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from cmpnd.deployment_metadata import (
    DeploymentArtifactMetadata,
    DeploymentMetadataError,
    DeploymentSignatureResponse,
    UnsupportedDeploymentMetadataVersion,
    decode_deployment_artifact_metadata,
)
from tests._deployment_signature_helpers import available_signature, known_metadata

FIXTURES_PATH = Path(__file__).parents[2] / "docs" / "schemas" / "deployment-artifact-metadata.fixtures.json"
SCHEMA_PATH = Path(__file__).parents[2] / "docs" / "schemas" / "deployment-artifact-metadata.schema.json"
RESPONSE_FIXTURES_PATH = Path(__file__).parents[2] / "docs" / "schemas" / "deployment-signature-response.fixtures.json"


@pytest.fixture(scope="module")
def fixture_corpus() -> dict[str, list[dict[str, Any]]]:
    return json.loads(FIXTURES_PATH.read_text())


@pytest.fixture(scope="module")
def metadata_schema() -> dict[str, Any]:
    return json.loads(SCHEMA_PATH.read_text())


def _known_metadata() -> dict[str, Any]:
    return {
        "schema_version": 2,
        "artifact": {
            "kind": "source",
            "source_digest": "a" * 64,
            "source_format": "authored",
            "source_file": "program.py",
            "entrypoint": "program",
        },
        "module": {"class_name": "Program"},
        "interface": {
            "status": "known",
            "provenance": "inspected",
            "signature_name": "Answer",
            "inputs": [{"name": "question", "annotation": "str", "schema": {"type": "string"}}],
            "outputs": [{"name": "answer", "annotation": "str", "schema": {"type": "string"}}],
            "definitions": {},
        },
        "provenance": {"kind": "kernel_inspection", "version": 1},
    }


def test_valid_shared_fixtures_round_trip_without_losing_semantics(fixture_corpus):
    for fixture in fixture_corpus["valid"]:
        value = fixture["value"]
        decoded = DeploymentArtifactMetadata.from_dict(value)

        assert decoded.to_dict() == value, fixture["name"]
        assert DeploymentArtifactMetadata.from_dict(decoded.to_dict()) == decoded
        assert decode_deployment_artifact_metadata(value) == decoded


def test_shared_fixtures_conform_to_the_canonical_json_schema(fixture_corpus, metadata_schema):
    Draft202012Validator.check_schema(metadata_schema)
    validator = Draft202012Validator(metadata_schema)

    for fixture in fixture_corpus["valid"]:
        assert not list(validator.iter_errors(fixture["value"])), fixture["name"]

    for fixture in fixture_corpus["invalid"]:
        errors = list(validator.iter_errors(fixture["value"]))
        if fixture["validation"] == "semantic":
            assert not errors, fixture["name"]
        else:
            assert fixture["validation"] == "jsonschema", fixture["name"]
            assert errors, fixture["name"]


def test_invalid_shared_fixtures_are_rejected_with_fixture_name(fixture_corpus):
    for fixture in fixture_corpus["invalid"]:
        with pytest.raises(DeploymentMetadataError) as exc_info:
            DeploymentArtifactMetadata.from_dict(fixture["value"])
        assert str(exc_info.value), fixture["name"]


def test_known_empty_interface_is_distinct_from_unknown_interface(fixture_corpus):
    known_value = _known_metadata()
    known_value["interface"]["inputs"] = []
    known_value["interface"]["outputs"] = []
    unknown_value = next(
        fixture["value"]
        for fixture in fixture_corpus["valid"]
        if fixture["name"] == "derived code change has an explicit unknown interface"
    )

    known = DeploymentArtifactMetadata.from_dict(known_value)
    unknown = DeploymentArtifactMetadata.from_dict(unknown_value)

    assert known.interface.status == "known"
    assert known.interface.inputs == ()
    assert known.interface.outputs == ()
    assert known.interface.reason is None
    assert unknown.interface.status == "unknown"
    assert unknown.interface.inputs is None
    assert unknown.interface.outputs is None
    assert unknown.interface.reason == "code_changed"


def test_unsupported_version_is_dispatched_before_shape_validation():
    with pytest.raises(UnsupportedDeploymentMetadataVersion) as exc_info:
        DeploymentArtifactMetadata.from_dict({"schema_version": 3, "artifact": []})

    assert exc_info.value.version == 3


def test_an_earlier_version_is_not_an_unsupported_version():
    value = _known_metadata()
    value["schema_version"] = 1

    with pytest.raises(DeploymentMetadataError) as exc_info:
        DeploymentArtifactMetadata.from_dict(value)

    assert not isinstance(exc_info.value, UnsupportedDeploymentMetadataVersion)


@pytest.mark.parametrize("schema_version", [None, 0, -1, 1.5, "1", True])
def test_malformed_schema_version_is_not_an_unsupported_version(schema_version):
    value = {} if schema_version is None else {"schema_version": schema_version}

    with pytest.raises(DeploymentMetadataError) as exc_info:
        DeploymentArtifactMetadata.from_dict(value)

    assert not isinstance(exc_info.value, UnsupportedDeploymentMetadataVersion)


def test_integral_decimal_future_version_is_dispatched_before_shape_validation():
    with pytest.raises(UnsupportedDeploymentMetadataVersion) as exc_info:
        DeploymentArtifactMetadata.from_dict({"schema_version": 3.0, "artifact": []})

    assert exc_info.value.version == 3


def test_additive_properties_are_preserved_at_every_object_level():
    value = _known_metadata()
    value["future_root"] = {"enabled": True}
    value["artifact"]["future_artifact"] = [1, "two", None]
    value["module"]["future_module"] = 3
    value["interface"]["future_interface"] = {"mode": "strict"}
    value["interface"]["inputs"][0]["future_field"] = False
    value["interface"]["inputs"][0]["schema"]["future_keyword"] = "hint"
    value["provenance"]["future_provenance"] = 1.5

    assert DeploymentArtifactMetadata.from_dict(value).to_dict() == value


def test_a_field_keeps_its_annotation_and_schema_exactly():
    value = _known_metadata()
    enum_values = [None, "two", 2, 2.5, 9_007_199_254_740_993, True, False]
    value["interface"]["inputs"][0] = {
        "name": "mode",
        "annotation": "Literal[None, 'two', 2, 2.5, 9007199254740993, True, False]",
        "schema": {"enum": enum_values},
    }

    decoded = DeploymentArtifactMetadata.from_dict(value)
    field = decoded.interface.inputs[0]  # type: ignore[index]
    encoded = decoded.to_dict()["interface"]["inputs"][0]  # type: ignore[index]

    assert field.annotation == value["interface"]["inputs"][0]["annotation"]
    assert encoded["schema"]["enum"] == enum_values  # type: ignore[index]
    assert [type(item) for item in encoded["schema"]["enum"]] == [type(item) for item in enum_values]  # type: ignore[index]


def test_a_class_typed_field_references_the_interface_definitions():
    value = _known_metadata()
    value["interface"]["outputs"][0] = {
        "name": "answer",
        "annotation": "list[Citation]",
        "schema": {"type": "array", "items": {"$ref": "#/$defs/Citation"}},
    }
    value["interface"]["definitions"] = {
        "Citation": {
            "type": "object",
            # A field named `default` is a field, whose schema refers to Source.
            "properties": {"source": {"$ref": "#/$defs/Source"}, "default": {"$ref": "#/$defs/Source"}},
            # A $ref inside a value the user wrote is data, not a reference.
            "default": {"$ref": "not a definition"},
        },
        "Source": {"type": "string"},
    }

    decoded = DeploymentArtifactMetadata.from_dict(value)

    assert decoded.interface.definitions is not None
    assert set(decoded.interface.definitions) == {"Citation", "Source"}
    assert decoded.to_dict() == value


@pytest.mark.parametrize(
    ("schema", "definitions"),
    [
        ({"$ref": "#/$defs/Missing"}, {}),
        ({"$ref": "#/components/schemas/Citation"}, {"Citation": {}}),
        ({"anyOf": [{"$ref": "#/$defs/Missing"}, {"type": "null"}]}, {}),
        ({"$ref": "#/$defs/Citation"}, {"Citation": {"$ref": "#/$defs/Missing"}}),
        # A class's field named `default` holds a schema, so its reference must resolve.
        (
            {"$ref": "#/$defs/Citation"},
            {"Citation": {"type": "object", "properties": {"default": {"$ref": "#/$defs/Missing"}}}},
        ),
        # A tagged union's mapping targets are references too.
        (
            {"oneOf": [{"$ref": "#/$defs/Cat"}], "discriminator": {"mapping": {"dog": "#/$defs/Dog"}}},
            {"Cat": {"type": "object"}},
        ),
    ],
)
def test_every_ref_names_a_definition(schema, definitions):
    value = _known_metadata()
    value["interface"]["inputs"][0]["schema"] = schema
    value["interface"]["definitions"] = definitions

    with pytest.raises(DeploymentMetadataError, match="does not name a definition"):
        DeploymentArtifactMetadata.from_dict(value)


@pytest.mark.parametrize("schema", [["nested"], "string", float("inf"), {"type": float("nan")}])
def test_a_schema_must_be_a_json_object(schema):
    value = _known_metadata()
    value["interface"]["inputs"][0]["schema"] = schema

    with pytest.raises(DeploymentMetadataError):
        DeploymentArtifactMetadata.from_dict(value)


def test_duplicate_names_are_scoped_to_each_side_of_the_interface():
    value = _known_metadata()
    value["interface"]["outputs"][0]["name"] = "question"

    decoded = DeploymentArtifactMetadata.from_dict(value)
    assert decoded.interface.inputs[0].name == decoded.interface.outputs[0].name

    duplicate_output = deepcopy(value["interface"]["outputs"][0])
    value["interface"]["outputs"].append(duplicate_output)
    with pytest.raises(DeploymentMetadataError, match="duplicate"):
        DeploymentArtifactMetadata.from_dict(value)


@pytest.mark.parametrize(
    ("path", "field", "value"),
    [
        (("artifact",), "candidate_digest", "b" * 64),
        (("artifact",), "candidate_digest", None),
        (("artifact",), "candidate_digest", ""),
        (("interface",), "reason", "not_available"),
        (("interface",), "reason", None),
        (("interface",), "reason", ""),
    ],
)
def test_variant_specific_known_properties_are_rejected(path, field, value):
    metadata = _known_metadata()
    target: Any = metadata
    for part in path:
        target = target[part]
    target[field] = value

    with pytest.raises(DeploymentMetadataError):
        DeploymentArtifactMetadata.from_dict(metadata)


@pytest.mark.parametrize(
    "field",
    [
        {"name": "question", "schema": {}},
        {"name": "question", "annotation": "", "schema": {}},
        {"name": "question", "annotation": None, "schema": {}},
        {"name": "question", "annotation": "str"},
        {"name": "question", "annotation": "str", "schema": None},
        {"name": "question", "type": {"kind": "text"}},
    ],
)
def test_a_field_states_its_annotation_and_schema(field):
    value = _known_metadata()
    value["interface"]["inputs"][0] = field

    with pytest.raises(DeploymentMetadataError):
        DeploymentArtifactMetadata.from_dict(value)


@pytest.mark.parametrize("definitions", [None, [], {"Citation": "object"}])
def test_a_known_interface_carries_definitions_of_schemas(definitions):
    value = _known_metadata()
    value["interface"]["definitions"] = definitions

    with pytest.raises(DeploymentMetadataError):
        DeploymentArtifactMetadata.from_dict(value)

    del value["interface"]["definitions"]
    with pytest.raises(DeploymentMetadataError, match="definitions is required"):
        DeploymentArtifactMetadata.from_dict(value)


@pytest.mark.parametrize(
    ("forbidden", "forbidden_value"),
    [
        ("inputs", None),
        ("inputs", []),
        ("outputs", None),
        ("outputs", []),
        ("signature_name", None),
        ("signature_name", "OldSignature"),
        ("definitions", {}),
    ],
)
def test_unknown_interface_rejects_known_interface_properties(forbidden, forbidden_value):
    value = _known_metadata()
    value["interface"] = {
        "status": "unknown",
        "provenance": "preserved",
        "reason": "code_changed",
        forbidden: forbidden_value,
    }

    with pytest.raises(DeploymentMetadataError):
        DeploymentArtifactMetadata.from_dict(value)


def test_decoder_rejects_non_object_and_non_json_additive_values():
    with pytest.raises(DeploymentMetadataError):
        DeploymentArtifactMetadata.from_dict([])  # type: ignore[arg-type]

    value = _known_metadata()
    value["future_root"] = object()
    with pytest.raises(DeploymentMetadataError):
        DeploymentArtifactMetadata.from_dict(value)


def test_to_dict_returns_an_independent_tree():
    value = _known_metadata()
    value["future_root"] = {"items": [1]}
    decoded = DeploymentArtifactMetadata.from_dict(value)

    encoded = decoded.to_dict()
    encoded["future_root"]["items"].append(2)

    assert decoded.to_dict()["future_root"] == {"items": [1]}


def test_to_dict_validates_manually_constructed_variant_state():
    decoded = DeploymentArtifactMetadata.from_dict(_known_metadata())
    invalid_artifact = replace(decoded.artifact, candidate_digest="b" * 64)

    with pytest.raises(DeploymentMetadataError):
        replace(decoded, artifact=invalid_artifact).to_dict()


def test_available_signature_response_decodes_shared_metadata_and_preserves_extras():
    value = available_signature()
    value["future_envelope_field"] = {"enabled": True}

    decoded = DeploymentSignatureResponse.from_dict(value)

    assert decoded.status == "available"
    assert decoded.deployment_id == value["deployment_id"]
    assert decoded.litellm_model == "custom/model"
    assert decoded.metadata is not None
    assert decoded.metadata.interface.inputs is not None
    assert decoded.metadata.interface.inputs[0].name == "question"
    assert decoded.to_dict() == value


def test_unavailable_signature_response_keeps_reason_distinct_from_interface_unknown():
    unavailable = DeploymentSignatureResponse.from_dict(
        {
            "status": "unavailable",
            "deployment_id": "d_missing_metadata",
            "litellm_model": None,
            "reason": "artifact_unavailable",
        }
    )
    unknown_metadata = known_metadata()
    unknown_metadata["interface"] = {
        "status": "unknown",
        "provenance": "preserved",
        "reason": "code_changed",
    }
    unknown = DeploymentSignatureResponse.from_dict(
        available_signature("d_unknown_interface", metadata=unknown_metadata)
    )

    assert unavailable.status == "unavailable"
    assert unavailable.metadata is None
    assert unavailable.reason == "artifact_unavailable"
    assert unknown.status == "available"
    assert unknown.reason is None
    assert unknown.metadata is not None
    assert unknown.metadata.interface.status == "unknown"
    assert unknown.metadata.interface.inputs is None


def test_signature_response_preserves_known_empty_interface():
    metadata = known_metadata(inputs=[])
    metadata["interface"]["outputs"] = []

    decoded = DeploymentSignatureResponse.from_dict(available_signature(metadata=metadata))

    assert decoded.metadata is not None
    assert decoded.metadata.interface.status == "known"
    assert decoded.metadata.interface.inputs == ()
    assert decoded.metadata.interface.outputs == ()


@pytest.mark.parametrize(
    "value",
    [
        {"status": "available", "deployment_id": "d_1", "reason": "not_inspected"},
        {"status": "unavailable", "deployment_id": "d_1", "metadata": known_metadata()},
        {"status": "unavailable", "deployment_id": "d_1", "reason": "new_reason"},
        {"status": "other", "deployment_id": "d_1"},
        {"status": "unavailable", "deployment_id": "d_1", "reason": "not_inspected"},
    ],
)
def test_signature_response_rejects_invalid_union_variants(value):
    with pytest.raises(DeploymentMetadataError):
        DeploymentSignatureResponse.from_dict(value)


def test_signature_response_dispatches_unsupported_metadata_version():
    with pytest.raises(UnsupportedDeploymentMetadataVersion) as exc_info:
        DeploymentSignatureResponse.from_dict(available_signature(metadata={"schema_version": 3, "artifact": []}))

    assert exc_info.value.version == 3


def test_shared_deployment_signature_response_fixtures_match_the_typed_decoder():
    corpus = json.loads(RESPONSE_FIXTURES_PATH.read_text())

    for fixture in corpus["valid"]:
        value = fixture["response"]
        decoded = DeploymentSignatureResponse.from_dict(value)
        assert decoded.to_dict() == value, fixture["name"]

    for fixture in corpus["invalid"]:
        with pytest.raises(DeploymentMetadataError) as exc_info:
            DeploymentSignatureResponse.from_dict(fixture["response"])
        assert str(exc_info.value), fixture["name"]


def test_a_forward_derived_interface_names_its_inputs_and_leaves_outputs_open():
    """A composed module's interface read from forward(): optional inputs, and no output names."""
    from cmpnd.execution import DeployedProgram
    from tests._deployment_signature_helpers import forward_derived_metadata

    deployment_id = "d_0123456789abcdef0123456789abcdef"
    response = DeploymentSignatureResponse.from_dict(
        available_signature(deployment_id, metadata=forward_derived_metadata())
    )
    assert response.metadata is not None
    interface = response.metadata.interface
    assert interface.has_open_outputs
    assert [field.name for field in interface.inputs or () if not field.is_required] == ["customer_email", "order_id"]

    deployed = DeployedProgram(deployment_id, deployment_signature=response)
    assert deployed.input_fields == ["mode", "today", "message", "customer_email", "order_id"]
    # Open outputs name no fields, which differs from a program that returns nothing.
    assert deployed.output_fields is None
    assert deployed.output_field_types is None
