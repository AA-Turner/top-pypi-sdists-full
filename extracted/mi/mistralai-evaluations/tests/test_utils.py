import dataclasses
import uuid
from datetime import UTC, date, datetime, time
from decimal import Decimal
from enum import Enum

from pydantic import BaseModel

from mistralai.evaluations.utils import serialize_for_json


class SampleModel(BaseModel):
    name: str
    value: int


class Color(Enum):
    RED = "red"
    GREEN = "green"


@dataclasses.dataclass
class Point:
    x: float
    y: float


class TestSerializeForJson:
    def test_primitives(self) -> None:
        assert serialize_for_json(None) is None
        assert serialize_for_json("hello") == "hello"
        assert serialize_for_json(42) == 42
        assert serialize_for_json(3.14) == 3.14
        assert serialize_for_json(True) is True

    def test_dict(self) -> None:
        result = serialize_for_json({"a": 1, "b": "two"})
        assert result == {"a": 1, "b": "two"}

    def test_nested_dict_with_native_types(self) -> None:
        result = serialize_for_json(
            {
                "id": uuid.UUID("12345678-1234-5678-1234-567812345678"),
                "date": date(2025, 1, 1),
            }
        )
        assert result == {
            "id": "12345678-1234-5678-1234-567812345678",
            "date": "2025-01-01",
        }

    def test_list_and_tuple(self) -> None:
        assert serialize_for_json([1, 2, 3]) == [1, 2, 3]
        assert serialize_for_json((1, 2, 3)) == [1, 2, 3]

    def test_set_and_frozenset(self) -> None:
        result = serialize_for_json({1})
        assert result == [1]
        result = serialize_for_json(frozenset({1}))
        assert result == [1]

    def test_datetime(self) -> None:
        assert serialize_for_json(datetime(2025, 6, 15, 10, 30, tzinfo=UTC)) == "2025-06-15T10:30:00Z"

    def test_date(self) -> None:
        assert serialize_for_json(date(2025, 7, 1)) == "2025-07-01"

    def test_time(self) -> None:
        assert serialize_for_json(time(14, 30, 0)) == "14:30:00"

    def test_uuid(self) -> None:
        uid = uuid.UUID("abcdefab-cdef-abcd-efab-cdefabcdefab")
        assert serialize_for_json(uid) == "abcdefab-cdef-abcd-efab-cdefabcdefab"

    def test_enum(self) -> None:
        assert serialize_for_json(Color.RED) == "red"

    def test_decimal(self) -> None:
        assert serialize_for_json(Decimal("3.14")) == "3.14"

    def test_pydantic_model(self) -> None:
        model = SampleModel(name="test", value=42)
        assert serialize_for_json(model) == {"name": "test", "value": 42}

    def test_dataclass(self) -> None:
        point = Point(x=1.0, y=2.0)
        assert serialize_for_json(point) == {"x": 1.0, "y": 2.0}

    def test_unknown_type_falls_back_to_str(self) -> None:
        class Custom:
            def __str__(self) -> str:
                return "custom_value"

        assert serialize_for_json(Custom()) == "custom_value"

    def test_full_input_record(self) -> None:
        """Simulate a realistic input record with mixed Python-native types."""
        record = {
            "query": "What is ML?",
            "doc": SampleModel(name="ML Intro", value=1500),
            "created_at": datetime(2025, 6, 15, 10, 30, tzinfo=UTC),
            "due_date": date(2025, 7, 1),
            "record_id": uuid.UUID("12345678-1234-5678-1234-567812345678"),
            "tags": ["ml", "intro"],
            "color": Color.GREEN,
        }
        result = serialize_for_json(record)
        assert result == {
            "query": "What is ML?",
            "doc": {"name": "ML Intro", "value": 1500},
            "created_at": "2025-06-15T10:30:00Z",
            "due_date": "2025-07-01",
            "record_id": "12345678-1234-5678-1234-567812345678",
            "tags": ["ml", "intro"],
            "color": "green",
        }
