from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminActivityItem")


@_attrs_define
class AdminActivityItem:
    """
    Attributes:
        id (str):
        kind (str):
        group (str):
        at (datetime.datetime):
        org_id (None | UUID):
        ref (str): The subject's id, e.g. `server:<uuid>`.
        plan (str):
        product_line (str):
        trial (bool):
        urgent (bool): Already alerted instantly (bans, flags, abuse).
        admin_link (str):
    """

    id: str
    kind: str
    group: str
    at: datetime.datetime
    org_id: None | UUID
    ref: str
    plan: str
    product_line: str
    trial: bool
    urgent: bool
    admin_link: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        kind = self.kind

        group = self.group

        at = self.at.isoformat()

        org_id: None | str
        if isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        ref = self.ref

        plan = self.plan

        product_line = self.product_line

        trial = self.trial

        urgent = self.urgent

        admin_link = self.admin_link

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "group": group,
                "at": at,
                "org_id": org_id,
                "ref": ref,
                "plan": plan,
                "product_line": product_line,
                "trial": trial,
                "urgent": urgent,
                "admin_link": admin_link,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        kind = d.pop("kind")

        group = d.pop("group")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        def _parse_org_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        org_id = _parse_org_id(d.pop("org_id"))

        ref = d.pop("ref")

        plan = d.pop("plan")

        product_line = d.pop("product_line")

        trial = d.pop("trial")

        urgent = d.pop("urgent")

        admin_link = d.pop("admin_link")

        admin_activity_item = cls(
            id=id,
            kind=kind,
            group=group,
            at=at,
            org_id=org_id,
            ref=ref,
            plan=plan,
            product_line=product_line,
            trial=trial,
            urgent=urgent,
            admin_link=admin_link,
        )

        admin_activity_item.additional_properties = d
        return admin_activity_item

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
