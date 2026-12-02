from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_live_chat_detail_visitor_account_type_0 import AdminLiveChatDetailVisitorAccountType0
    from ..models.admin_live_chat_detail_visitor_attribution import AdminLiveChatDetailVisitorAttribution
    from ..models.admin_live_chat_detail_visitor_previous_tickets_item import (
        AdminLiveChatDetailVisitorPreviousTicketsItem,
    )


T = TypeVar("T", bound="AdminLiveChatDetailVisitor")


@_attrs_define
class AdminLiveChatDetailVisitor:
    """What we already know about the visitor by the e-mail they gave (V1's identity line): a platform account (a hint for
    staff, it grants nothing) and earlier support tickets, newest first.

        Attributes:
            email (str):
            attribution (AdminLiveChatDetailVisitorAttribution): The allow-listed campaign keys the widget sent at the first
                message (the `utm_` keys, `gclid`, `gbraid`, `wbraid`, `fbclid`, `ttclid`, `msclkid`, `ref`) and
                `referrer_host`. Staff only.
            account (AdminLiveChatDetailVisitorAccountType0 | None):
            tickets_total (int):
            previous_tickets (list[AdminLiveChatDetailVisitorPreviousTicketsItem]):
    """

    email: str
    attribution: AdminLiveChatDetailVisitorAttribution
    account: AdminLiveChatDetailVisitorAccountType0 | None
    tickets_total: int
    previous_tickets: list[AdminLiveChatDetailVisitorPreviousTicketsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_live_chat_detail_visitor_account_type_0 import AdminLiveChatDetailVisitorAccountType0  # noqa: PLC0415

        email = self.email

        attribution = self.attribution.to_dict()

        account: dict[str, Any] | None
        if isinstance(self.account, AdminLiveChatDetailVisitorAccountType0):
            account = self.account.to_dict()
        else:
            account = self.account

        tickets_total = self.tickets_total

        previous_tickets = []
        for previous_tickets_item_data in self.previous_tickets:
            previous_tickets_item = previous_tickets_item_data.to_dict()
            previous_tickets.append(previous_tickets_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "email": email,
                "attribution": attribution,
                "account": account,
                "tickets_total": tickets_total,
                "previous_tickets": previous_tickets,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_live_chat_detail_visitor_account_type_0 import AdminLiveChatDetailVisitorAccountType0  # noqa: PLC0415
        from ..models.admin_live_chat_detail_visitor_attribution import AdminLiveChatDetailVisitorAttribution  # noqa: PLC0415
        from ..models.admin_live_chat_detail_visitor_previous_tickets_item import (
            AdminLiveChatDetailVisitorPreviousTicketsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        email = d.pop("email")

        attribution = AdminLiveChatDetailVisitorAttribution.from_dict(d.pop("attribution"))

        def _parse_account(data: object) -> AdminLiveChatDetailVisitorAccountType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                account_type_0 = AdminLiveChatDetailVisitorAccountType0.from_dict(data)

                return account_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminLiveChatDetailVisitorAccountType0 | None, data)

        account = _parse_account(d.pop("account"))

        tickets_total = d.pop("tickets_total")

        previous_tickets = []
        _previous_tickets = d.pop("previous_tickets")
        for previous_tickets_item_data in _previous_tickets:
            previous_tickets_item = AdminLiveChatDetailVisitorPreviousTicketsItem.from_dict(previous_tickets_item_data)

            previous_tickets.append(previous_tickets_item)

        admin_live_chat_detail_visitor = cls(
            email=email,
            attribution=attribution,
            account=account,
            tickets_total=tickets_total,
            previous_tickets=previous_tickets,
        )

        admin_live_chat_detail_visitor.additional_properties = d
        return admin_live_chat_detail_visitor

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
