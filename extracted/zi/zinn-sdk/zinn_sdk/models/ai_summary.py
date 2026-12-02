from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_summary_funding_route import AiSummaryFundingRoute

if TYPE_CHECKING:
    from ..models.ai_credential import AiCredential
    from ..models.ai_provider_funding import AiProviderFunding
    from ..models.ai_usage_line import AiUsageLine
    from ..models.site_builder_trial import SiteBuilderTrial


T = TypeVar("T", bound="AiSummary")


@_attrs_define
class AiSummary:
    """
    Attributes:
        credit_balance_micros (int):
        credit_currency (str): The ledger's denomination. USD, with display converted per request off the cached FX
            rates — the same pattern `listExtras` uses, and for the same reason: every provider quotes us in USD and a per-
            currency balance would drift against it on every FX move.
        funding_route (AiSummaryFundingRoute): Which route the NEXT call would take, for the organization as a whole.
            `none` means there is no way to fund one.

            `mixed` is the honest answer when the providers disagree, and it is the common case rather than an edge one: any
            org holding a single BYO key is mixed. A client rendering this word as a sentence about billing **must** read
            `funding_routes` instead — a field that reports "I cannot be summarised" is worth more than one that picks a
            member and presents it as the set.
        funding_routes (list[AiProviderFunding]): Who pays for the next call to each provider, and whether its key
            works.
        included_daily_micros (int):
        included_remaining_micros (int):
        credentials (list[AiCredential]):
        usage_30d (list[AiUsageLine]):
        open_proposals (int):
        site_builder (SiteBuilderTrial): The **one-time** free allowance for the AI site builder. One grant per
            organization, for ever — not monthly, and not per site.

            `granted` is true because the credit was actually posted to the ledger, not because a flag was set: it is
            enforced by a `UNIQUE(org_id, reference)` constraint on the credit table rather than by application code, so it
            cannot drift from the balance it describes. A client may therefore treat it as the authority on whether to offer
            the trial.

            Published on the AI summary rather than on a builder-specific endpoint so an organization-level surface (the
            dashboard Overview) can decide whether to show the offer from the one call it already makes, never one call per
            site.
    """

    credit_balance_micros: int
    credit_currency: str
    funding_route: AiSummaryFundingRoute
    funding_routes: list[AiProviderFunding]
    included_daily_micros: int
    included_remaining_micros: int
    credentials: list[AiCredential]
    usage_30d: list[AiUsageLine]
    open_proposals: int
    site_builder: SiteBuilderTrial
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        credit_balance_micros = self.credit_balance_micros

        credit_currency = self.credit_currency

        funding_route = self.funding_route.value

        funding_routes = []
        for funding_routes_item_data in self.funding_routes:
            funding_routes_item = funding_routes_item_data.to_dict()
            funding_routes.append(funding_routes_item)

        included_daily_micros = self.included_daily_micros

        included_remaining_micros = self.included_remaining_micros

        credentials = []
        for credentials_item_data in self.credentials:
            credentials_item = credentials_item_data.to_dict()
            credentials.append(credentials_item)

        usage_30d = []
        for usage_30d_item_data in self.usage_30d:
            usage_30d_item = usage_30d_item_data.to_dict()
            usage_30d.append(usage_30d_item)

        open_proposals = self.open_proposals

        site_builder = self.site_builder.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "credit_balance_micros": credit_balance_micros,
                "credit_currency": credit_currency,
                "funding_route": funding_route,
                "funding_routes": funding_routes,
                "included_daily_micros": included_daily_micros,
                "included_remaining_micros": included_remaining_micros,
                "credentials": credentials,
                "usage_30d": usage_30d,
                "open_proposals": open_proposals,
                "site_builder": site_builder,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_credential import AiCredential  # noqa: PLC0415
        from ..models.ai_provider_funding import AiProviderFunding  # noqa: PLC0415
        from ..models.ai_usage_line import AiUsageLine  # noqa: PLC0415
        from ..models.site_builder_trial import SiteBuilderTrial  # noqa: PLC0415

        d = dict(src_dict)
        credit_balance_micros = d.pop("credit_balance_micros")

        credit_currency = d.pop("credit_currency")

        funding_route = AiSummaryFundingRoute(d.pop("funding_route"))

        funding_routes = []
        _funding_routes = d.pop("funding_routes")
        for funding_routes_item_data in _funding_routes:
            funding_routes_item = AiProviderFunding.from_dict(funding_routes_item_data)

            funding_routes.append(funding_routes_item)

        included_daily_micros = d.pop("included_daily_micros")

        included_remaining_micros = d.pop("included_remaining_micros")

        credentials = []
        _credentials = d.pop("credentials")
        for credentials_item_data in _credentials:
            credentials_item = AiCredential.from_dict(credentials_item_data)

            credentials.append(credentials_item)

        usage_30d = []
        _usage_30d = d.pop("usage_30d")
        for usage_30d_item_data in _usage_30d:
            usage_30d_item = AiUsageLine.from_dict(usage_30d_item_data)

            usage_30d.append(usage_30d_item)

        open_proposals = d.pop("open_proposals")

        site_builder = SiteBuilderTrial.from_dict(d.pop("site_builder"))

        ai_summary = cls(
            credit_balance_micros=credit_balance_micros,
            credit_currency=credit_currency,
            funding_route=funding_route,
            funding_routes=funding_routes,
            included_daily_micros=included_daily_micros,
            included_remaining_micros=included_remaining_micros,
            credentials=credentials,
            usage_30d=usage_30d,
            open_proposals=open_proposals,
            site_builder=site_builder,
        )

        ai_summary.additional_properties = d
        return ai_summary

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
