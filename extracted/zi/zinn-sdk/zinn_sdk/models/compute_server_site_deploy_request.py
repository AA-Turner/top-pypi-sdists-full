from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeServerSiteDeployRequest")


@_attrs_define
class ComputeServerSiteDeployRequest:
    """
    Attributes:
        primary_domain (str):
        application (str):
        php_version (str | Unset):
        product_line (str | Unset): P3-016. One of the list's `product_lines`; blank or absent is `mainstream`. Any
            other value is refused `bad_product_line`.
    """

    primary_domain: str
    application: str
    php_version: str | Unset = UNSET
    product_line: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        primary_domain = self.primary_domain

        application = self.application

        php_version = self.php_version

        product_line = self.product_line

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "primary_domain": primary_domain,
                "application": application,
            }
        )
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if product_line is not UNSET:
            field_dict["product_line"] = product_line

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        primary_domain = d.pop("primary_domain")

        application = d.pop("application")

        php_version = d.pop("php_version", UNSET)

        product_line = d.pop("product_line", UNSET)

        compute_server_site_deploy_request = cls(
            primary_domain=primary_domain,
            application=application,
            php_version=php_version,
            product_line=product_line,
        )

        return compute_server_site_deploy_request
