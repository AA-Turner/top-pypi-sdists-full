from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialBulkRow")


@_attrs_define
class SocialBulkRow:
    """
    Attributes:
        row (int): The line in the file (the header is line 1).
        ok (bool):
        code (str): Empty when ok, else a machine code such as unknown_channel.
        detail (str):
        channels (list[str]):
        scheduled_at (list[str]): Per channel, the UTC time the post goes out, or empty for a draft.
        post_id (str): The new post, only on an import that wrote.
    """

    row: int
    ok: bool
    code: str
    detail: str
    channels: list[str]
    scheduled_at: list[str]
    post_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        row = self.row

        ok = self.ok

        code = self.code

        detail = self.detail

        channels = self.channels

        scheduled_at = self.scheduled_at

        post_id = self.post_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "row": row,
                "ok": ok,
                "code": code,
                "detail": detail,
                "channels": channels,
                "scheduled_at": scheduled_at,
                "post_id": post_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        row = d.pop("row")

        ok = d.pop("ok")

        code = d.pop("code")

        detail = d.pop("detail")

        channels = cast(list[str], d.pop("channels"))

        scheduled_at = cast(list[str], d.pop("scheduled_at"))

        post_id = d.pop("post_id")

        social_bulk_row = cls(
            row=row,
            ok=ok,
            code=code,
            detail=detail,
            channels=channels,
            scheduled_at=scheduled_at,
            post_id=post_id,
        )

        social_bulk_row.additional_properties = d
        return social_bulk_row

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
