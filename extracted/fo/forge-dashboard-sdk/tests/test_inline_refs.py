"""hack/inline_refs.py rewrites property-level $refs so openapi-python-client can read the spec."""

import importlib.util
import textwrap
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def inline() -> ModuleType:
    spec = importlib.util.spec_from_file_location("inline_refs", ROOT / "hack" / "inline_refs.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(inline: ModuleType, doc: str) -> dict[str, Any]:
    result: dict[str, Any] = yaml.safe_load(inline.inline_property_refs(textwrap.dedent(doc)))
    return result


SPEC = """
    openapi: 3.0.3
    components:
      schemas:
        Dashboard:
          type: object
          properties:
            count:
              type: integer
              description: how many
            tags:
              type: array
              items:
                $ref: "#/components/schemas/Tag"
            alias:
              $ref: "#/components/schemas/Dashboard/properties/count"
        Tag:
          type: string
        Facts:
          type: object
          properties:
            count:
              $ref: "#/components/schemas/Dashboard/properties/count"
            tags:
              $ref: "#/components/schemas/Dashboard/properties/tags"
            alias:
              $ref: "#/components/schemas/Dashboard/properties/alias"
            tag:
              $ref: "#/components/schemas/Tag"
            described:
              $ref: "#/components/schemas/Dashboard/properties/count"
              description: overridden
"""


def test_inlines_property_refs(inline: ModuleType) -> None:
    props = run(inline, SPEC)["components"]["schemas"]["Facts"]["properties"]
    assert props["count"] == {"type": "integer", "description": "how many"}
    assert props["tags"] == {"type": "array", "items": {"$ref": "#/components/schemas/Tag"}}


def test_follows_chained_refs(inline: ModuleType) -> None:
    props = run(inline, SPEC)["components"]["schemas"]["Facts"]["properties"]
    assert props["alias"] == {"type": "integer", "description": "how many"}


def test_sibling_keys_beat_copied_ones(inline: ModuleType) -> None:
    described = run(inline, SPEC)["components"]["schemas"]["Facts"]["properties"]["described"]
    assert described == {"type": "integer", "description": "overridden"}


def test_sibling_keys_are_inlined_too(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {type: string}
                y: {type: integer}
            B:
              properties:
                z:
                  $ref: "#/components/schemas/A/properties/x"
                  not:
                    $ref: "#/components/schemas/A/properties/y"
    """
    z = run(inline, doc)["components"]["schemas"]["B"]["properties"]["z"]
    assert z == {"type": "string", "not": {"type": "integer"}}


def test_leaves_component_level_refs_alone(inline: ModuleType) -> None:
    props = run(inline, SPEC)["components"]["schemas"]["Facts"]["properties"]
    assert props["tag"] == {"$ref": "#/components/schemas/Tag"}


def test_leaves_refs_outside_components_alone(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {$ref: "other.yaml#/components/schemas/B/properties/c"}
                y: {$ref: "#/paths/~1a/get"}
    """
    props = run(inline, doc)["components"]["schemas"]["A"]["properties"]
    assert props["x"] == {"$ref": "other.yaml#/components/schemas/B/properties/c"}
    assert props["y"] == {"$ref": "#/paths/~1a/get"}


def test_inlines_a_ref_one_level_below_the_component(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {type: string}
            B:
              properties:
                p: {$ref: "#/components/schemas/A/properties"}
    """
    assert run(inline, doc)["components"]["schemas"]["B"]["properties"]["p"] == {"x": {"type": "string"}}


def test_inlines_refs_in_every_container(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {type: string}
            B:
              allOf:
                - $ref: "#/components/schemas/A/properties/x"
                - type: object
                  properties:
                    nested:
                      items:
                        - $ref: "#/components/schemas/A/properties/x"
              oneOf: [{$ref: "#/components/schemas/A/properties/x"}]
          responses:
            R:
              content:
                application/json:
                  schema:
                    $ref: "#/components/schemas/A/properties/x"
        paths:
          /a:
            get:
              parameters:
                - schema:
                    $ref: "#/components/schemas/A/properties/x"
    """
    out = run(inline, doc)
    string = {"type": "string"}
    b = out["components"]["schemas"]["B"]
    assert b["allOf"][0] == string
    assert b["allOf"][1]["properties"]["nested"]["items"] == [string]
    assert b["oneOf"] == [string]
    assert out["components"]["responses"]["R"]["content"]["application/json"]["schema"] == string
    assert out["paths"]["/a"]["get"]["parameters"][0]["schema"] == string


def test_decodes_json_pointer_escapes(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                "a/b": {type: string}
                "c~d": {type: integer}
                "~1": {type: boolean}
            B:
              properties:
                slash: {$ref: "#/components/schemas/A/properties/a~1b"}
                tilde: {$ref: "#/components/schemas/A/properties/c~0d"}
                literal: {$ref: "#/components/schemas/A/properties/~01"}
    """
    props = run(inline, doc)["components"]["schemas"]["B"]["properties"]
    assert props["slash"] == {"type": "string"}
    assert props["tilde"] == {"type": "integer"}
    assert props["literal"] == {"type": "boolean"}


def test_rejects_cycles(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {$ref: "#/components/schemas/A/properties/y"}
                y: {$ref: "#/components/schemas/A/properties/x"}
    """
    with pytest.raises(inline.CycleError):
        inline.inline_property_refs(textwrap.dedent(doc))


def test_rejects_a_ref_to_itself(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {$ref: "#/components/schemas/A/properties/x"}
    """
    with pytest.raises(inline.CycleError):
        inline.inline_property_refs(textwrap.dedent(doc))


def test_allows_the_same_target_twice_without_calling_it_a_cycle(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {type: string}
            B:
              properties:
                p: {$ref: "#/components/schemas/A/properties/x"}
                q: {$ref: "#/components/schemas/A/properties/x"}
    """
    props = run(inline, doc)["components"]["schemas"]["B"]["properties"]
    assert props["p"] == props["q"] == {"type": "string"}


@pytest.mark.parametrize(
    "ptr",
    ["#/components/schemas/A/properties/missing", "#/components/schemas/A/properties/x/nope", "#/components/nope/A/b"],
)
def test_rejects_dangling_pointers(inline: ModuleType, ptr: str) -> None:
    doc = f"""
        components:
          schemas:
            A:
              properties:
                x: {{type: string}}
            B:
              properties:
                p: {{$ref: "{ptr}"}}
    """
    with pytest.raises(inline.MissingError):
        inline.inline_property_refs(textwrap.dedent(doc))


def test_rejects_a_target_that_is_not_a_schema_object(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              required: [x]
            B:
              properties:
                p: {$ref: "#/components/schemas/A/required"}
    """
    with pytest.raises(inline.NotSchemaError):
        inline.inline_property_refs(textwrap.dedent(doc))


def test_rejects_a_scalar_target(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {type: string}
            B:
              properties:
                p: {$ref: "#/components/schemas/A/properties/x/type"}
    """
    with pytest.raises(inline.NotSchemaError):
        inline.inline_property_refs(textwrap.dedent(doc))


def test_output_is_deterministic_and_idempotent(inline: ModuleType) -> None:
    first = inline.inline_property_refs(textwrap.dedent(SPEC))
    assert inline.inline_property_refs(textwrap.dedent(SPEC)) == first
    assert inline.inline_property_refs(first) == first


def test_keeps_key_order_and_emits_no_yaml_anchors(inline: ModuleType) -> None:
    out = inline.inline_property_refs(textwrap.dedent(SPEC))
    assert "&id" not in out
    assert "*id" not in out
    assert list(yaml.safe_load(out)["components"]["schemas"]) == ["Dashboard", "Tag", "Facts"]


def test_each_inlined_copy_is_independent(inline: ModuleType) -> None:
    doc = """
        components:
          schemas:
            A:
              properties:
                x: {type: string}
            B:
              properties:
                p: {$ref: "#/components/schemas/A/properties/x"}
                q: {$ref: "#/components/schemas/A/properties/x", description: only q}
    """
    props = run(inline, doc)["components"]["schemas"]["B"]["properties"]
    assert "description" not in props["p"]
    assert props["q"]["description"] == "only q"


def test_main_writes_the_output_file(inline: ModuleType, tmp_path: Path) -> None:
    src, dst = tmp_path / "in.yaml", tmp_path / "out.yaml"
    src.write_text(textwrap.dedent(SPEC))
    assert inline.main([str(src), str(dst)]) == 0
    assert dst.read_text() == inline.inline_property_refs(src.read_text())


def test_main_reports_errors_without_writing(
    inline: ModuleType, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src, dst = tmp_path / "in.yaml", tmp_path / "out.yaml"
    src.write_text('components: {schemas: {A: {properties: {x: {$ref: "#/components/schemas/A/properties/no"}}}}}')
    assert inline.main([str(src), str(dst)]) == 1
    assert not dst.exists()
    assert "inline_refs:" in capsys.readouterr().err


def test_main_rejects_wrong_usage(inline: ModuleType) -> None:
    assert inline.main(["only-one"]) == 2
