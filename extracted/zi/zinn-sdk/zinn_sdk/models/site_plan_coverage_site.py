from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SitePlanCoverageSite")


@_attrs_define
class SitePlanCoverageSite:
    """One site a plan covers.

    Attributes:
        site_id (UUID):
        name (str):
        primary_domain (str): The domain the customer types. **Empty while a site is still provisioning** — do not fall
            back to `name`, which would render a link to a hostname that does not resolve.
        product_line (str): This site's OWN product line, which may differ from the plan's.
        status (str):
        is_current (bool): True for the site whose page this is, so the list can mark it rather than making the customer
            match a hostname against the address bar.
        line_mismatch (bool): True when this site's product line differs from the governing plan's — a mainstream site
            on a PBN plan, for instance. Surfaced rather than filtered: it is why a storage card can show two lines' numbers
            (one resource resolved from the plan, another from the site's line default), and a customer is better served
            seeing it than by a list that quietly omits most of their sites.
        line_move_to (str | Unset): P2-113: the hosting type this site can move to (`mainstream` for a Footprint-Free
            site), blank when its line has none. The plan page offers "move a website to another hosting type" only for a
            site where this names one, and hands to that site's own move card (`getSiteLineMove`), which decides the rest.
            Always sent by this engine; absent from an older one reads as blank.
    """

    site_id: UUID
    name: str
    primary_domain: str
    product_line: str
    status: str
    is_current: bool
    line_mismatch: bool
    line_move_to: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        name = self.name

        primary_domain = self.primary_domain

        product_line = self.product_line

        status = self.status

        is_current = self.is_current

        line_mismatch = self.line_mismatch

        line_move_to = self.line_move_to

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "name": name,
                "primary_domain": primary_domain,
                "product_line": product_line,
                "status": status,
                "is_current": is_current,
                "line_mismatch": line_mismatch,
            }
        )
        if line_move_to is not UNSET:
            field_dict["line_move_to"] = line_move_to

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        name = d.pop("name")

        primary_domain = d.pop("primary_domain")

        product_line = d.pop("product_line")

        status = d.pop("status")

        is_current = d.pop("is_current")

        line_mismatch = d.pop("line_mismatch")

        line_move_to = d.pop("line_move_to", UNSET)

        site_plan_coverage_site = cls(
            site_id=site_id,
            name=name,
            primary_domain=primary_domain,
            product_line=product_line,
            status=status,
            is_current=is_current,
            line_mismatch=line_mismatch,
            line_move_to=line_move_to,
        )

        return site_plan_coverage_site
