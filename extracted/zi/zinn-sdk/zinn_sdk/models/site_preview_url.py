from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SitePreviewUrl")


@_attrs_define
class SitePreviewUrl:
    """One hostname at which a site is reachable before its own DNS points at us. Read from the hosting platform, never
    derived from the site's name.

        Attributes:
            domain (str): The customer's own domain that this preview host stands in for. Example: example.co.uk.
            host (str): The preview hostname the platform serves today. Example: example-co-uk.zinnhosting.com.
            url (str): The URL a customer can open. Always `https://`. Example: https://example-co-uk.zinnhosting.com/.
            vendor_branded (bool): True when `host` is **not** under our configured preview domain — a docs/62 §3.7 breach
                (no vendor-branded URL is ever shown to a customer). Reported so staff can see it; a client must never offer
                such a URL to a customer.
            platform (bool): True when Zinn® mints and serves this address, false when it is the hosting vendor's own. It is
                the discriminator for everything a client says about the address's lifetime: a platform address is withdrawn a
                fortnight after the customer's own domain starts reaching us, and is re-issued automatically if their DNS later
                moves away again; a vendor address does neither. Example: True.
            retires_at (datetime.datetime | None): When this address will be withdrawn, or `null` while nothing is counting
                down.

                ⛔ `null` means two different things and a client must not collapse them. On a **vendor** address it means the
                address never expires. On a **platform** address it means the customer's own domain is not reaching us yet, so
                the countdown has not started — the correct sentence there is "until your domain points at us", never "expiry
                unknown". Read `platform` to tell them apart. Example: 2026-09-22T09:00:00Z.
    """

    domain: str
    host: str
    url: str
    vendor_branded: bool
    platform: bool
    retires_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        host = self.host

        url = self.url

        vendor_branded = self.vendor_branded

        platform = self.platform

        retires_at: None | str
        if isinstance(self.retires_at, datetime.datetime):
            retires_at = self.retires_at.isoformat()
        else:
            retires_at = self.retires_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "domain": domain,
                "host": host,
                "url": url,
                "vendor_branded": vendor_branded,
                "platform": platform,
                "retires_at": retires_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        host = d.pop("host")

        url = d.pop("url")

        vendor_branded = d.pop("vendor_branded")

        platform = d.pop("platform")

        def _parse_retires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                retires_at_type_0 = datetime.datetime.fromisoformat(data)

                return retires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        retires_at = _parse_retires_at(d.pop("retires_at"))

        site_preview_url = cls(
            domain=domain,
            host=host,
            url=url,
            vendor_branded=vendor_branded,
            platform=platform,
            retires_at=retires_at,
        )

        return site_preview_url
