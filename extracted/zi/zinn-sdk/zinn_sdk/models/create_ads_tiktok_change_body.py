from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.create_ads_tiktok_change_body_action import CreateAdsTiktokChangeBodyAction
from ..models.create_ads_tiktok_change_body_kind import CreateAdsTiktokChangeBodyKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateAdsTiktokChangeBody")


@_attrs_define
class CreateAdsTiktokChangeBody:
    """
    Attributes:
        action (CreateAdsTiktokChangeBodyAction):
        object_id (str):
        kind (CreateAdsTiktokChangeBodyKind | Unset):
        amount_micros (int | Unset): Micros of the account currency (1 unit = 1,000,000).
        audience_ids (list[str] | Unset):
        text (str | Unset):
    """

    action: CreateAdsTiktokChangeBodyAction
    object_id: str
    kind: CreateAdsTiktokChangeBodyKind | Unset = UNSET
    amount_micros: int | Unset = UNSET
    audience_ids: list[str] | Unset = UNSET
    text: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        object_id = self.object_id

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        amount_micros = self.amount_micros

        audience_ids: list[str] | Unset = UNSET
        if not isinstance(self.audience_ids, Unset):
            audience_ids = self.audience_ids

        text = self.text

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "action": action,
                "object_id": object_id,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if amount_micros is not UNSET:
            field_dict["amount_micros"] = amount_micros
        if audience_ids is not UNSET:
            field_dict["audience_ids"] = audience_ids
        if text is not UNSET:
            field_dict["text"] = text

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = CreateAdsTiktokChangeBodyAction(d.pop("action"))

        object_id = d.pop("object_id")

        _kind = d.pop("kind", UNSET)
        kind: CreateAdsTiktokChangeBodyKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = CreateAdsTiktokChangeBodyKind(_kind)

        amount_micros = d.pop("amount_micros", UNSET)

        audience_ids = cast(list[str], d.pop("audience_ids", UNSET))

        text = d.pop("text", UNSET)

        create_ads_tiktok_change_body = cls(
            action=action,
            object_id=object_id,
            kind=kind,
            amount_micros=amount_micros,
            audience_ids=audience_ids,
            text=text,
        )

        return create_ads_tiktok_change_body
