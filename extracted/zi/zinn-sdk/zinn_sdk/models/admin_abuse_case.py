from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_abuse_case_ban_type_0 import AdminAbuseCaseBanType0
    from ..models.admin_abuse_case_payment import AdminAbuseCasePayment


T = TypeVar("T", bound="AdminAbuseCase")


@_attrs_define
class AdminAbuseCase:
    """
    Attributes:
        report_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        report_status (str):
        ban (AdminAbuseCaseBanType0 | None):
        site_id (str | Unset):
        domain (str | Unset):
        platform (str | Unset):
        org_name (str | Unset):
        org_status (str | Unset):
        product_line (str | Unset):
        plan (str | Unset):
        trial (bool | Unset):
        trial_template (str | Unset):
        payments (list[AdminAbuseCasePayment] | Unset):
        signup_at (str | Unset):
        signup_source (str | Unset):
        signals (list[str] | Unset):
        brands (list[str] | Unset):
        ads_conversions (list[str] | Unset):
        admin (str | Unset):
        category (str | Unset):
        site_status (str | Unset):
        fenced (bool | Unset):
        established (str | Unset): Why the account counts as established (empty when it does not).
        verdict (str | Unset):
        scanned_at (str | Unset):
    """

    report_id: UUID
    org_id: UUID
    report_status: str
    ban: AdminAbuseCaseBanType0 | None
    site_id: str | Unset = UNSET
    domain: str | Unset = UNSET
    platform: str | Unset = UNSET
    org_name: str | Unset = UNSET
    org_status: str | Unset = UNSET
    product_line: str | Unset = UNSET
    plan: str | Unset = UNSET
    trial: bool | Unset = UNSET
    trial_template: str | Unset = UNSET
    payments: list[AdminAbuseCasePayment] | Unset = UNSET
    signup_at: str | Unset = UNSET
    signup_source: str | Unset = UNSET
    signals: list[str] | Unset = UNSET
    brands: list[str] | Unset = UNSET
    ads_conversions: list[str] | Unset = UNSET
    admin: str | Unset = UNSET
    category: str | Unset = UNSET
    site_status: str | Unset = UNSET
    fenced: bool | Unset = UNSET
    established: str | Unset = UNSET
    verdict: str | Unset = UNSET
    scanned_at: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_abuse_case_ban_type_0 import AdminAbuseCaseBanType0  # noqa: PLC0415

        report_id = str(self.report_id)

        org_id = str(self.org_id)

        report_status = self.report_status

        ban: dict[str, Any] | None
        if isinstance(self.ban, AdminAbuseCaseBanType0):
            ban = self.ban.to_dict()
        else:
            ban = self.ban

        site_id = self.site_id

        domain = self.domain

        platform = self.platform

        org_name = self.org_name

        org_status = self.org_status

        product_line = self.product_line

        plan = self.plan

        trial = self.trial

        trial_template = self.trial_template

        payments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.payments, Unset):
            payments = []
            for payments_item_data in self.payments:
                payments_item = payments_item_data.to_dict()
                payments.append(payments_item)

        signup_at = self.signup_at

        signup_source = self.signup_source

        signals: list[str] | Unset = UNSET
        if not isinstance(self.signals, Unset):
            signals = self.signals

        brands: list[str] | Unset = UNSET
        if not isinstance(self.brands, Unset):
            brands = self.brands

        ads_conversions: list[str] | Unset = UNSET
        if not isinstance(self.ads_conversions, Unset):
            ads_conversions = self.ads_conversions

        admin = self.admin

        category = self.category

        site_status = self.site_status

        fenced = self.fenced

        established = self.established

        verdict = self.verdict

        scanned_at = self.scanned_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "report_id": report_id,
                "org_id": org_id,
                "report_status": report_status,
                "ban": ban,
            }
        )
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if platform is not UNSET:
            field_dict["platform"] = platform
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if org_status is not UNSET:
            field_dict["org_status"] = org_status
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if plan is not UNSET:
            field_dict["plan"] = plan
        if trial is not UNSET:
            field_dict["trial"] = trial
        if trial_template is not UNSET:
            field_dict["trial_template"] = trial_template
        if payments is not UNSET:
            field_dict["payments"] = payments
        if signup_at is not UNSET:
            field_dict["signup_at"] = signup_at
        if signup_source is not UNSET:
            field_dict["signup_source"] = signup_source
        if signals is not UNSET:
            field_dict["signals"] = signals
        if brands is not UNSET:
            field_dict["brands"] = brands
        if ads_conversions is not UNSET:
            field_dict["ads_conversions"] = ads_conversions
        if admin is not UNSET:
            field_dict["admin"] = admin
        if category is not UNSET:
            field_dict["category"] = category
        if site_status is not UNSET:
            field_dict["site_status"] = site_status
        if fenced is not UNSET:
            field_dict["fenced"] = fenced
        if established is not UNSET:
            field_dict["established"] = established
        if verdict is not UNSET:
            field_dict["verdict"] = verdict
        if scanned_at is not UNSET:
            field_dict["scanned_at"] = scanned_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_abuse_case_ban_type_0 import AdminAbuseCaseBanType0  # noqa: PLC0415
        from ..models.admin_abuse_case_payment import AdminAbuseCasePayment  # noqa: PLC0415

        d = dict(src_dict)
        report_id = UUID(d.pop("report_id"))

        org_id = UUID(d.pop("org_id"))

        report_status = d.pop("report_status")

        def _parse_ban(data: object) -> AdminAbuseCaseBanType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                ban_type_0 = AdminAbuseCaseBanType0.from_dict(data)

                return ban_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminAbuseCaseBanType0 | None, data)

        ban = _parse_ban(d.pop("ban"))

        site_id = d.pop("site_id", UNSET)

        domain = d.pop("domain", UNSET)

        platform = d.pop("platform", UNSET)

        org_name = d.pop("org_name", UNSET)

        org_status = d.pop("org_status", UNSET)

        product_line = d.pop("product_line", UNSET)

        plan = d.pop("plan", UNSET)

        trial = d.pop("trial", UNSET)

        trial_template = d.pop("trial_template", UNSET)

        _payments = d.pop("payments", UNSET)
        payments: list[AdminAbuseCasePayment] | Unset = UNSET
        if _payments is not UNSET:
            payments = []
            for payments_item_data in _payments:
                payments_item = AdminAbuseCasePayment.from_dict(payments_item_data)

                payments.append(payments_item)

        signup_at = d.pop("signup_at", UNSET)

        signup_source = d.pop("signup_source", UNSET)

        signals = cast(list[str], d.pop("signals", UNSET))

        brands = cast(list[str], d.pop("brands", UNSET))

        ads_conversions = cast(list[str], d.pop("ads_conversions", UNSET))

        admin = d.pop("admin", UNSET)

        category = d.pop("category", UNSET)

        site_status = d.pop("site_status", UNSET)

        fenced = d.pop("fenced", UNSET)

        established = d.pop("established", UNSET)

        verdict = d.pop("verdict", UNSET)

        scanned_at = d.pop("scanned_at", UNSET)

        admin_abuse_case = cls(
            report_id=report_id,
            org_id=org_id,
            report_status=report_status,
            ban=ban,
            site_id=site_id,
            domain=domain,
            platform=platform,
            org_name=org_name,
            org_status=org_status,
            product_line=product_line,
            plan=plan,
            trial=trial,
            trial_template=trial_template,
            payments=payments,
            signup_at=signup_at,
            signup_source=signup_source,
            signals=signals,
            brands=brands,
            ads_conversions=ads_conversions,
            admin=admin,
            category=category,
            site_status=site_status,
            fenced=fenced,
            established=established,
            verdict=verdict,
            scanned_at=scanned_at,
        )

        admin_abuse_case.additional_properties = d
        return admin_abuse_case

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
