"""Operator-owned audience selection for completion-profile notices.

Hosts log warnings before selecting public notices. Developer hosts keep all
notices by default; product hosts can show only consequences of a request.
"""

from enum import StrEnum
from typing import assert_never

from ..completion.profile import CompletionWarning, WarningCode


class CompletionNoticePolicy(StrEnum):
    ALL = "all"
    USER_CONSEQUENCES = "user_consequences"


def public_completion_warnings(
    warnings: tuple[CompletionWarning, ...], policy: CompletionNoticePolicy
) -> tuple[CompletionWarning, ...]:
    if policy is CompletionNoticePolicy.ALL:
        return warnings
    return tuple(warning for warning in warnings if _is_user_consequence(warning.code))


def _is_user_consequence(code: WarningCode) -> bool:
    match code:
        case WarningCode.WINDOW_GUESSED | WarningCode.CATALOGUE_UNAVAILABLE:
            return False
        case (
            WarningCode.IMAGES_REPLACED
            | WarningCode.REASONING_BUDGET_UNAVAILABLE
            | WarningCode.SAMPLING_LEFT_OFF
            | WarningCode.COMPACTION_THRESHOLD_IGNORED
        ):
            return True
        case _:
            assert_never(code)
