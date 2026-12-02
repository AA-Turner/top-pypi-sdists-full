from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_hosting_order_create_term_months import PartnerHostingOrderCreateTermMonths
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_hosting_order_create_addons_item import PartnerHostingOrderCreateAddonsItem
    from ..models.partner_hosting_site import PartnerHostingSite


T = TypeVar("T", bound="PartnerHostingOrderCreate")


@_attrs_define
class PartnerHostingOrderCreate:
    """
    Attributes:
        term_months (PartnerHostingOrderCreateTermMonths): The term to sell, in months. A published interval that covers
            it is used as-is; otherwise it is N months of the monthly price, with no discount. Ignored on a trial order,
            which is recorded as one month at 0.
        currency (str):
        return_url (str): As on a domain order.
        cancel_url (str): As on a domain order.
        plan_code (str | Unset): The plan's `code` from `listInAppCatalogPlans`. This or `plan_version_id`.
        plan_version_id (None | Unset | UUID): The plan's current `plan_version_id`. This or `plan_code`.
        trial (bool | Unset): Start the plan's card-free trial instead of selling it: priced at 0, settled with no
            payment step, never converted or charged automatically. One per customer, ever; no `addons`. See the operation
            description. Default: False.
        trial_id (None | Unset | UUID): On a PAID order (`trial` false): the trial this purchase converts — its
            `trial.trial_id`. Optional. When set, the plan must be one of that trial's `subscribe.plan_codes` (any tier of
            the same product line), else `422` `trial_subscribe_other_line`; a trial that is `canceled`, `converted` or not
            yours is `trial_not_convertible`. On payment the trial converts and its site moves onto the new plan.
        replaces_subscription_id (None | Unset | UUID): On a PAID order (`trial` false): the customer's live plan
            subscription this order REPLACES — an upgrade or downgrade (`hosting_orders.version` 7, ADR 0036). Omitted, the
            plan is ADDED beside every plan the customer already holds and nothing is cancelled: a customer may hold any
            number of plans, several on one product line included. Named, exactly that subscription is cancelled when this
            order is fulfilled, and its sites move onto the new plan. Refused `422` with `replaces_not_found` (not a live
            plan of this customer), `replaces_other_line` (a plan on a different product line — buy it as an additional plan
            instead; a plan on a retired line may be replaced by its successor line's plan, e.g. `wordpress` or
            `fleet_enterprise` by the one WordPress line `mainstream`) or `replaces_on_trial` (a trial replaces nothing).
        site (None | PartnerHostingSite | Unset):
        addons (list[PartnerHostingOrderCreateAddonsItem] | Unset):
        billing_country (str | Unset): Overrides the country on the customer's billing profile for this order.
        region (str | Unset): Where the customer chose to be hosted. Refused (`region_unknown` / `region_unavailable`)
            unless we can place a site there today; omitted, our default location. A site without its own `region` takes
            this one.
        locale (str | Unset): The language the payment page opens in. Default: 'en'.
    """

    term_months: PartnerHostingOrderCreateTermMonths
    currency: str
    return_url: str
    cancel_url: str
    plan_code: str | Unset = UNSET
    plan_version_id: None | Unset | UUID = UNSET
    trial: bool | Unset = False
    trial_id: None | Unset | UUID = UNSET
    replaces_subscription_id: None | Unset | UUID = UNSET
    site: None | PartnerHostingSite | Unset = UNSET
    addons: list[PartnerHostingOrderCreateAddonsItem] | Unset = UNSET
    billing_country: str | Unset = UNSET
    region: str | Unset = UNSET
    locale: str | Unset = "en"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.partner_hosting_site import PartnerHostingSite  # noqa: PLC0415

        term_months = self.term_months.value

        currency = self.currency

        return_url = self.return_url

        cancel_url = self.cancel_url

        plan_code = self.plan_code

        plan_version_id: None | str | Unset
        if isinstance(self.plan_version_id, Unset):
            plan_version_id = UNSET
        elif isinstance(self.plan_version_id, UUID):
            plan_version_id = str(self.plan_version_id)
        else:
            plan_version_id = self.plan_version_id

        trial = self.trial

        trial_id: None | str | Unset
        if isinstance(self.trial_id, Unset):
            trial_id = UNSET
        elif isinstance(self.trial_id, UUID):
            trial_id = str(self.trial_id)
        else:
            trial_id = self.trial_id

        replaces_subscription_id: None | str | Unset
        if isinstance(self.replaces_subscription_id, Unset):
            replaces_subscription_id = UNSET
        elif isinstance(self.replaces_subscription_id, UUID):
            replaces_subscription_id = str(self.replaces_subscription_id)
        else:
            replaces_subscription_id = self.replaces_subscription_id

        site: dict[str, Any] | None | Unset
        if isinstance(self.site, Unset):
            site = UNSET
        elif isinstance(self.site, PartnerHostingSite):
            site = self.site.to_dict()
        else:
            site = self.site

        addons: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.addons, Unset):
            addons = []
            for addons_item_data in self.addons:
                addons_item = addons_item_data.to_dict()
                addons.append(addons_item)

        billing_country = self.billing_country

        region = self.region

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "term_months": term_months,
                "currency": currency,
                "return_url": return_url,
                "cancel_url": cancel_url,
            }
        )
        if plan_code is not UNSET:
            field_dict["plan_code"] = plan_code
        if plan_version_id is not UNSET:
            field_dict["plan_version_id"] = plan_version_id
        if trial is not UNSET:
            field_dict["trial"] = trial
        if trial_id is not UNSET:
            field_dict["trial_id"] = trial_id
        if replaces_subscription_id is not UNSET:
            field_dict["replaces_subscription_id"] = replaces_subscription_id
        if site is not UNSET:
            field_dict["site"] = site
        if addons is not UNSET:
            field_dict["addons"] = addons
        if billing_country is not UNSET:
            field_dict["billing_country"] = billing_country
        if region is not UNSET:
            field_dict["region"] = region
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_hosting_order_create_addons_item import PartnerHostingOrderCreateAddonsItem  # noqa: PLC0415
        from ..models.partner_hosting_site import PartnerHostingSite  # noqa: PLC0415

        d = dict(src_dict)
        term_months = PartnerHostingOrderCreateTermMonths(d.pop("term_months"))

        currency = d.pop("currency")

        return_url = d.pop("return_url")

        cancel_url = d.pop("cancel_url")

        plan_code = d.pop("plan_code", UNSET)

        def _parse_plan_version_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                plan_version_id_type_0 = UUID(data)

                return plan_version_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        plan_version_id = _parse_plan_version_id(d.pop("plan_version_id", UNSET))

        trial = d.pop("trial", UNSET)

        def _parse_trial_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                trial_id_type_0 = UUID(data)

                return trial_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        trial_id = _parse_trial_id(d.pop("trial_id", UNSET))

        def _parse_replaces_subscription_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replaces_subscription_id_type_0 = UUID(data)

                return replaces_subscription_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        replaces_subscription_id = _parse_replaces_subscription_id(d.pop("replaces_subscription_id", UNSET))

        def _parse_site(data: object) -> None | PartnerHostingSite | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                site_type_0 = PartnerHostingSite.from_dict(data)

                return site_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PartnerHostingSite | Unset, data)

        site = _parse_site(d.pop("site", UNSET))

        _addons = d.pop("addons", UNSET)
        addons: list[PartnerHostingOrderCreateAddonsItem] | Unset = UNSET
        if _addons is not UNSET:
            addons = []
            for addons_item_data in _addons:
                addons_item = PartnerHostingOrderCreateAddonsItem.from_dict(addons_item_data)

                addons.append(addons_item)

        billing_country = d.pop("billing_country", UNSET)

        region = d.pop("region", UNSET)

        locale = d.pop("locale", UNSET)

        partner_hosting_order_create = cls(
            term_months=term_months,
            currency=currency,
            return_url=return_url,
            cancel_url=cancel_url,
            plan_code=plan_code,
            plan_version_id=plan_version_id,
            trial=trial,
            trial_id=trial_id,
            replaces_subscription_id=replaces_subscription_id,
            site=site,
            addons=addons,
            billing_country=billing_country,
            region=region,
            locale=locale,
        )

        partner_hosting_order_create.additional_properties = d
        return partner_hosting_order_create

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
