from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.panel_product_host_type import PanelProductHostType
from ..models.panel_product_kind import PanelProductKind

T = TypeVar("T", bound="PanelProduct")


@_attrs_define
class PanelProduct:
    """One row of the control-panel picker — an edition, or an extension that attaches to one.

    ⛔ **There is deliberately no cost field.** What Openprovider charges us lives on the catalogue row for the admin
    margin ledger; rendered beside the sell price it is a margin leak — the same reason `ComputeAddOnOffer` carries
    none.

        Attributes:
            code (str): Stable catalogue key — `plesk_vps_web_admin`, `plesk_srv_web_host`, `plesk_wpt_deluxe_pro`.
            kind (PanelProductKind): ⛔ An `extension` is **not** independently installable: it attaches to a base edition
                and is inert without one. Buying one for a machine with no Plesk on it takes the customer's money for something
                that cannot work, so it is refused.
            panel (str): The panel family — `plesk` today.
            host_type (PanelProductHostType): ⛔⛔ **Plesk sells a VPS licence and a dedicated-server licence as different
                SKUs at different money** (measured 2026-08-29: Web Host is `EUR 21.20` for a VPS and `EUR 24.00` for a
                dedicated server). Selling the wrong one gives the customer a key Plesk refuses, on their own machine, where
                nobody can see why. `any` is for extensions that genuinely do not care.
            requires_editions (list[str]): For an extension: the edition codes it may be added to. Empty means any edition.
                ⛔ Several extensions are sold as a *different vendor item per edition* (WP Toolkit Deluxe has an Admin, a Pro
                and a Host SKU), so this is not cosmetic.
            position (int): Sort order on the picker, lowest first. Authored.
            price_minor (int): What the customer pays per month, in integer minor units.
            currency (str): ISO 4217 code the price is quoted in.
    """

    code: str
    kind: PanelProductKind
    panel: str
    host_type: PanelProductHostType
    requires_editions: list[str]
    position: int
    price_minor: int
    currency: str

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        kind = self.kind.value

        panel = self.panel

        host_type = self.host_type.value

        requires_editions = self.requires_editions

        position = self.position

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "code": code,
                "kind": kind,
                "panel": panel,
                "host_type": host_type,
                "requires_editions": requires_editions,
                "position": position,
                "price_minor": price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        kind = PanelProductKind(d.pop("kind"))

        panel = d.pop("panel")

        host_type = PanelProductHostType(d.pop("host_type"))

        requires_editions = cast(list[str], d.pop("requires_editions"))

        position = d.pop("position")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        panel_product = cls(
            code=code,
            kind=kind,
            panel=panel,
            host_type=host_type,
            requires_editions=requires_editions,
            position=position,
            price_minor=price_minor,
            currency=currency,
        )

        return panel_product
