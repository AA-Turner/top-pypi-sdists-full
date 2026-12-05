from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_overview_oauth_modes_item import EmailMarketingColdOverviewOauthModesItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdOverview")


@_attrs_define
class EmailMarketingColdOverview:
    """
    Attributes:
        attestation (str): The statement an import confirms (`attested`).
        max_import_rows (int): The most leads one import request takes.
        open_ (bool): Whether Cold Outreach may be used by the organisation.
        cap_ceiling (int): The highest daily cap a mailbox may be set to.
        mailboxes (int): How many mailboxes the organisation has connected.
        leads (int): How many leads the organisation holds (the KPI header and set-up checklist, P5-023).
        oauth_modes (list[EmailMarketingColdOverviewOauthModesItem] | Unset): The sign-in modes offered now ("Sign in
            with Google / Microsoft"): switched on and with the provider's app in place. Empty means connect with an app
            password only.
    """

    attestation: str
    max_import_rows: int
    open_: bool
    cap_ceiling: int
    mailboxes: int
    leads: int
    oauth_modes: list[EmailMarketingColdOverviewOauthModesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        attestation = self.attestation

        max_import_rows = self.max_import_rows

        open_ = self.open_

        cap_ceiling = self.cap_ceiling

        mailboxes = self.mailboxes

        leads = self.leads

        oauth_modes: list[str] | Unset = UNSET
        if not isinstance(self.oauth_modes, Unset):
            oauth_modes = []
            for oauth_modes_item_data in self.oauth_modes:
                oauth_modes_item = oauth_modes_item_data.value
                oauth_modes.append(oauth_modes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "attestation": attestation,
                "max_import_rows": max_import_rows,
                "open": open_,
                "cap_ceiling": cap_ceiling,
                "mailboxes": mailboxes,
                "leads": leads,
            }
        )
        if oauth_modes is not UNSET:
            field_dict["oauth_modes"] = oauth_modes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        attestation = d.pop("attestation")

        max_import_rows = d.pop("max_import_rows")

        open_ = d.pop("open")

        cap_ceiling = d.pop("cap_ceiling")

        mailboxes = d.pop("mailboxes")

        leads = d.pop("leads")

        _oauth_modes = d.pop("oauth_modes", UNSET)
        oauth_modes: list[EmailMarketingColdOverviewOauthModesItem] | Unset = UNSET
        if _oauth_modes is not UNSET:
            oauth_modes = []
            for oauth_modes_item_data in _oauth_modes:
                oauth_modes_item = EmailMarketingColdOverviewOauthModesItem(oauth_modes_item_data)

                oauth_modes.append(oauth_modes_item)

        email_marketing_cold_overview = cls(
            attestation=attestation,
            max_import_rows=max_import_rows,
            open_=open_,
            cap_ceiling=cap_ceiling,
            mailboxes=mailboxes,
            leads=leads,
            oauth_modes=oauth_modes,
        )

        email_marketing_cold_overview.additional_properties = d
        return email_marketing_cold_overview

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
