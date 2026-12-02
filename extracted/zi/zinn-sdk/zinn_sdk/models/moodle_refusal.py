from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

from ..models.moodle_refusal_code import MoodleRefusalCode

if TYPE_CHECKING:
    from ..models.moodle_refusal_params import MoodleRefusalParams


T = TypeVar("T", bound="MoodleRefusal")


@_attrs_define
class MoodleRefusal:
    """Why a Moodle upgrade cannot run. `key` is `refusal.moodleUpgrade.<camel>`; `params` fill it; `message` is the
    English fallback.

        Attributes:
            code (MoodleRefusalCode):
            key (str):
            params (MoodleRefusalParams):
            message (str):
    """

    code: MoodleRefusalCode
    key: str
    params: MoodleRefusalParams
    message: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        key = self.key

        params = self.params.to_dict()

        message = self.message

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "key": key,
                "params": params,
                "message": message,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.moodle_refusal_params import MoodleRefusalParams  # noqa: PLC0415

        d = dict(src_dict)
        code = MoodleRefusalCode(d.pop("code"))

        key = d.pop("key")

        params = MoodleRefusalParams.from_dict(d.pop("params"))

        message = d.pop("message")

        moodle_refusal = cls(
            code=code,
            key=key,
            params=params,
            message=message,
        )

        return moodle_refusal
