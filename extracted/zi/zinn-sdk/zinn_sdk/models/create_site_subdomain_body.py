from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.create_site_subdomain_body_stack_type import CreateSiteSubdomainBodyStackType
from ..types import UNSET, Unset

T = TypeVar("T", bound="CreateSiteSubdomainBody")


@_attrs_define
class CreateSiteSubdomainBody:
    """
    Attributes:
        name (str): The subdomain to add. What the vendor actually created comes back in `SiteSubdomain.name`, and that
            — never this — is what the client shows. Example: blog.example.com.
        stack_type (CreateSiteSubdomainBodyStackType | Unset): What the subdomain should run. ⚖️ Owner ruling 2026-09-01
            — a new subdomain *"will start as whatever they select"*. `static` and `php` give an empty document root to
            upload or deploy into, which is what a subdomain is on every panel; `wordpress`/`woocommerce` install WordPress
            into it, sharing the account's database under its own table prefix.

            ⛔ **Own fleet only.** Sent for a site on a resold package it is a `422`, never ignored — there is no stack we
            install there, and silently dropping the choice would tell a customer their subdomain runs WordPress when it is
            an empty folder. Stacks that need their own runtime (`node`, one-click apps, Nextcloud) are refused with the
            sentence naming the door to use instead: they are their own site. Default:
            CreateSiteSubdomainBodyStackType.STATIC. Example: wordpress.
    """

    name: str
    stack_type: CreateSiteSubdomainBodyStackType | Unset = CreateSiteSubdomainBodyStackType.STATIC

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        stack_type: str | Unset = UNSET
        if not isinstance(self.stack_type, Unset):
            stack_type = self.stack_type.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
            }
        )
        if stack_type is not UNSET:
            field_dict["stack_type"] = stack_type

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        _stack_type = d.pop("stack_type", UNSET)
        stack_type: CreateSiteSubdomainBodyStackType | Unset
        if isinstance(_stack_type, Unset):
            stack_type = UNSET
        else:
            stack_type = CreateSiteSubdomainBodyStackType(_stack_type)

        create_site_subdomain_body = cls(
            name=name,
            stack_type=stack_type,
        )

        return create_site_subdomain_body
