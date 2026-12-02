from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="TicketDeflectionRequest")


@_attrs_define
class TicketDeflectionRequest:
    """What the customer has typed so far. Every field is optional.

    Attributes:
        subject (str | Unset):
        body (str | Unset):
        site_id (None | Unset | UUID): The site they are asking about. When given, live checks run against it —
            including whether its nameservers still point at us.
        org_id (None | Unset | UUID):
        ask_ai (bool | Unset): Run the AI answer (s1014 L39) and record the deflection. Sent when the customer presses
            "Get an answer" — never while typing, so no model call is made per keystroke. The answer is grounded in the
            published KB and the live catalogue, plus the live checks below. Default: False.
        category (str | Unset): What the problem is about, as the form's category picker sends it.
    """

    subject: str | Unset = UNSET
    body: str | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    org_id: None | Unset | UUID = UNSET
    ask_ai: bool | Unset = False
    category: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subject = self.subject

        body = self.body

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        ask_ai = self.ask_ai

        category = self.category

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if subject is not UNSET:
            field_dict["subject"] = subject
        if body is not UNSET:
            field_dict["body"] = body
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if ask_ai is not UNSET:
            field_dict["ask_ai"] = ask_ai
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subject = d.pop("subject", UNSET)

        body = d.pop("body", UNSET)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

        ask_ai = d.pop("ask_ai", UNSET)

        category = d.pop("category", UNSET)

        ticket_deflection_request = cls(
            subject=subject,
            body=body,
            site_id=site_id,
            org_id=org_id,
            ask_ai=ask_ai,
            category=category,
        )

        ticket_deflection_request.additional_properties = d
        return ticket_deflection_request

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
