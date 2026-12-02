from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.outbound_mail_state_sending_as import OutboundMailStateSendingAs

if TYPE_CHECKING:
    from ..models.outbound_mail_account import OutboundMailAccount
    from ..models.outbound_mail_state_providers_item import OutboundMailStateProvidersItem


T = TypeVar("T", bound="OutboundMailState")


@_attrs_define
class OutboundMailState:
    """Everything the "Email sending" screen needs: what is attached, whether it is live, and the form definition for every
    provider we support.

        Attributes:
            can_configure (bool): Whether this organisation's plan includes its own sending identity - the agency and
                reseller plans do, a plain client plan does not. A claim about the PLAN, never the authorisation: every write
                re-checks it server-side. It travels here so the screen can say "this is part of the agency and reseller plans"
                instead of rendering a form that answers 422.
            account (None | OutboundMailAccount): null when this organisation sends on the platform's account.
            providers (list[OutboundMailStateProvidersItem]): The provider catalogue AND the fields each one needs, served
                from the same definition the API validates against - so the form a customer fills in and the rules it must
                satisfy cannot drift apart across two repositories.
            sending_as (OutboundMailStateSendingAs): Who is actually paying for this organisation's mail right now.
                `platform` whenever no account is attached OR the attached one has not completed its round trip.
            fallback_notice (str): Plain-language explanation shown when `sending_as` is `platform`; empty otherwise. Part
                of the contract rather than presentation - an empty state that does not say who is paying reads as "nothing to
                do here".
            client_orgs_held (int): How many client organisations under this one currently have their non-essential
                notifications held because no own mail provider is connected (owner ruling 2026-09-03). `0` when a usable
                account is attached, when the organisation has no clients, or when its plan does not include an own sending
                identity. Mail a client must receive to use their account - password resets, invoices - is never held.
    """

    can_configure: bool
    account: None | OutboundMailAccount
    providers: list[OutboundMailStateProvidersItem]
    sending_as: OutboundMailStateSendingAs
    fallback_notice: str
    client_orgs_held: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.outbound_mail_account import OutboundMailAccount  # noqa: PLC0415

        can_configure = self.can_configure

        account: dict[str, Any] | None
        if isinstance(self.account, OutboundMailAccount):
            account = self.account.to_dict()
        else:
            account = self.account

        providers = []
        for providers_item_data in self.providers:
            providers_item = providers_item_data.to_dict()
            providers.append(providers_item)

        sending_as = self.sending_as.value

        fallback_notice = self.fallback_notice

        client_orgs_held = self.client_orgs_held

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "can_configure": can_configure,
                "account": account,
                "providers": providers,
                "sending_as": sending_as,
                "fallback_notice": fallback_notice,
                "client_orgs_held": client_orgs_held,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.outbound_mail_account import OutboundMailAccount  # noqa: PLC0415
        from ..models.outbound_mail_state_providers_item import OutboundMailStateProvidersItem  # noqa: PLC0415

        d = dict(src_dict)
        can_configure = d.pop("can_configure")

        def _parse_account(data: object) -> None | OutboundMailAccount:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                account_type_1 = OutboundMailAccount.from_dict(data)

                return account_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OutboundMailAccount, data)

        account = _parse_account(d.pop("account"))

        providers = []
        _providers = d.pop("providers")
        for providers_item_data in _providers:
            providers_item = OutboundMailStateProvidersItem.from_dict(providers_item_data)

            providers.append(providers_item)

        sending_as = OutboundMailStateSendingAs(d.pop("sending_as"))

        fallback_notice = d.pop("fallback_notice")

        client_orgs_held = d.pop("client_orgs_held")

        outbound_mail_state = cls(
            can_configure=can_configure,
            account=account,
            providers=providers,
            sending_as=sending_as,
            fallback_notice=fallback_notice,
            client_orgs_held=client_orgs_held,
        )

        outbound_mail_state.additional_properties = d
        return outbound_mail_state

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
