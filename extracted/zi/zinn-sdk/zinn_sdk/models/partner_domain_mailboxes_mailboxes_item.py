from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_domain_mailboxes_mailboxes_item_state import PartnerDomainMailboxesMailboxesItemState

T = TypeVar("T", bound="PartnerDomainMailboxesMailboxesItem")


@_attrs_define
class PartnerDomainMailboxesMailboxesItem:
    """
    Attributes:
        address (str):
        state (PartnerDomainMailboxesMailboxesItemState): `link_sent` = ready: the customer has been sent the set-
            password link.
        link_sent_at (datetime.datetime | None):
    """

    address: str
    state: PartnerDomainMailboxesMailboxesItemState
    link_sent_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        address = self.address

        state = self.state.value

        link_sent_at: None | str
        if isinstance(self.link_sent_at, datetime.datetime):
            link_sent_at = self.link_sent_at.isoformat()
        else:
            link_sent_at = self.link_sent_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "address": address,
                "state": state,
                "link_sent_at": link_sent_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        address = d.pop("address")

        state = PartnerDomainMailboxesMailboxesItemState(d.pop("state"))

        def _parse_link_sent_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                link_sent_at_type_0 = datetime.datetime.fromisoformat(data)

                return link_sent_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        link_sent_at = _parse_link_sent_at(d.pop("link_sent_at"))

        partner_domain_mailboxes_mailboxes_item = cls(
            address=address,
            state=state,
            link_sent_at=link_sent_at,
        )

        partner_domain_mailboxes_mailboxes_item.additional_properties = d
        return partner_domain_mailboxes_mailboxes_item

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
