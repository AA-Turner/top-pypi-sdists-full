from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteAppAutoUpdateUpdateNow")


@_attrs_define
class SiteAppAutoUpdateUpdateNow:
    """The FREE manual update (`runSiteAppUpdateNow`), offered whether or not the paid add-on is bought. Not offered for
    WordPress or WooCommerce.

        Attributes:
            available (bool): Whether the site's app can be updated by hand from the panel.
            running (bool): A manual update is in flight; poll until it is false.
            refusal (None | str): Why "Update now" would be refused right now (`refusal.appUpdateNow.*`), or null.
    """

    available: bool
    running: bool
    refusal: None | str

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        running = self.running

        refusal: None | str
        refusal = self.refusal

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "available": available,
                "running": running,
                "refusal": refusal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        running = d.pop("running")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        site_app_auto_update_update_now = cls(
            available=available,
            running=running,
            refusal=refusal,
        )

        return site_app_auto_update_update_now
