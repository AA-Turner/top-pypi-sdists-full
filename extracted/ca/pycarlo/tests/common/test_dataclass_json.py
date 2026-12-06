"""
Differential tests: pycarlo.common.dataclass_json must behave exactly like dataclasses-json
0.6.7. Each fixture class is built twice from the same factory, once on each mixin,
and every encode/decode result is compared. dataclasses-json is a test-only dependency.
"""

import datetime
import json
import warnings
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import (
    Any,
    Callable,
    Dict,
    Generic,
    List,
    NewType,
    Optional,
    Set,
    Tuple,
    Type,
    TypeVar,
    Union,
)
from uuid import UUID

import dataclasses_json
import pytest

import pycarlo.common.dataclass_json as ours

UserId = NewType("UserId", int)


class Color(Enum):
    RED = "red"
    BLUE = "blue"


def _to_iso(dt: Optional[datetime.datetime]) -> Optional[str]:
    # Field encoders run on every value, None included (dataclasses-json behaviour).
    return dt.isoformat() if dt else None


def _from_iso(s: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(s)


def _make_classes(mixin: Type, cfg: Callable[..., Dict[str, dict]]) -> Dict[str, Any]:
    @dataclass
    class Inner(mixin):
        name: str
        color: Color = Color.RED
        tags: List[str] = field(default_factory=list)

    @dataclass
    class Other(mixin):
        code: int
        label: Optional[str] = None

    @dataclass
    class Outer(mixin):
        req: str
        count: int = 0
        ratio: float = 1.0
        flag: bool = False
        color: Color = Color.RED
        maybe_color: Optional[Color] = None
        inner: Optional[Inner] = None
        inner_default: Inner = field(default_factory=lambda: Inner(name="default"))
        inners: List[Inner] = field(default_factory=list)
        by_name: Dict[str, Inner] = field(default_factory=dict)
        int_keys: Dict[int, str] = field(default_factory=dict)
        numbers: Tuple[int, ...] = ()
        pair: Optional[Tuple[int, str]] = None
        unique: Set[str] = field(default_factory=set)
        new_union: Optional[Union[int, str]] = None
        dc_union: Optional[Union[Inner, Other]] = None
        anything: Any = None
        raw: Optional[dict] = None
        when: Optional[datetime.datetime] = None
        amount: Optional[Decimal] = None
        ident: Optional[UUID] = None
        user_id: Optional[UserId] = None
        renamed: Optional[str] = field(default=None, metadata=cfg(field_name="renamedKey"))
        excluded: Optional[str] = field(default=None, metadata=cfg(exclude=lambda v: v is None))
        empty_excluded: List[str] = field(
            default_factory=list, metadata=cfg(exclude=lambda v: not v)
        )
        encoded: Optional[datetime.datetime] = field(
            default=None, metadata=cfg(encoder=_to_iso, decoder=_from_iso)
        )
        other_metadata: Optional[str] = field(default=None, metadata={"job_types": ["metadata"]})
        not_init: int = field(default=5, init=False)

    @dataclass
    class Required(mixin):
        a: str
        b: int
        inner: Inner

    return {"Inner": Inner, "Other": Other, "Outer": Outer, "Required": Required}


REAL = _make_classes(dataclasses_json.DataClassJsonMixin, dataclasses_json.config)
OURS = _make_classes(ours.DataClassJsonMixin, ours.config)
# Our mixin reading field metadata written by the real dataclasses_json.config.
OURS_WITH_REAL_CONFIG = _make_classes(ours.DataClassJsonMixin, dataclasses_json.config)
# The real mixin reading field metadata written by our config.
REAL_WITH_OUR_CONFIG = _make_classes(dataclasses_json.DataClassJsonMixin, ours.config)

_UTC = datetime.timezone.utc

_FULL_INPUT: Dict[str, Any] = {
    "req": "r",
    "count": 3,
    "ratio": 0.5,
    "flag": True,
    "color": "blue",
    "maybe_color": "red",
    "inner": {"name": "i", "color": "blue", "tags": ["x"]},
    "inners": [{"name": "a"}, {"name": "b", "tags": ["t"]}],
    "by_name": {"k": {"name": "v"}},
    "int_keys": {"1": "one", "2": "two"},
    "numbers": [1, 2, 3],
    "pair": [1, "x"],
    "unique": ["s"],
    "new_union": "text",
    "dc_union": {"code": 7},
    "anything": {"nested": [1, {"a": None}]},
    "raw": {"k": [1, 2]},
    "when": 1767323045.5,
    "amount": "1.25",
    "ident": "12345678-1234-5678-1234-567812345678",
    "user_id": 42,
    "renamedKey": "renamed",
    "excluded": "kept",
    "empty_excluded": ["e"],
    "encoded": "2026-01-02T03:04:05+02:00",
    "other_metadata": "meta",
    "not_init": 99,
    "unknown_key": "ignored",
}

DECODE_INPUTS: Dict[str, Tuple[str, Any, Dict[str, Any]]] = {
    "minimal": ("Outer", {"req": "r"}, {}),
    "full": ("Outer", _FULL_INPUT, {}),
    "coercion": (
        "Outer",
        {"req": 1, "count": "5", "ratio": "2.5", "flag": "false", "user_id": "7"},
        {},
    ),
    "renamed_key_by_field_name": ("Outer", {"req": "r", "renamed": "x"}, {}),
    "none_for_non_optional": ("Outer", {"req": None, "count": None, "inner_default": None}, {}),
    "none_for_optional_nested": ("Outer", {"req": "r", "inner": None, "dc_union": None}, {}),
    "unmatched_union": ("Outer", {"req": "r", "dc_union": {"nope": 1}}, {}),
    "missing_required": ("Required", {"a": "x"}, {}),
    "missing_required_infer_missing": ("Required", {"a": "x"}, {"infer_missing": True}),
    "none_input_infer_missing": ("Required", None, {"infer_missing": True}),
    "nested_missing_required": ("Required", {"a": "x", "b": 1, "inner": {}}, {}),
    "bad_enum": ("Outer", {"req": "r", "color": "green"}, {}),
}


def _outcome(fn: Callable[[], Any]) -> Any:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            result: Any = ("ok", fn())
        except Exception as exc:
            result = ("error", type(exc).__name__, str(exc))
    return result, [(w.category.__name__, str(w.message)) for w in caught]


def _decoded(classes: Dict[str, Any], name: str, kvs: Any, kwargs: Dict[str, Any]) -> Any:
    (status, *rest), caught = _outcome(lambda: classes[name].from_dict(kvs, **kwargs))
    if status == "ok":
        obj = rest[0]
        return ("ok", repr(obj), obj.to_dict(encode_json=True)), caught
    return (status, *rest), caught


@pytest.mark.parametrize("case", sorted(DECODE_INPUTS))
@pytest.mark.parametrize(
    "classes", [OURS, OURS_WITH_REAL_CONFIG], ids=["our_config", "real_config"]
)
def test_from_dict_matches_dataclasses_json(case: str, classes: Dict[str, Any]):
    name, kvs, kwargs = DECODE_INPUTS[case]
    assert _decoded(classes, name, kvs, kwargs) == _decoded(REAL, name, kvs, kwargs)


@pytest.mark.parametrize("case", sorted(DECODE_INPUTS))
def test_real_library_reads_our_config(case: str):
    name, kvs, kwargs = DECODE_INPUTS[case]
    assert _decoded(REAL_WITH_OUR_CONFIG, name, kvs, kwargs) == _decoded(REAL, name, kvs, kwargs)


def _build(classes: Dict[str, Any]) -> Any:
    inner_cls = classes["Inner"]
    return classes["Outer"](
        req="r",
        count=2,
        color=Color.BLUE,
        maybe_color=Color.RED,
        inner=inner_cls(name="i", tags=["a"]),
        inners=[inner_cls(name="x", color=Color.BLUE)],
        by_name={"k": inner_cls(name="v")},
        int_keys={1: "one"},
        numbers=(1, 2),
        pair=(3, "c"),
        unique={"only"},
        new_union=5,
        dc_union=classes["Other"](code=1),
        anything=Color.BLUE,
        raw={
            "ts": datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=_UTC),
            "id": UUID("12345678-1234-5678-1234-567812345678"),
            "amount": Decimal("1.50"),
            "color": Color.RED,
            "nested": [{"color": Color.BLUE}],
        },
        when=datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=_UTC),
        amount=Decimal("9.99"),
        ident=UUID("12345678-1234-5678-1234-567812345678"),
        user_id=UserId(3),
        renamed="n",
        excluded=None,
        empty_excluded=[],
        encoded=datetime.datetime(2026, 1, 2, 3, 4, 5, tzinfo=_UTC),
        other_metadata="m",
    )


ENCODERS: Dict[str, Callable[[Any], Any]] = {
    "to_dict": lambda o: repr(o.to_dict()),
    "to_dict_encode_json": lambda o: o.to_dict(encode_json=True),
    "to_json": lambda o: o.to_json(),
    "to_json_kwargs": lambda o: o.to_json(indent=2, sort_keys=True, separators=(",", ": ")),
    "round_trip": lambda o: repr(type(o).from_json(o.to_json())),
}


@pytest.mark.parametrize("encoder", sorted(ENCODERS))
@pytest.mark.parametrize(
    "classes", [OURS, OURS_WITH_REAL_CONFIG], ids=["our_config", "real_config"]
)
def test_encoding_matches_dataclasses_json(encoder: str, classes: Dict[str, Any]):
    encode = ENCODERS[encoder]
    assert _outcome(lambda: encode(_build(classes))) == _outcome(lambda: encode(_build(REAL)))


def test_from_json_passes_parse_options():
    def parse(classes: Dict[str, Any]) -> Any:
        obj = classes["Outer"].from_json('{"req": "r", "amount": 1.5}', parse_float=Decimal)
        return repr(obj.amount)

    assert parse(OURS) == parse(REAL) == "Decimal('1.5')"


def test_instance_passes_through_from_dict():
    obj = OURS["Inner"](name="n")
    assert OURS["Inner"].from_dict(obj) is obj


def test_nested_instance_passes_through_from_dict():
    inner = OURS["Inner"](name="n")
    assert OURS["Outer"].from_dict({"req": "r", "inner": inner}).inner is inner


# --- self-referencing and TypeVar fields (need module-level classes) --------------------------


@dataclass
class RealNode(dataclasses_json.DataClassJsonMixin):
    name: str
    children: List["RealNode"] = field(default_factory=list)


@dataclass
class OurNode(ours.DataClassJsonMixin):
    name: str
    children: List["OurNode"] = field(default_factory=list)


_TREE = {"name": "root", "children": [{"name": "a", "children": [{"name": "b"}]}]}


def test_self_referencing_field_matches_dataclasses_json():
    real, ours_ = RealNode.from_dict(_TREE), OurNode.from_dict(_TREE)
    assert isinstance(ours_.children[0].children[0], OurNode)
    assert ours_.to_json() == real.to_json()
    assert repr(ours_).replace("OurNode", "Node") == repr(real).replace("RealNode", "Node")


ItemT = TypeVar("ItemT")


@dataclass
class RealBox(dataclasses_json.DataClassJsonMixin, Generic[ItemT]):
    item: ItemT
    items: Dict[str, ItemT] = field(default_factory=dict)


@dataclass
class OurBox(ours.DataClassJsonMixin, Generic[ItemT]):
    item: ItemT
    items: Dict[str, ItemT] = field(default_factory=dict)


@pytest.mark.parametrize(
    "kvs",
    [
        {"item": 1, "items": {"a": "x", "b": 2}},
        {"item": {"name": "root"}, "items": {"a": {"name": "a"}}},
    ],
)
def test_typevar_field_matches_dataclasses_json(kvs: Dict[str, Any]):
    real, ours_ = RealBox.from_dict(kvs), OurBox.from_dict(kvs)
    assert repr(ours_).replace("OurBox", "Box") == repr(real).replace("RealBox", "Box")
    assert ours_.to_json() == real.to_json()
    assert ours_.to_dict() == real.to_dict()


# --- intentional differences -------------------------------------------------------------------


def test_no_schema_attribute():
    # schema() needs marshmallow, and the name would shadow models' `schema` field.
    assert not hasattr(ours.DataClassJsonMixin, "schema")
    for name in ("fields", "type", "dataclass_json_config"):
        assert not hasattr(ours.DataClassJsonMixin, name)


def test_class_level_config_is_not_supported():
    @dataclass
    class Camel(ours.DataClassJsonMixin):
        dataclass_json_config = {"letter_case": lambda s: s.upper()}  # noqa: RUF012

        some_field: str = "x"

    # Class-level letter_case (set by @dataclass_json(letter_case=...)) is ignored.
    assert Camel().to_dict() == {"some_field": "x"}
    assert json.loads(Camel().to_json()) == {"some_field": "x"}
