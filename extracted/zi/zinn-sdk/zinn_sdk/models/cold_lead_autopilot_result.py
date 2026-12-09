from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ColdLeadAutopilotResult")


@_attrs_define
class ColdLeadAutopilotResult:
    """The last run. `outcome`: `bought`, `done_today`, `finding` (a Live Find order is being found), `no_new_leads`,
    `not_in_good_standing`, `sequence_finished`, `no_mailbox`, `cap_below_price`, `search_invalid`, `wallet_short`,
    `credits`, `enrol_<code>` or `error`. `live_outcome` (only with `use_live_find`): `finding`, `bought`, `cap_spent`,
    `search_needs_country`, `search_invalid`, `failed_<kind>` or a refusal code. Counts only, never an address.

        Attributes:
            outcome (str | Unset):
            at (datetime.datetime | Unset):
            checked (int | Unset):
            already_contacts (int | Unset):
            bought (int | Unset):
            enrolled (int | Unset):
            purchase_id (UUID | Unset):
            import_id (UUID | Unset):
            live_outcome (str | Unset):
            live_purchase_id (UUID | Unset):
            live_bought (int | Unset):
            live_enrolled (int | Unset):
            live_import_id (UUID | Unset):
    """

    outcome: str | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    checked: int | Unset = UNSET
    already_contacts: int | Unset = UNSET
    bought: int | Unset = UNSET
    enrolled: int | Unset = UNSET
    purchase_id: UUID | Unset = UNSET
    import_id: UUID | Unset = UNSET
    live_outcome: str | Unset = UNSET
    live_purchase_id: UUID | Unset = UNSET
    live_bought: int | Unset = UNSET
    live_enrolled: int | Unset = UNSET
    live_import_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        checked = self.checked

        already_contacts = self.already_contacts

        bought = self.bought

        enrolled = self.enrolled

        purchase_id: str | Unset = UNSET
        if not isinstance(self.purchase_id, Unset):
            purchase_id = str(self.purchase_id)

        import_id: str | Unset = UNSET
        if not isinstance(self.import_id, Unset):
            import_id = str(self.import_id)

        live_outcome = self.live_outcome

        live_purchase_id: str | Unset = UNSET
        if not isinstance(self.live_purchase_id, Unset):
            live_purchase_id = str(self.live_purchase_id)

        live_bought = self.live_bought

        live_enrolled = self.live_enrolled

        live_import_id: str | Unset = UNSET
        if not isinstance(self.live_import_id, Unset):
            live_import_id = str(self.live_import_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if outcome is not UNSET:
            field_dict["outcome"] = outcome
        if at is not UNSET:
            field_dict["at"] = at
        if checked is not UNSET:
            field_dict["checked"] = checked
        if already_contacts is not UNSET:
            field_dict["already_contacts"] = already_contacts
        if bought is not UNSET:
            field_dict["bought"] = bought
        if enrolled is not UNSET:
            field_dict["enrolled"] = enrolled
        if purchase_id is not UNSET:
            field_dict["purchase_id"] = purchase_id
        if import_id is not UNSET:
            field_dict["import_id"] = import_id
        if live_outcome is not UNSET:
            field_dict["live_outcome"] = live_outcome
        if live_purchase_id is not UNSET:
            field_dict["live_purchase_id"] = live_purchase_id
        if live_bought is not UNSET:
            field_dict["live_bought"] = live_bought
        if live_enrolled is not UNSET:
            field_dict["live_enrolled"] = live_enrolled
        if live_import_id is not UNSET:
            field_dict["live_import_id"] = live_import_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = d.pop("outcome", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        checked = d.pop("checked", UNSET)

        already_contacts = d.pop("already_contacts", UNSET)

        bought = d.pop("bought", UNSET)

        enrolled = d.pop("enrolled", UNSET)

        _purchase_id = d.pop("purchase_id", UNSET)
        purchase_id: UUID | Unset
        if isinstance(_purchase_id, Unset):
            purchase_id = UNSET
        else:
            purchase_id = UUID(_purchase_id)

        _import_id = d.pop("import_id", UNSET)
        import_id: UUID | Unset
        if isinstance(_import_id, Unset):
            import_id = UNSET
        else:
            import_id = UUID(_import_id)

        live_outcome = d.pop("live_outcome", UNSET)

        _live_purchase_id = d.pop("live_purchase_id", UNSET)
        live_purchase_id: UUID | Unset
        if isinstance(_live_purchase_id, Unset):
            live_purchase_id = UNSET
        else:
            live_purchase_id = UUID(_live_purchase_id)

        live_bought = d.pop("live_bought", UNSET)

        live_enrolled = d.pop("live_enrolled", UNSET)

        _live_import_id = d.pop("live_import_id", UNSET)
        live_import_id: UUID | Unset
        if isinstance(_live_import_id, Unset):
            live_import_id = UNSET
        else:
            live_import_id = UUID(_live_import_id)

        cold_lead_autopilot_result = cls(
            outcome=outcome,
            at=at,
            checked=checked,
            already_contacts=already_contacts,
            bought=bought,
            enrolled=enrolled,
            purchase_id=purchase_id,
            import_id=import_id,
            live_outcome=live_outcome,
            live_purchase_id=live_purchase_id,
            live_bought=live_bought,
            live_enrolled=live_enrolled,
            live_import_id=live_import_id,
        )

        cold_lead_autopilot_result.additional_properties = d
        return cold_lead_autopilot_result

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
