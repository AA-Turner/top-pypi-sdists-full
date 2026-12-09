from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.post_lead_store_share_verdicts_response_200_verdicts_additional_property_project import (
    PostLeadStoreShareVerdictsResponse200VerdictsAdditionalPropertyProject,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="PostLeadStoreShareVerdictsResponse200VerdictsAdditionalProperty")


@_attrs_define
class PostLeadStoreShareVerdictsResponse200VerdictsAdditionalProperty:
    """
    Attributes:
        status (str):
        sub_status (str):
        checked_at (datetime.datetime):
        project (PostLeadStoreShareVerdictsResponse200VerdictsAdditionalPropertyProject):
        suppressed (bool | Unset): Present and true when the answer comes from the shared suppression list, not a check.
    """

    status: str
    sub_status: str
    checked_at: datetime.datetime
    project: PostLeadStoreShareVerdictsResponse200VerdictsAdditionalPropertyProject
    suppressed: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        sub_status = self.sub_status

        checked_at = self.checked_at.isoformat()

        project = self.project.value

        suppressed = self.suppressed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "sub_status": sub_status,
                "checked_at": checked_at,
                "project": project,
            }
        )
        if suppressed is not UNSET:
            field_dict["suppressed"] = suppressed

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        sub_status = d.pop("sub_status")

        checked_at = datetime.datetime.fromisoformat(d.pop("checked_at"))

        project = PostLeadStoreShareVerdictsResponse200VerdictsAdditionalPropertyProject(d.pop("project"))

        suppressed = d.pop("suppressed", UNSET)

        post_lead_store_share_verdicts_response_200_verdicts_additional_property = cls(
            status=status,
            sub_status=sub_status,
            checked_at=checked_at,
            project=project,
            suppressed=suppressed,
        )

        post_lead_store_share_verdicts_response_200_verdicts_additional_property.additional_properties = d
        return post_lead_store_share_verdicts_response_200_verdicts_additional_property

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
