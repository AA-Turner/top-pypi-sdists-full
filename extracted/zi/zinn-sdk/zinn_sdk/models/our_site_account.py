from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.our_site_account_category import OurSiteAccountCategory
from ..models.our_site_account_intake import OurSiteAccountIntake
from ..models.our_site_account_scope import OurSiteAccountScope

T = TypeVar("T", bound="OurSiteAccount")


@_attrs_define
class OurSiteAccount:
    """Which provider account serves one category for one of the platform's own names. `account_ref` is the vendor's own
    account identifier, so *"is this OUR account or a pool one?"* is answerable from the row rather than from how the
    label happens to be worded — and `intake: private` is the flag that says an account is ours and is never elected for
    a customer.

        Attributes:
            category (OurSiteAccountCategory): The driver category this placement is for.
            label (str):  Example: cf-031.
            vendor (str):  Example: cloudflare.
            account_ref (str): What the vendor calls the account — its **display name** where it reports one, and its id
                only where it does not. ⛔ Not a stable identifier and **not comparable across rows**: `cloudflare_cdn.py`
                discovers it as `account.name or account.id`, so one Cloudflare account reads as its display name on a row the
                CDN probe has refreshed and as `5e4a8557…` on one it has not — and a reader diffing the two concludes they are
                different accounts. Use `intake` and `scope` to tell ours from a pool account; this field is for a human to
                recognise, never for a comparison. Example: Cf31@pbn.ltd's Account.
            scope (OurSiteAccountScope): Whose account it is.
            intake (OurSiteAccountIntake): Whether the account takes new placements. `private` means ours and never elected
                for a customer; `closed` means retiring; `open` means it is in the customer pool.
    """

    category: OurSiteAccountCategory
    label: str
    vendor: str
    account_ref: str
    scope: OurSiteAccountScope
    intake: OurSiteAccountIntake

    def to_dict(self) -> dict[str, Any]:
        category = self.category.value

        label = self.label

        vendor = self.vendor

        account_ref = self.account_ref

        scope = self.scope.value

        intake = self.intake.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "category": category,
                "label": label,
                "vendor": vendor,
                "account_ref": account_ref,
                "scope": scope,
                "intake": intake,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        category = OurSiteAccountCategory(d.pop("category"))

        label = d.pop("label")

        vendor = d.pop("vendor")

        account_ref = d.pop("account_ref")

        scope = OurSiteAccountScope(d.pop("scope"))

        intake = OurSiteAccountIntake(d.pop("intake"))

        our_site_account = cls(
            category=category,
            label=label,
            vendor=vendor,
            account_ref=account_ref,
            scope=scope,
            intake=intake,
        )

        return our_site_account
