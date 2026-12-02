from enum import StrEnum


class ProhibitedTermUpdateMatchType(StrEnum):
    EXACT = "exact"
    REGEX = "regex"
    SUBSTRING = "substring"
    WHOLE_WORD = "whole_word"

    def __str__(self) -> str:
        return str(self.value)
