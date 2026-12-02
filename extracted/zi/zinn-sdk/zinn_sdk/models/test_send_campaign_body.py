from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TestSendCampaignBody")


@_attrs_define
class TestSendCampaignBody:
    """
    Attributes:
        to (str | Unset): Required when the campaign sends by e-mail; ignored otherwise.
        org_id (UUID | Unset):
    """

    to: str | Unset = UNSET
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        to = self.to

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if to is not UNSET:
            field_dict["to"] = to
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        to = d.pop("to", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        test_send_campaign_body = cls(
            to=to,
            org_id=org_id,
        )

        return test_send_campaign_body
