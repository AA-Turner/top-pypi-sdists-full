from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.provider_account_bulk_result_entry_outcome import ProviderAccountBulkResultEntryOutcome
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.account_probe_result import AccountProbeResult


T = TypeVar("T", bound="ProviderAccountBulkResultEntry")


@_attrs_define
class ProviderAccountBulkResultEntry:
    """What happened to ONE submitted account.

    Attributes:
        label (str):
        outcome (ProviderAccountBulkResultEntryOutcome): `skipped` means the label was already in the pool and was left
            untouched — an idempotent re-paste, not an error, and the distinction is what lets "97 skipped, 3 created" read
            as success.
        detail (str): Why, in words an operator can act on — never empty, including on success. A blank cell reads as
            "no answer" rather than "fine".
        unreachable (bool): The vendor REFUSED this credential. Orthogonal to `outcome` — a refused entry is still
            `created`, because the row exists and the secret is in Vault — so a console that colours the row from `outcome`
            alone shows a success tick over a credential that can never be given a site. ⛔ Do not compute this from
            `probe.reachable`: that is also false when we have written no probe for the vendor, which is our missing code
            rather than a verdict on the token.
        id (None | Unset | UUID): The new account's id. Present only for `created`.
        probe (AccountProbeResult | None | Unset): The live probe result, or `null` when no probe was spent. Null on an
            entry whose shape was wrong: the adapter's requirements are known offline, so twenty malformed lines must not
            cost twenty round trips at the vendor to say so.
    """

    label: str
    outcome: ProviderAccountBulkResultEntryOutcome
    detail: str
    unreachable: bool
    id: None | Unset | UUID = UNSET
    probe: AccountProbeResult | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.account_probe_result import AccountProbeResult  # noqa: PLC0415

        label = self.label

        outcome = self.outcome.value

        detail = self.detail

        unreachable = self.unreachable

        id: None | str | Unset
        if isinstance(self.id, Unset):
            id = UNSET
        elif isinstance(self.id, UUID):
            id = str(self.id)
        else:
            id = self.id

        probe: dict[str, Any] | None | Unset
        if isinstance(self.probe, Unset):
            probe = UNSET
        elif isinstance(self.probe, AccountProbeResult):
            probe = self.probe.to_dict()
        else:
            probe = self.probe

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "outcome": outcome,
                "detail": detail,
                "unreachable": unreachable,
            }
        )
        if id is not UNSET:
            field_dict["id"] = id
        if probe is not UNSET:
            field_dict["probe"] = probe

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.account_probe_result import AccountProbeResult  # noqa: PLC0415

        d = dict(src_dict)
        label = d.pop("label")

        outcome = ProviderAccountBulkResultEntryOutcome(d.pop("outcome"))

        detail = d.pop("detail")

        unreachable = d.pop("unreachable")

        def _parse_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                id_type_0 = UUID(data)

                return id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        id = _parse_id(d.pop("id", UNSET))

        def _parse_probe(data: object) -> AccountProbeResult | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                probe_type_1 = AccountProbeResult.from_dict(data)

                return probe_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AccountProbeResult | None | Unset, data)

        probe = _parse_probe(d.pop("probe", UNSET))

        provider_account_bulk_result_entry = cls(
            label=label,
            outcome=outcome,
            detail=detail,
            unreachable=unreachable,
            id=id,
            probe=probe,
        )

        provider_account_bulk_result_entry.additional_properties = d
        return provider_account_bulk_result_entry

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
