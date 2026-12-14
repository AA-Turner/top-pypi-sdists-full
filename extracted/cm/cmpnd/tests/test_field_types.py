"""A field's type is DSPy's spelling and pydantic's JSON Schema, read from the live annotation."""

from __future__ import annotations

import dataclasses
import enum
import json
from typing import Annotated, Any, Literal, Optional, Union

import dspy
import pydantic
import pytest
from dspy.adapters.utils import get_annotation_name

# pydantic describes a `typing.TypedDict` only from Python 3.12, so a program on 3.11
# declares its TypedDict from typing_extensions, as this test does.
from typing_extensions import TypedDict

import cmpnd
from cmpnd import field_types


def test_durable_output_schema():
    class Result(dspy.Signature):
        page: Annotated[
            str, cmpnd.preview.Durable, pydantic.Field(json_schema_extra={"contentMediaType": "text/html"})
        ] = dspy.OutputField()
        scratch: str = dspy.OutputField()

    fields = Result.output_fields
    assert field_types.output_metadata(fields["page"]) == {"x-cmpnd-durable": True, "contentMediaType": "text/html"}
    assert field_types.output_metadata(fields["scratch"]) == {}


class Finding(pydantic.BaseModel):
    """One finding."""

    code: str
    severity: int = 1


class Diagnosis(pydantic.BaseModel):
    label: str
    findings: list[Finding]


@dataclasses.dataclass
class Point:
    x: float
    y: float


class Address(TypedDict):
    street: str
    number: int


class Color(enum.Enum):
    RED = "red"
    BLUE = "blue"


class Opaque:
    """A class pydantic has no schema for."""


def _one(annotation: Any) -> tuple[field_types.FieldType, dict[str, Any]]:
    described = field_types.describe([annotation])
    return described.fields[0], described.definitions


@pytest.mark.parametrize(
    ("annotation", "spelling", "schema"),
    [
        (str, "str", {"type": "string"}),
        (int, "int", {"type": "integer"}),
        (float, "float", {"type": "number"}),
        (bool, "bool", {"type": "boolean"}),
        (list[str], "list[str]", {"type": "array", "items": {"type": "string"}}),
        (Literal["yes", "no"], "Literal['yes', 'no']", {"enum": ["yes", "no"], "type": "string"}),
        (Any, "Any", {}),
    ],
)
def test_a_scalar_or_simple_generic_has_dspys_spelling_and_pydantics_schema(annotation, spelling, schema):
    field, definitions = _one(annotation)
    assert field.annotation == spelling
    assert field.schema == schema
    assert definitions == {}


def test_a_nested_model_is_a_named_definition_with_its_nested_model():
    field, definitions = _one(Diagnosis)
    assert field.annotation == "Diagnosis"
    assert field.schema == {"$ref": "#/$defs/Diagnosis"}
    assert set(definitions) == {"Diagnosis", "Finding"}
    assert definitions["Diagnosis"]["title"] == "Diagnosis"
    assert definitions["Diagnosis"]["properties"]["findings"] == {
        "items": {"$ref": "#/$defs/Finding"},
        "title": "Findings",
        "type": "array",
    }
    assert definitions["Finding"]["description"] == "One finding."
    assert definitions["Finding"]["required"] == ["code"]


class Zebra(pydantic.BaseModel):
    """Fields declared out of alphabetical order, one of them named like a keyword."""

    zeta: int
    properties: str
    alpha: Optional[Finding] = None  # noqa: UP045


def test_a_class_states_the_order_it_declares_its_fields_in():
    _field, definitions = _one(Diagnosis)
    assert definitions["Diagnosis"][field_types.PROPERTY_ORDER] == ["label", "findings"]
    assert definitions["Finding"][field_types.PROPERTY_ORDER] == ["code", "severity"]

    _field, definitions = _one(Zebra)
    assert definitions["Zebra"][field_types.PROPERTY_ORDER] == ["zeta", "properties", "alpha"]
    # A field named `properties` is a field, not a keyword, so its schema gains nothing.
    assert definitions["Zebra"]["properties"]["properties"] == {"title": "Properties", "type": "string"}
    assert field_types.PROPERTY_ORDER not in definitions["Zebra"]["properties"]


@pytest.mark.parametrize(("annotation", "order"), [(Point, ["x", "y"]), (Address, ["street", "number"])])
def test_a_dataclass_or_typeddict_states_its_field_order(annotation, order):
    _field, definitions = _one(annotation)
    assert definitions[annotation.__name__][field_types.PROPERTY_ORDER] == order


def test_a_default_that_looks_like_a_schema_stays_as_written():
    class Holder(pydantic.BaseModel):
        point: dict[str, Any] = pydantic.Field(default={"properties": {"b": 1, "a": 2}})

    _field, definitions = _one(Holder)
    holder = definitions["Holder"]
    assert holder[field_types.PROPERTY_ORDER] == ["point"]
    assert holder["properties"]["point"]["default"] == {"properties": {"b": 1, "a": 2}}


def test_the_enum_and_scalar_schemas_state_no_order():
    field, definitions = _one(Color)
    assert field_types.PROPERTY_ORDER not in definitions["Color"]
    field, _definitions = _one(list[str])
    assert field_types.PROPERTY_ORDER not in field.schema


@pytest.mark.parametrize(("annotation", "name"), [(Point, "Point"), (Address, "Address"), (Color, "Color")])
def test_a_dataclass_typeddict_or_enum_is_a_named_definition(annotation, name):
    field, definitions = _one(annotation)
    assert field.annotation == name
    assert field.schema == {"$ref": f"#/$defs/{name}"}
    assert definitions[name]["title"] == name


def test_an_enum_definition_lists_its_values():
    _, definitions = _one(Color)
    assert definitions["Color"]["enum"] == ["red", "blue"]


def test_a_list_of_models_keeps_the_element_name():
    field, definitions = _one(list[Finding])
    assert field.annotation == "list[Finding]"
    assert field.schema == {"type": "array", "items": {"$ref": "#/$defs/Finding"}}
    assert "Finding" in definitions


@pytest.mark.parametrize("annotation", [Optional[Diagnosis], Diagnosis | None])  # noqa: UP045
def test_an_optional_model_accepts_null(annotation):
    field, definitions = _one(annotation)
    # DSPy spells Optional and a PEP 604 union alike.
    assert field.annotation == "Union[Diagnosis, NoneType]"
    assert field.schema == {"anyOf": [{"$ref": "#/$defs/Diagnosis"}, {"type": "null"}]}
    assert "Diagnosis" in definitions


def test_a_type_pydantic_cannot_describe_accepts_anything():
    field, definitions = _one(Opaque)
    assert field.annotation == "Opaque"
    assert field.schema == {}
    assert definitions == {}


def test_an_undescribable_field_leaves_its_neighbours_described():
    described = field_types.describe([str, Opaque, Finding])
    assert [field.schema for field in described.fields] == [
        {"type": "string"},
        {},
        {"$ref": "#/$defs/Finding"},
    ]
    assert set(described.definitions) == {"Finding"}


@pytest.mark.parametrize(("annotation", "spelling"), [("Diagnosis", "Diagnosis"), ("list[Missing]", "list[Missing]")])
def test_an_annotation_kept_as_text_is_its_text_and_accepts_anything(annotation, spelling):
    field, _ = _one(annotation)
    assert field.annotation == spelling
    assert field.schema == {}


def test_two_fields_that_share_a_model_share_one_definition():
    described = field_types.describe([Finding, list[Finding]])
    assert described.fields[0].schema == {"$ref": "#/$defs/Finding"}
    assert described.fields[1].schema == {"type": "array", "items": {"$ref": "#/$defs/Finding"}}
    assert list(described.definitions) == ["Finding"]


def test_two_classes_with_one_name_from_different_modules_do_not_collide():
    first = pydantic.create_model("Record", __module__="programs.billing", amount=(int, ...))
    second = pydantic.create_model("Record", __module__="programs.shipping", carrier=(str, ...))
    described = field_types.describe([first, second])
    first_ref = described.fields[0].schema["$ref"]
    second_ref = described.fields[1].schema["$ref"]
    assert first_ref != second_ref
    first_def = described.definitions[first_ref.removeprefix(field_types.REF_PREFIX)]
    second_def = described.definitions[second_ref.removeprefix(field_types.REF_PREFIX)]
    assert set(first_def["properties"]) == {"amount"}
    assert set(second_def["properties"]) == {"carrier"}
    # Both keep the class name the user wrote.
    assert first_def["title"] == second_def["title"] == "Record"
    assert described.fields[0].annotation == described.fields[1].annotation == "Record"


def test_every_ref_resolves_in_the_definitions():
    described = field_types.describe([Diagnosis, Optional[Point], list[Color]])  # noqa: UP045
    refs: list[str] = []

    def collect(node: Any) -> None:
        if isinstance(node, dict):
            if "$ref" in node:
                refs.append(node["$ref"])
            for value in node.values():
                collect(value)
        elif isinstance(node, list):
            for value in node:
                collect(value)

    collect([field.schema for field in described.fields])
    collect(described.definitions)
    assert refs
    for ref in refs:
        assert ref.startswith(field_types.REF_PREFIX)
        assert ref.removeprefix(field_types.REF_PREFIX) in described.definitions


class TreeNode(pydantic.BaseModel):
    label: str
    children: list[TreeNode] = []


class Person(pydantic.BaseModel):
    name: str
    manager: Optional[Person] = None  # noqa: UP045
    team: Optional[Team] = None  # noqa: UP045


class Team(pydantic.BaseModel):
    lead: Person
    members: list[Person]


def test_a_recursive_model_refers_to_its_own_definition():
    described = field_types.describe([TreeNode, Optional[Person]])  # noqa: UP045
    assert described.fields[0].schema == {"$ref": "#/$defs/TreeNode"}
    assert described.fields[1].annotation == "Union[Person, NoneType]"
    assert set(described.definitions) == {"TreeNode", "Person", "Team"}
    children = described.definitions["TreeNode"]["properties"]["children"]
    assert children["items"] == {"$ref": "#/$defs/TreeNode"}
    assert described.definitions["Team"]["properties"]["lead"] == {"$ref": "#/$defs/Person"}
    assert set(described.self_contained(1)["$defs"]) == {"Person", "Team"}
    json.dumps(described.self_contained(0))


def test_a_self_contained_schema_carries_only_the_definitions_it_reaches():
    described = field_types.describe([str, Diagnosis, Point])
    assert described.self_contained(0) == {"type": "string"}
    diagnosis = described.self_contained(1)
    assert diagnosis["$ref"] == "#/$defs/Diagnosis"
    assert set(diagnosis["$defs"]) == {"Diagnosis", "Finding"}
    assert set(described.self_contained(2)["$defs"]) == {"Point"}
    json.dumps(diagnosis)


def test_a_signature_is_described_inputs_then_outputs_with_shared_definitions():
    class Triage(dspy.Signature):
        """Triage a report."""

        report: str = dspy.InputField()
        prior: Optional[Diagnosis] = dspy.InputField()  # noqa: UP045
        diagnosis: Diagnosis = dspy.OutputField()
        urgency: Literal["low", "high"] = dspy.OutputField()

    described = field_types.describe_signature(Triage)
    assert [field.annotation for field in described.inputs] == ["str", "Union[Diagnosis, NoneType]"]
    assert [field.annotation for field in described.outputs] == ["Diagnosis", "Literal['low', 'high']"]
    assert set(described.types.definitions) == {"Diagnosis", "Finding"}
    assert described.self_contained_outputs()[1] == {"enum": ["low", "high"], "type": "string"}
    assert field_types.describe_signature(Triage) is described


@pytest.mark.parametrize(
    "annotation",
    [str, int, list[str], list[Finding], dict[str, int], Literal["a", "b'c"], Literal[1, True, None], Diagnosis],
)
def test_the_spelling_matches_dspys_own(annotation):
    assert field_types.annotation_name(annotation) == get_annotation_name(annotation)


def test_a_schema_that_is_not_json_accepts_anything():
    class Bound(pydantic.BaseModel):
        limit: float = float("inf")

    field, definitions = _one(Bound)
    assert field.annotation == "Bound"
    assert field.schema == {}
    assert definitions == {}


class Ticket(dspy.Signature):
    """Triage a ticket."""

    ticket: str = dspy.InputField(desc="The ticket text")
    product: str = dspy.InputField()
    tags: list[str] = dspy.OutputField()


def test_a_field_states_only_the_description_the_program_gives_it():
    fields = Ticket.fields
    assert field_types.stated_description("ticket", fields["ticket"]) == "The ticket text"
    # DSPy fills a field declared without desc with the placeholder ${name}.
    assert fields["product"].json_schema_extra["desc"] == "${product}"
    assert field_types.stated_description("product", fields["product"]) is None
    assert field_types.stated_description("tags", fields["tags"]) is None


def test_a_traced_span_records_only_stated_descriptions():
    from unittest import mock

    from cmpnd.callback import CmpndCallback
    from cmpnd.trace_lifecycle import TraceDraft

    with mock.patch("cmpnd.exporter.ensure_exporter_started"):
        callback = CmpndCallback()
    span = TraceDraft().start().open_span("Predict")
    callback._capture_module_attributes(span, dspy.Predict(Ticket))  # pyright: ignore[reportPrivateUsage]
    assert span.signature_input_field_descs == ["The ticket text", ""]
    assert span.signature_output_field_descs == [""]


class Cat(pydantic.BaseModel):
    kind: Literal["cat"]


class Dog(pydantic.BaseModel):
    kind: Literal["dog"]


class Owner(pydantic.BaseModel):
    default: Cat
    pet: Annotated[Union[Cat, Dog], pydantic.Field(discriminator="kind")]  # noqa: UP007


def test_references_follow_schemas_and_leave_values_alone():
    schema = {
        "properties": {"default": {"$ref": "#/$defs/Cat"}},
        "oneOf": [{"$ref": "#/$defs/Dog"}],
        "discriminator": {"propertyName": "kind", "mapping": {"dog": "#/$defs/Dog"}},
        "default": {"$ref": "a value"},
        "examples": [{"$ref": "another value"}],
    }
    assert list(field_types.references(schema)) == [
        (".properties.default.$ref", "#/$defs/Cat"),
        (".oneOf[0].$ref", "#/$defs/Dog"),
        (".discriminator.mapping.dog", "#/$defs/Dog"),
    ]


def test_a_self_contained_schema_carries_a_class_its_field_named_default_holds():
    described = field_types.describe([Owner])
    definitions = described.definitions
    assert definitions["Owner"]["properties"]["pet"]["discriminator"]["mapping"] == {
        "cat": "#/$defs/Cat",
        "dog": "#/$defs/Dog",
    }
    assert definitions["Owner"][field_types.PROPERTY_ORDER] == ["default", "pet"]
    assert set(described.self_contained(0)["$defs"]) == {"Owner", "Cat", "Dog"}
