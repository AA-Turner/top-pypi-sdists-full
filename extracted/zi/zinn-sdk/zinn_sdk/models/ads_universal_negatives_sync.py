from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_universal_negatives_sync_network import AdsUniversalNegativesSyncNetwork
from ..models.ads_universal_negatives_sync_state import AdsUniversalNegativesSyncState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_universal_negatives_sync_skipped_item import AdsUniversalNegativesSyncSkippedItem


T = TypeVar("T", bound="AdsUniversalNegativesSync")


@_attrs_define
class AdsUniversalNegativesSync:
    """
    Attributes:
        network (AdsUniversalNegativesSyncNetwork):
        state (AdsUniversalNegativesSyncState):
        list_name (str | Unset):
        linked (bool | Unset): Linked to the account (Google) or every campaign (Microsoft).
        entries (int | Unset): Entries on the list as read, ours and the customer's.
        cap (int | Unset):
        terms (int | Unset):
        present (list[str] | Unset):
        missing (list[str] | Unset):
        skipped (list[AdsUniversalNegativesSyncSkippedItem] | Unset): Terms left off because they would block a keyword
            (or a search that converted).
        unlinked_campaigns (int | Unset):
        copies (int | None | Unset): Per-campaign copies the list covers, as read by this run. `null` when this run did
            not read them (Microsoft skips the per-campaign read on a quiet synced account for at most 7 days); never 0 for
            an unread figure.
        copies_read_at (str | Unset): When the per-campaign copies were last actually read (ISO 8601; empty if never).
        copies_removed (int | Unset):
        change_ids (list[UUID] | Unset):
        reason (str | Unset): Why a step did not go out — `accountListFull`, a refusal code such as `notInGoodStanding`,
            `killed` or `notAutomatic`, `unreadBack`, or `vendor`. With `waiting_approval`, `decisionHeld` means the step
            waits for a PERSON because the list covers a campaign the customer holds (`held_campaign`); a person's approve
            of `change_ids[0]` sends it, an API key's or MCP's approval is refused (GATE-PERSON r9).
        held_campaign (str | Unset): The held campaign a `decisionHeld` step waits on a person for (empty otherwise).
        held_campaign_name (str | Unset): That held campaign's name ("" when it could not be read; show `held_campaign`)
            — GATE-PERSON-FU.
    """

    network: AdsUniversalNegativesSyncNetwork
    state: AdsUniversalNegativesSyncState
    list_name: str | Unset = UNSET
    linked: bool | Unset = UNSET
    entries: int | Unset = UNSET
    cap: int | Unset = UNSET
    terms: int | Unset = UNSET
    present: list[str] | Unset = UNSET
    missing: list[str] | Unset = UNSET
    skipped: list[AdsUniversalNegativesSyncSkippedItem] | Unset = UNSET
    unlinked_campaigns: int | Unset = UNSET
    copies: int | None | Unset = UNSET
    copies_read_at: str | Unset = UNSET
    copies_removed: int | Unset = UNSET
    change_ids: list[UUID] | Unset = UNSET
    reason: str | Unset = UNSET
    held_campaign: str | Unset = UNSET
    held_campaign_name: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        network = self.network.value

        state = self.state.value

        list_name = self.list_name

        linked = self.linked

        entries = self.entries

        cap = self.cap

        terms = self.terms

        present: list[str] | Unset = UNSET
        if not isinstance(self.present, Unset):
            present = self.present

        missing: list[str] | Unset = UNSET
        if not isinstance(self.missing, Unset):
            missing = self.missing

        skipped: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.skipped, Unset):
            skipped = []
            for skipped_item_data in self.skipped:
                skipped_item = skipped_item_data.to_dict()
                skipped.append(skipped_item)

        unlinked_campaigns = self.unlinked_campaigns

        copies: int | None | Unset
        if isinstance(self.copies, Unset):
            copies = UNSET
        else:
            copies = self.copies

        copies_read_at = self.copies_read_at

        copies_removed = self.copies_removed

        change_ids: list[str] | Unset = UNSET
        if not isinstance(self.change_ids, Unset):
            change_ids = []
            for change_ids_item_data in self.change_ids:
                change_ids_item = str(change_ids_item_data)
                change_ids.append(change_ids_item)

        reason = self.reason

        held_campaign = self.held_campaign

        held_campaign_name = self.held_campaign_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "network": network,
                "state": state,
            }
        )
        if list_name is not UNSET:
            field_dict["list_name"] = list_name
        if linked is not UNSET:
            field_dict["linked"] = linked
        if entries is not UNSET:
            field_dict["entries"] = entries
        if cap is not UNSET:
            field_dict["cap"] = cap
        if terms is not UNSET:
            field_dict["terms"] = terms
        if present is not UNSET:
            field_dict["present"] = present
        if missing is not UNSET:
            field_dict["missing"] = missing
        if skipped is not UNSET:
            field_dict["skipped"] = skipped
        if unlinked_campaigns is not UNSET:
            field_dict["unlinked_campaigns"] = unlinked_campaigns
        if copies is not UNSET:
            field_dict["copies"] = copies
        if copies_read_at is not UNSET:
            field_dict["copies_read_at"] = copies_read_at
        if copies_removed is not UNSET:
            field_dict["copies_removed"] = copies_removed
        if change_ids is not UNSET:
            field_dict["change_ids"] = change_ids
        if reason is not UNSET:
            field_dict["reason"] = reason
        if held_campaign is not UNSET:
            field_dict["held_campaign"] = held_campaign
        if held_campaign_name is not UNSET:
            field_dict["held_campaign_name"] = held_campaign_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_universal_negatives_sync_skipped_item import AdsUniversalNegativesSyncSkippedItem  # noqa: PLC0415

        d = dict(src_dict)
        network = AdsUniversalNegativesSyncNetwork(d.pop("network"))

        state = AdsUniversalNegativesSyncState(d.pop("state"))

        list_name = d.pop("list_name", UNSET)

        linked = d.pop("linked", UNSET)

        entries = d.pop("entries", UNSET)

        cap = d.pop("cap", UNSET)

        terms = d.pop("terms", UNSET)

        present = cast(list[str], d.pop("present", UNSET))

        missing = cast(list[str], d.pop("missing", UNSET))

        _skipped = d.pop("skipped", UNSET)
        skipped: list[AdsUniversalNegativesSyncSkippedItem] | Unset = UNSET
        if _skipped is not UNSET:
            skipped = []
            for skipped_item_data in _skipped:
                skipped_item = AdsUniversalNegativesSyncSkippedItem.from_dict(skipped_item_data)

                skipped.append(skipped_item)

        unlinked_campaigns = d.pop("unlinked_campaigns", UNSET)

        def _parse_copies(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        copies = _parse_copies(d.pop("copies", UNSET))

        copies_read_at = d.pop("copies_read_at", UNSET)

        copies_removed = d.pop("copies_removed", UNSET)

        _change_ids = d.pop("change_ids", UNSET)
        change_ids: list[UUID] | Unset = UNSET
        if _change_ids is not UNSET:
            change_ids = []
            for change_ids_item_data in _change_ids:
                change_ids_item = UUID(change_ids_item_data)

                change_ids.append(change_ids_item)

        reason = d.pop("reason", UNSET)

        held_campaign = d.pop("held_campaign", UNSET)

        held_campaign_name = d.pop("held_campaign_name", UNSET)

        ads_universal_negatives_sync = cls(
            network=network,
            state=state,
            list_name=list_name,
            linked=linked,
            entries=entries,
            cap=cap,
            terms=terms,
            present=present,
            missing=missing,
            skipped=skipped,
            unlinked_campaigns=unlinked_campaigns,
            copies=copies,
            copies_read_at=copies_read_at,
            copies_removed=copies_removed,
            change_ids=change_ids,
            reason=reason,
            held_campaign=held_campaign,
            held_campaign_name=held_campaign_name,
        )

        ads_universal_negatives_sync.additional_properties = d
        return ads_universal_negatives_sync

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
