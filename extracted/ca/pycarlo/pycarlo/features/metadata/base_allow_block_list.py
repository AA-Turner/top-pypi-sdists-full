import enum
import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Callable, Generic, List, Optional, TypeVar

from pycarlo.common import get_logger
from pycarlo.common.dataclass_json import DataClassJsonMixin

logger = get_logger(__name__)

# For documentation and samples check the link below:
# https://www.notion.so/montecarlodata/Catalog-Schema-Filtering-59edd6eff7f74c94ab6bfca75d2e3ff1


class FilterEffectType(enum.Enum):
    BLOCK = "block"
    ALLOW = "allow"


RuleEffect = FilterEffectType


class FilterType(enum.Enum):
    EXACT_MATCH = "exact_match"
    PREFIX = "prefix"
    SUFFIX = "suffix"
    SUBSTRING = "substring"
    REGEXP = "regexp"


ComparisonType = FilterType

# Type variable for the filter class
FilterRuleT = TypeVar("FilterRuleT", bound="FilterRule")


@lru_cache(maxsize=1024)
def _compile_regexp(pattern: str) -> Optional["re.Pattern[str]"]:
    """
    Returns None for an invalid pattern, so one bad filter doesn't fail the whole collection.
    Cached so the warning isn't logged again for every element checked.
    """
    try:
        return re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        logger.warning(f"Invalid regexp in filter, nothing will match {pattern!r}: {e}")
        return None


@dataclass
class RuleCondition(DataClassJsonMixin):
    attribute_name: str
    value: str
    comparison_type: ComparisonType = ComparisonType.EXACT_MATCH


@dataclass
class FilterRule(DataClassJsonMixin):
    """
    Base class for all filter types. Provides common filtering logic that can be
    shared between different filter implementations (e.g., metadata filters, asset filters).
    """

    conditions: Optional[List[RuleCondition]] = field(default_factory=list)
    effect: RuleEffect = RuleEffect.BLOCK

    def matches(self, force_regexp: bool = False, **kwargs: Any) -> bool:
        """
        Returns True if all properties specified in kwargs match the conditions specified in
        properties of the same name in this object.
        If any of the conditions (for example self.field) is None, that condition will be matched.
        """
        if not kwargs:
            raise ValueError("At least one field needs to be specified for matching")

        # kwargs must match the field names in this class, if any of them do not,
        # invalidate the filter.
        try:
            return all(
                condition.attribute_name not in kwargs
                or self._match(
                    condition=condition,
                    value=kwargs.get(condition.attribute_name),
                    force_regexp=force_regexp,
                )
                for condition in self.conditions or []
            )
        except (AttributeError, TypeError):  # non-string values never match
            return False

    @classmethod
    def _match(cls, condition: RuleCondition, value: Optional[str], force_regexp: bool) -> bool:
        # Field not specified on this object, e.g. self.field=None, which matches everything
        if value is None:
            return False

        # An f-string would turn a missing pattern into "None"
        if condition.value is None:
            return False

        if force_regexp or condition.comparison_type == FilterType.REGEXP:
            # Lowercasing a regexp would change its meaning, for example \D (not a digit) would
            # become \d (a digit)
            regexp = _compile_regexp(f"^{condition.value}$")
            return regexp is not None and regexp.match(value) is not None

        # The comparison is performed case-insensitive (check BaseFilter._safe_match)
        # We can use LOWER here since it is part of standard SQL (like AND/OR/NOT), so including it
        # here is a way to make sure that all comparisons are case-insensitive in the SQL sentences
        # for all engines. Added option to not always LOWER since customers do have lower/upper case
        # databases logged in MC
        filter_value = condition.value.lower()
        value = value.lower()

        if condition.comparison_type == FilterType.PREFIX:
            return value.startswith(filter_value)
        elif condition.comparison_type == FilterType.SUFFIX:
            return value.endswith(filter_value)
        elif condition.comparison_type == FilterType.SUBSTRING:
            return filter_value in value
        else:  # filter_type == FilterType.EXACT_MATCH
            return filter_value == value


@dataclass
class BaseAllowBlockList(Generic[FilterRuleT], DataClassJsonMixin):
    rules: Optional[List[FilterRuleT]] = field(default_factory=list)
    default_effect: RuleEffect = RuleEffect.ALLOW

    @property
    def other_effect(self) -> RuleEffect:
        return RuleEffect.ALLOW if self.default_effect == RuleEffect.BLOCK else RuleEffect.BLOCK

    def get_default_effect_rules(
        self, condition: Optional[Callable[[FilterRuleT], bool]] = None
    ) -> List[FilterRuleT]:
        return list(
            filter(
                lambda f: f.effect == self.default_effect and (condition is None or condition(f)),
                self.rules or [],
            )
        )

    def get_other_effect_rules(
        self, condition: Optional[Callable[[FilterRuleT], bool]] = None
    ) -> List[FilterRuleT]:
        return list(
            filter(
                lambda f: f.effect != self.default_effect and (condition is None or condition(f)),
                self.rules or [],
            )
        )
