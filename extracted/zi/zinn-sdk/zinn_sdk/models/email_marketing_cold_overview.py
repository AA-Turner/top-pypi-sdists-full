from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_cold_overview_oauth_modes_item import EmailMarketingColdOverviewOauthModesItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_cold_overview_trial_type_0 import EmailMarketingColdOverviewTrialType0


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
        leads (int): How many leads the organisation holds (the KPI header and set-up checklist).
        pool_attestation (str | Unset): CB-D3: the statement an import confirms (`pool_basis_attested`) when it shares
            its business contacts with the shared lead pool (`share_to_pool`).
        oauth_modes (list[EmailMarketingColdOverviewOauthModesItem] | Unset): The sign-in modes offered now ("Sign in
            with Google / Microsoft"): switched on and with the provider's app in place. Empty means connect with an app
            password only.
        trial (EmailMarketingColdOverviewTrialType0 | None | Unset): The running free 7-day Cold Outreach trial, or null
            when the organisation has none (a cold plan always wins over a trial). Past a limit the action is refused with
            `refusal.campaigns.coldTrialLimit`; nothing is deleted when the trial ends.
    """

    attestation: str
    max_import_rows: int
    open_: bool
    cap_ceiling: int
    mailboxes: int
    leads: int
    pool_attestation: str | Unset = UNSET
    oauth_modes: list[EmailMarketingColdOverviewOauthModesItem] | Unset = UNSET
    trial: EmailMarketingColdOverviewTrialType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.email_marketing_cold_overview_trial_type_0 import EmailMarketingColdOverviewTrialType0  # noqa: PLC0415

        attestation = self.attestation

        max_import_rows = self.max_import_rows

        open_ = self.open_

        cap_ceiling = self.cap_ceiling

        mailboxes = self.mailboxes

        leads = self.leads

        pool_attestation = self.pool_attestation

        oauth_modes: list[str] | Unset = UNSET
        if not isinstance(self.oauth_modes, Unset):
            oauth_modes = []
            for oauth_modes_item_data in self.oauth_modes:
                oauth_modes_item = oauth_modes_item_data.value
                oauth_modes.append(oauth_modes_item)

        trial: dict[str, Any] | None | Unset
        if isinstance(self.trial, Unset):
            trial = UNSET
        elif isinstance(self.trial, EmailMarketingColdOverviewTrialType0):
            trial = self.trial.to_dict()
        else:
            trial = self.trial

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
        if pool_attestation is not UNSET:
            field_dict["pool_attestation"] = pool_attestation
        if oauth_modes is not UNSET:
            field_dict["oauth_modes"] = oauth_modes
        if trial is not UNSET:
            field_dict["trial"] = trial

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_cold_overview_trial_type_0 import EmailMarketingColdOverviewTrialType0  # noqa: PLC0415

        d = dict(src_dict)
        attestation = d.pop("attestation")

        max_import_rows = d.pop("max_import_rows")

        open_ = d.pop("open")

        cap_ceiling = d.pop("cap_ceiling")

        mailboxes = d.pop("mailboxes")

        leads = d.pop("leads")

        pool_attestation = d.pop("pool_attestation", UNSET)

        _oauth_modes = d.pop("oauth_modes", UNSET)
        oauth_modes: list[EmailMarketingColdOverviewOauthModesItem] | Unset = UNSET
        if _oauth_modes is not UNSET:
            oauth_modes = []
            for oauth_modes_item_data in _oauth_modes:
                oauth_modes_item = EmailMarketingColdOverviewOauthModesItem(oauth_modes_item_data)

                oauth_modes.append(oauth_modes_item)

        def _parse_trial(data: object) -> EmailMarketingColdOverviewTrialType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                trial_type_0 = EmailMarketingColdOverviewTrialType0.from_dict(data)

                return trial_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(EmailMarketingColdOverviewTrialType0 | None | Unset, data)

        trial = _parse_trial(d.pop("trial", UNSET))

        email_marketing_cold_overview = cls(
            attestation=attestation,
            max_import_rows=max_import_rows,
            open_=open_,
            cap_ceiling=cap_ceiling,
            mailboxes=mailboxes,
            leads=leads,
            pool_attestation=pool_attestation,
            oauth_modes=oauth_modes,
            trial=trial,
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
