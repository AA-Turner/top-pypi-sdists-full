"""Fields that are filled in at runtime must still be visible to type checkers.

They are attached to the instance, so pybind11-stubgen only sees them if the
class declares them.  Without that, ``read_attribute("foo").value`` is rejected
as an unresolved attribute.
"""

import ast
from pathlib import Path

import pytest

import tango
from tango import CmdArgType, DeviceAttribute, EventData

STUB_PATH = Path(tango.__file__).parent / "_tango.pyi"

DYNAMIC_FIELDS = [
    ("DeviceAttribute", "value"),
    ("DeviceAttribute", "w_value"),
    ("DeviceAttribute", "type"),
    ("DeviceAttribute", "is_empty"),
    ("DeviceAttribute", "has_failed"),
    ("EventData", "attr_value"),
]


@pytest.fixture(scope="module")
def stub_classes():
    if not STUB_PATH.is_file():
        pytest.skip(f"typing stub not generated: {STUB_PATH}")
    tree = ast.parse(STUB_PATH.read_text(encoding="utf-8"))
    return {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}


def _is_property(node):
    return isinstance(node, ast.FunctionDef) and any(
        isinstance(decorator, ast.Name) and decorator.id == "property" for decorator in node.decorator_list
    )


@pytest.mark.parametrize("class_name, field", DYNAMIC_FIELDS)
def test_stub_declares_dynamic_field(stub_classes, class_name, field):
    assert class_name in stub_classes, f"class {class_name} is missing from {STUB_PATH}"
    properties = {node.name for node in stub_classes[class_name].body if _is_property(node)}
    assert field in properties


def test_device_attribute_value_defaults():
    attr = DeviceAttribute()
    assert attr.value is None
    assert attr.w_value is None
    assert attr.type == CmdArgType.Unknown
    assert attr.is_empty is True
    assert attr.has_failed is False


def test_device_attribute_value_round_trip():
    attr = DeviceAttribute()
    attr.value = [1, 2, 3]
    attr.w_value = 7
    attr.has_failed = True
    assert attr.value == [1, 2, 3]
    assert attr.w_value == 7
    assert attr.has_failed is True


def test_device_attribute_copy_keeps_values():
    attr = DeviceAttribute()
    attr.value = 42
    assert DeviceAttribute(attr).value == 42


def test_event_data_attr_value_defaults_to_none():
    assert EventData().attr_value is None
