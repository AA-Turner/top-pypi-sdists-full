from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_suppression_reason import CampaignSuppressionReason
from ..models.campaign_suppression_scope import CampaignSuppressionScope
from ..types import UNSET, Unset

T = TypeVar("T", bound="CampaignSuppression")


@_attrs_define
class CampaignSuppression:
    """
    Attributes:
        id (UUID):
        email (str):
        reason (CampaignSuppressionReason):
        purpose (str):
        scope (CampaignSuppressionScope): `platform` is a deliverability suppression that applies everywhere — a hard
            bounce or a spam complaint. `own` is somebody who left YOUR list.
        note (str | Unset):
        created_at (datetime.datetime | None | Unset):
    """

    id: UUID
    email: str
    reason: CampaignSuppressionReason
    purpose: str
    scope: CampaignSuppressionScope
    note: str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        email = self.email

        reason = self.reason.value

        purpose = self.purpose

        scope = self.scope.value

        note = self.note

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "email": email,
                "reason": reason,
                "purpose": purpose,
                "scope": scope,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        email = d.pop("email")

        reason = CampaignSuppressionReason(d.pop("reason"))

        purpose = d.pop("purpose")

        scope = CampaignSuppressionScope(d.pop("scope"))

        note = d.pop("note", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        campaign_suppression = cls(
            id=id,
            email=email,
            reason=reason,
            purpose=purpose,
            scope=scope,
            note=note,
            created_at=created_at,
        )

        campaign_suppression.additional_properties = d
        return campaign_suppression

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
