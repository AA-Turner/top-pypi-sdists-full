from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_wallet_provider import ClientWalletProvider
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.client_other_float import ClientOtherFloat
    from ..models.client_wallet_entry import ClientWalletEntry
    from ..models.renewal_credit_shortfall import RenewalCreditShortfall
    from ..models.wallet_purse import WalletPurse


T = TypeVar("T", bound="ClientWallet")


@_attrs_define
class ClientWallet:
    """A client's credit balance with their provider. ⛔ The money is the **provider's** float, not Zinn®'s — a liability on
    their books, settled into their payment account.

        Attributes:
            org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            currency (str):
            balance_minor (int): What you are **owed** — the float your provider is holding for you.
            spendable_minor (int): What you can **spend today**. Lower than `balance_minor` when your provider's reseller
                programme is suspended: the deposit is still yours, but nobody is delivering service against it, so offering it
                to spend would be a promise nobody can keep.
            entries (list[ClientWalletEntry]):
            other_floats (list[ClientOtherFloat]): Balances a **previous** provider still holds for you. ⛔ Normally empty. A
                client who changed provider is still owed what the old one took; omitting it would make that money disappear
                from the only screen that reports it.
            reseller_org_id (None | Unset | UUID): The provider whose float this is.
            provider (ClientWalletProvider | Unset): ⭐ **Who is holding this money.** One screen serves both, because
                *"credit you hold with your provider"* is one question whose answer depends on the customer, not on the feature.
                It matters beyond wording: a `reseller` float can be sent back to the card it came from, while `zinn` credit is
                **never** refundable — not even on account closure (owner ruling 2026-08-22). Default:
                ClientWalletProvider.RESELLER.
            purses (list[WalletPurse] | Unset): The owner's *"one ledger, named purses"* — a balance may be restricted to a
                kind of spending. ⛔ Empty for a reseller float, which has no purses. A purse whose authoritative store is
                elsewhere is **absent rather than zero**: a zero would be correct about the credit ledger and wrong about what
                the customer owns.
            renewal_shortfall (None | RenewalCreditShortfall | Unset): DAY-0843: the soonest renewal in the next 7 days that
                is set to be paid from credit and that the credit will not cover, or `null`. Read live, so a top-up clears it at
                once. The screen shows it as a banner with a one-click top-up of `shortfall_minor` (`topup_path` opens the top-
                up form with it filled in).
            top_up_presets_minor (list[int] | Unset): CR-G8: the top-up form's one-press amounts in this wallet's currency,
                integer minor units, ascending. US$10, 25, 50 and 100 converted at the stored rate and rounded up to a round
                figure in the currency (so €10 or ¥2,000, never ¥1,553); each is at or above the smallest top-up taken in the
                currency. Empty when no exchange rate is stored: the form then offers the amount field alone.
    """

    org_id: UUID
    currency: str
    balance_minor: int
    spendable_minor: int
    entries: list[ClientWalletEntry]
    other_floats: list[ClientOtherFloat]
    reseller_org_id: None | Unset | UUID = UNSET
    provider: ClientWalletProvider | Unset = ClientWalletProvider.RESELLER
    purses: list[WalletPurse] | Unset = UNSET
    renewal_shortfall: None | RenewalCreditShortfall | Unset = UNSET
    top_up_presets_minor: list[int] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.renewal_credit_shortfall import RenewalCreditShortfall  # noqa: PLC0415

        org_id = str(self.org_id)

        currency = self.currency

        balance_minor = self.balance_minor

        spendable_minor = self.spendable_minor

        entries = []
        for entries_item_data in self.entries:
            entries_item = entries_item_data.to_dict()
            entries.append(entries_item)

        other_floats = []
        for other_floats_item_data in self.other_floats:
            other_floats_item = other_floats_item_data.to_dict()
            other_floats.append(other_floats_item)

        reseller_org_id: None | str | Unset
        if isinstance(self.reseller_org_id, Unset):
            reseller_org_id = UNSET
        elif isinstance(self.reseller_org_id, UUID):
            reseller_org_id = str(self.reseller_org_id)
        else:
            reseller_org_id = self.reseller_org_id

        provider: str | Unset = UNSET
        if not isinstance(self.provider, Unset):
            provider = self.provider.value

        purses: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.purses, Unset):
            purses = []
            for purses_item_data in self.purses:
                purses_item = purses_item_data.to_dict()
                purses.append(purses_item)

        renewal_shortfall: dict[str, Any] | None | Unset
        if isinstance(self.renewal_shortfall, Unset):
            renewal_shortfall = UNSET
        elif isinstance(self.renewal_shortfall, RenewalCreditShortfall):
            renewal_shortfall = self.renewal_shortfall.to_dict()
        else:
            renewal_shortfall = self.renewal_shortfall

        top_up_presets_minor: list[int] | Unset = UNSET
        if not isinstance(self.top_up_presets_minor, Unset):
            top_up_presets_minor = self.top_up_presets_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "currency": currency,
                "balance_minor": balance_minor,
                "spendable_minor": spendable_minor,
                "entries": entries,
                "other_floats": other_floats,
            }
        )
        if reseller_org_id is not UNSET:
            field_dict["reseller_org_id"] = reseller_org_id
        if provider is not UNSET:
            field_dict["provider"] = provider
        if purses is not UNSET:
            field_dict["purses"] = purses
        if renewal_shortfall is not UNSET:
            field_dict["renewal_shortfall"] = renewal_shortfall
        if top_up_presets_minor is not UNSET:
            field_dict["top_up_presets_minor"] = top_up_presets_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.client_other_float import ClientOtherFloat  # noqa: PLC0415
        from ..models.client_wallet_entry import ClientWalletEntry  # noqa: PLC0415
        from ..models.renewal_credit_shortfall import RenewalCreditShortfall  # noqa: PLC0415
        from ..models.wallet_purse import WalletPurse  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        currency = d.pop("currency")

        balance_minor = d.pop("balance_minor")

        spendable_minor = d.pop("spendable_minor")

        entries = []
        _entries = d.pop("entries")
        for entries_item_data in _entries:
            entries_item = ClientWalletEntry.from_dict(entries_item_data)

            entries.append(entries_item)

        other_floats = []
        _other_floats = d.pop("other_floats")
        for other_floats_item_data in _other_floats:
            other_floats_item = ClientOtherFloat.from_dict(other_floats_item_data)

            other_floats.append(other_floats_item)

        def _parse_reseller_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reseller_org_id_type_0 = UUID(data)

                return reseller_org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        reseller_org_id = _parse_reseller_org_id(d.pop("reseller_org_id", UNSET))

        _provider = d.pop("provider", UNSET)
        provider: ClientWalletProvider | Unset
        if isinstance(_provider, Unset):
            provider = UNSET
        else:
            provider = ClientWalletProvider(_provider)

        _purses = d.pop("purses", UNSET)
        purses: list[WalletPurse] | Unset = UNSET
        if _purses is not UNSET:
            purses = []
            for purses_item_data in _purses:
                purses_item = WalletPurse.from_dict(purses_item_data)

                purses.append(purses_item)

        def _parse_renewal_shortfall(data: object) -> None | RenewalCreditShortfall | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                renewal_shortfall_type_0 = RenewalCreditShortfall.from_dict(data)

                return renewal_shortfall_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RenewalCreditShortfall | Unset, data)

        renewal_shortfall = _parse_renewal_shortfall(d.pop("renewal_shortfall", UNSET))

        top_up_presets_minor = cast(list[int], d.pop("top_up_presets_minor", UNSET))

        client_wallet = cls(
            org_id=org_id,
            currency=currency,
            balance_minor=balance_minor,
            spendable_minor=spendable_minor,
            entries=entries,
            other_floats=other_floats,
            reseller_org_id=reseller_org_id,
            provider=provider,
            purses=purses,
            renewal_shortfall=renewal_shortfall,
            top_up_presets_minor=top_up_presets_minor,
        )

        client_wallet.additional_properties = d
        return client_wallet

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
