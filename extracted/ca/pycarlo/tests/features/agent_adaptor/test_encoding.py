from datetime import datetime, timedelta, timezone
from unittest import TestCase

from pycarlo.features.agent_adaptor import (
    TraceOutputError,
    canonical_json,
    format_timestamp,
    parse_timestamp,
    to_unix_nanos,
)
from pycarlo.features.agent_adaptor.encoding import encode_attributes, encode_value

INT64_MAX = 2**63 - 1


class TimestampTests(TestCase):
    # (text, nanoseconds, collected_ts) as the Agentforce converter's _timestamp and _utc
    # produce them.
    AGENTFORCE_VECTORS = [
        ("2026-01-01T00:00:03.123456789Z", 1767225603123456789, "2026-01-01T00:00:03.123456789Z"),
        ("2026-11-30T23:59:59+05:30", 1796063399000000000, "2026-11-30T18:29:59.000000000Z"),
        ("1970-01-01T00:00:00.000000001Z", 1, "1970-01-01T00:00:00.000000001Z"),
    ]

    def test_matches_agentforce(self) -> None:
        for text, nanos, formatted in self.AGENTFORCE_VECTORS:
            self.assertEqual(parse_timestamp(text), nanos)
            self.assertEqual(format_timestamp(nanos), formatted)

    def test_format_is_fixed_width(self) -> None:
        self.assertEqual(len({len(format_timestamp(n)) for n in (0, 1, 10**18, 4 * 10**18)}), 1)

    def test_aware_datetime(self) -> None:
        value = datetime(2026, 1, 1, 5, 30, 0, 123456, tzinfo=timezone(timedelta(hours=5)))
        self.assertEqual(to_unix_nanos(value), parse_timestamp("2026-01-01T00:30:00.123456Z"))

    def test_rejects_naive_and_bad_values(self) -> None:
        for value in [datetime(2026, 1, 1), -1, True, 1.5, "2026-01-01T00:00:00Z"]:
            with self.assertRaises(TraceOutputError):
                to_unix_nanos(value)  # type: ignore[arg-type]
        for text in ["2026-01-01T00:00:00", "2026-02-30T00:00:00Z", "2026-01-01 00:00:00Z"]:
            with self.assertRaises(TraceOutputError):
                parse_timestamp(text)

    def test_int64_max_is_the_limit(self) -> None:
        self.assertEqual(to_unix_nanos(INT64_MAX), INT64_MAX)
        with self.assertRaisesRegex(TraceOutputError, "too far in the future"):
            to_unix_nanos(INT64_MAX + 1)

    def test_far_future_datetime_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "too far in the future"):
            to_unix_nanos(datetime(9999, 12, 31, tzinfo=timezone.utc))

    def test_fraction_past_int64_max_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceOutputError, "too far in the future"):
            parse_timestamp("2262-04-11T23:47:16.999999999Z")


class AttributeTests(TestCase):
    def test_typed_values(self) -> None:
        self.assertEqual(encode_value(42, "k"), {"intValue": "42"})
        self.assertEqual(encode_value(True, "k"), {"boolValue": True})
        self.assertEqual(encode_value(1.5, "k"), {"doubleValue": 1.5})
        self.assertEqual(encode_value("x", "k"), {"stringValue": "x"})
        self.assertEqual(
            encode_value(["a", 1], "k"),
            {"arrayValue": {"values": [{"stringValue": "a"}, {"intValue": "1"}]}},
        )

    def test_rejects_unsupported(self) -> None:
        for value in [float("nan"), float("inf"), 2**63, {"a": 1}, b"x", None, [[1]]]:
            with self.assertRaises(TraceOutputError):
                encode_value(value, "k")

    def test_rejects_lone_surrogates(self) -> None:
        for value in ["a\ud800", ["ok", "a\udfff"]]:
            with self.assertRaisesRegex(TraceOutputError, "valid Unicode"):
                encode_value(value, "k")

    def test_sorted_and_none_dropped(self) -> None:
        self.assertEqual(
            [a["key"] for a in encode_attributes({"b": 1, "a": "x", "c": None})], ["a", "b"]
        )

    def test_canonical_json(self) -> None:
        self.assertEqual(canonical_json({"b": 1, "a": ["é"]}), '{"a":["é"],"b":1}')
