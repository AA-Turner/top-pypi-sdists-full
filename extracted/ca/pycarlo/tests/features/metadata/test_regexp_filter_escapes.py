import re
from typing import List, Tuple
from unittest import TestCase

from pycarlo.features.metadata import (
    FilterEffectType,
    FilterType,
    MetadataAllowBlockList,
    MetadataFilter,
    MetadataFiltersContainer,
)
from pycarlo.features.metadata.base_allow_block_list import (
    ComparisonType,
    FilterRule,
    RuleCondition,
)

# (pattern, pattern expected in SQL, names that match, names that don't)
CASES: List[Tuple[str, str, List[str], List[str]]] = [
    (r"tmp_\D+", r"tmp_\D+", ["tmp_abc", "TMP_ABC"], ["tmp_123"]),
    (r"tmp_\d+", r"tmp_\d+", ["tmp_123", "TMP_123"], ["tmp_abc"]),
    (r"a\Wb", r"a\Wb", ["a-b", "A-B"], ["axb"]),
    (r"a\Sb", r"a\Sb", ["axb", "AXB"], ["a b"]),
    (r"a\Bb.*", r"a\Bb.*", ["abc", "ABC"], ["a-b"]),
    (r"a.*\B-b", r"a.*\B-b", ["a--b", "A--B"], ["a-b"]),
    # an escaped backslash followed by a regular letter, not the \D class
    (r"A\\D", r"a\\d", ["a\\d", "A\\D"], ["a\\x", "a\\1"]),
    # an escaped backslash followed by the \D class
    (r"A\\\D", r"a\\\D", ["a\\x", "A\\X"], ["a\\1"]),
    (r"TMP_[A-Z]+", r"tmp_[a-z]+", ["tmp_abc", "TMP_ABC", "Tmp_Abc"], ["tmp_123"]),
]


def _container(pattern: str, type: FilterType = FilterType.REGEXP) -> MetadataFiltersContainer:
    return MetadataFiltersContainer(
        metadata_filters=MetadataAllowBlockList(
            filters=[
                MetadataFilter(
                    project="db",
                    dataset="s",
                    table_name=pattern,
                    type=type,
                    effect=FilterEffectType.BLOCK,
                )
            ]
        )
    )


def _sql_pattern(
    pattern: str, type: FilterType = FilterType.REGEXP, force_lowercase: bool = True
) -> str:
    """Returns the pattern get_sql_conditions passes to the encoder."""
    encoded: List[Tuple[str, str, FilterType]] = []

    def encoder(column: str, value: str, filter_type: FilterType) -> str:
        encoded.append((column, value, filter_type))
        return "1=1"

    _container(pattern, type).get_sql_conditions(
        {"table_name": "TABLE_NAME"}, encoder, force_lowercase=force_lowercase
    )
    [(column, value, filter_type)] = encoded
    assert column == ("LOWER(TABLE_NAME)" if force_lowercase else "TABLE_NAME")
    assert filter_type == type
    return value


class TestRegexpFilterEscapes(TestCase):
    def test_in_memory(self):
        for pattern, _, matching, not_matching in CASES:
            container = _container(pattern)
            for name in matching + not_matching:
                with self.subTest(pattern=pattern, name=name):
                    allowed = container.is_metadata_element_allowed(
                        project="db", dataset="s", table_name=name
                    )
                    self.assertEqual(name in not_matching, allowed)

    def test_sql(self):
        for pattern, expected, matching, not_matching in CASES:
            with self.subTest(pattern=pattern):
                sql_pattern = _sql_pattern(pattern)
                self.assertEqual(expected, sql_pattern)
                # the column is lowercased in SQL
                for name in matching:
                    self.assertIsNotNone(re.match(f"^({sql_pattern})$", name.lower()), name)
                for name in not_matching:
                    self.assertIsNone(re.match(f"^({sql_pattern})$", name.lower()), name)

    def test_sql_without_force_lowercase_keeps_pattern(self):
        self.assertEqual(r"TMP_\D+", _sql_pattern(r"TMP_\D+", force_lowercase=False))

    def test_sql_other_filter_types_are_fully_lowercased(self):
        for type in FilterType:
            if type != FilterType.REGEXP:
                with self.subTest(type=type):
                    self.assertEqual(r"a\d", _sql_pattern(r"A\D", type))

    def test_non_string_values_do_not_match(self):
        for comparison_type in ComparisonType:
            for condition_value, value in [("1", 1), (None, "none")]:
                with self.subTest(type=comparison_type, condition=condition_value, value=value):
                    rule = FilterRule(
                        conditions=[
                            RuleCondition(
                                attribute_name="id",
                                value=condition_value,  # type: ignore
                                comparison_type=comparison_type,
                            )
                        ]
                    )
                    self.assertFalse(rule.matches(id=value))

    def test_invalid_regexp_does_not_match(self):
        # \T, \F, \R and \V aren't valid escapes, but their lowercase versions are
        for pattern in [r"a\T", r"a\F", r"a\R", r"a\V", "a("]:
            with self.subTest(pattern=pattern):
                rule = FilterRule(
                    conditions=[
                        RuleCondition(
                            attribute_name="id",
                            value=pattern,
                            comparison_type=ComparisonType.REGEXP,
                        )
                    ]
                )
                with self.assertLogs(
                    "pycarlo.features.metadata.base_allow_block_list", level="WARNING"
                ) as logs:
                    self.assertFalse(rule.matches(id="abc"))
                    self.assertFalse(rule.matches(id="abd"))
                self.assertEqual(1, len(logs.output))
