from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdSourcesSource")


@_attrs_define
class AdSourcesSource:
    """
    Attributes:
        source (str):
        source_label (str): The configured display name
        visits (int): Landing-page visits from links carrying this utm_source (whole UTC days, read from the edge; real
            browsers only, our own checks left out). Zero for sources the edge read does not cover (only configured ad
            sources are read). BHWDAILY.
        signups (int):
        trials (int):
        paid (int):
        new_mrr_usd_minor (int):
        current_mrr_usd_minor (int):
        paying_accounts (int):
        signup_to_paid_bp (int):
        trial_to_paid_bp (int):
    """

    source: str
    source_label: str
    visits: int
    signups: int
    trials: int
    paid: int
    new_mrr_usd_minor: int
    current_mrr_usd_minor: int
    paying_accounts: int
    signup_to_paid_bp: int
    trial_to_paid_bp: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        source = self.source

        source_label = self.source_label

        visits = self.visits

        signups = self.signups

        trials = self.trials

        paid = self.paid

        new_mrr_usd_minor = self.new_mrr_usd_minor

        current_mrr_usd_minor = self.current_mrr_usd_minor

        paying_accounts = self.paying_accounts

        signup_to_paid_bp = self.signup_to_paid_bp

        trial_to_paid_bp = self.trial_to_paid_bp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "source_label": source_label,
                "visits": visits,
                "signups": signups,
                "trials": trials,
                "paid": paid,
                "new_mrr_usd_minor": new_mrr_usd_minor,
                "current_mrr_usd_minor": current_mrr_usd_minor,
                "paying_accounts": paying_accounts,
                "signup_to_paid_bp": signup_to_paid_bp,
                "trial_to_paid_bp": trial_to_paid_bp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        source = d.pop("source")

        source_label = d.pop("source_label")

        visits = d.pop("visits")

        signups = d.pop("signups")

        trials = d.pop("trials")

        paid = d.pop("paid")

        new_mrr_usd_minor = d.pop("new_mrr_usd_minor")

        current_mrr_usd_minor = d.pop("current_mrr_usd_minor")

        paying_accounts = d.pop("paying_accounts")

        signup_to_paid_bp = d.pop("signup_to_paid_bp")

        trial_to_paid_bp = d.pop("trial_to_paid_bp")

        ad_sources_source = cls(
            source=source,
            source_label=source_label,
            visits=visits,
            signups=signups,
            trials=trials,
            paid=paid,
            new_mrr_usd_minor=new_mrr_usd_minor,
            current_mrr_usd_minor=current_mrr_usd_minor,
            paying_accounts=paying_accounts,
            signup_to_paid_bp=signup_to_paid_bp,
            trial_to_paid_bp=trial_to_paid_bp,
        )

        ad_sources_source.additional_properties = d
        return ad_sources_source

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
