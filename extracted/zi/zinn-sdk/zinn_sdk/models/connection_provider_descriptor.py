from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.connection_provider_descriptor_allow_list_reason import ConnectionProviderDescriptorAllowListReason
from ..models.connection_provider_descriptor_targets_item import ConnectionProviderDescriptorTargetsItem
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.credential_field import CredentialField


T = TypeVar("T", bound="ConnectionProviderDescriptor")


@_attrs_define
class ConnectionProviderDescriptor:
    """
    Attributes:
        provider (str):
        category (str): The driver category this connection is stored and resolved under.
        vendor (str):
        shapes (list[list[CredentialField]]): **Alternative** credential forms — render the first and offer the rest.
            Cloudflare is the live case: a scoped API token, or the account email plus its Global API Key.
        permissions (list[str]): The permission keys this provider is tested for, in checklist order. Empty means we
            have no permission model for it — ⛔ render that as "we cannot test this provider", never as a satisfied
            checklist.
        required_permissions (list[str]): A subset of `permissions`. The rest are reported for information and can never
            make a credential unusable.
        allow_list_address (str): The source address a customer must add to this vendor's own allow-list, or `""` when
            we cannot honestly give one. **Derived from the MEASURED exit address of the proxy this vendor's egress is
            pinned to** — never the proxy's host (a proxy may exit from an address it does not listen on) and never a
            constant in copy, which would be wrong the day the pool changes with nothing to notice.
            ⛔ Do not substitute anything when it is empty. A plausible wrong address is worse than none: the customer pastes
            it into their registrar, every call is refused, and it reads as our fault. Render `allow_list_reason` instead.
        allow_list_reason (ConnectionProviderDescriptorAllowListReason): Why `allow_list_address` is what it is. A blank
            address has three different meanings and a screen that renders them identically tells the customer nothing they
            can act on:
            `ok` — a measured address; show it. `not_applicable` — this vendor does not allow-list source addresses; show
            nothing. `not_pinned` — it does, and no proxy is pinned for it yet (staff action). `not_measured` — pinned, but
            the health probe has not yet observed an exit address.
        targets (list[ConnectionProviderDescriptorTargetsItem] | Unset): The connection targets the customer may pick,
            default first; `[]` when there is nothing to pick. Cloudflare serves `[cdn, pages]`: `pages` connects the
            account only to host sites on Cloudflare Pages, so it is judged on `pages_edit` alone and no zone is touched.
            Send the pick as `ConnectTokenRequest.target`.
        also_serves (str | Unset): The **second** driver category this one account can also serve, or `""`. On
            Cloudflare that is `dns` — *"use the CDN as the DNS"*, because the same zone both answers queries and fronts the
            origin.

            ⛔ Served rather than hardcoded per client: the rule has one home in the engine, and a client testing for a
            provider name would be a second copy free to drift.
    """

    provider: str
    category: str
    vendor: str
    shapes: list[list[CredentialField]]
    permissions: list[str]
    required_permissions: list[str]
    allow_list_address: str
    allow_list_reason: ConnectionProviderDescriptorAllowListReason
    targets: list[ConnectionProviderDescriptorTargetsItem] | Unset = UNSET
    also_serves: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        category = self.category

        vendor = self.vendor

        shapes = []
        for shapes_item_data in self.shapes:
            shapes_item = []
            for shapes_item_item_data in shapes_item_data:
                shapes_item_item = shapes_item_item_data.to_dict()
                shapes_item.append(shapes_item_item)

            shapes.append(shapes_item)

        permissions = self.permissions

        required_permissions = self.required_permissions

        allow_list_address = self.allow_list_address

        allow_list_reason = self.allow_list_reason.value

        targets: list[str] | Unset = UNSET
        if not isinstance(self.targets, Unset):
            targets = []
            for targets_item_data in self.targets:
                targets_item = targets_item_data.value
                targets.append(targets_item)

        also_serves = self.also_serves

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "category": category,
                "vendor": vendor,
                "shapes": shapes,
                "permissions": permissions,
                "required_permissions": required_permissions,
                "allow_list_address": allow_list_address,
                "allow_list_reason": allow_list_reason,
            }
        )
        if targets is not UNSET:
            field_dict["targets"] = targets
        if also_serves is not UNSET:
            field_dict["also_serves"] = also_serves

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.credential_field import CredentialField  # noqa: PLC0415

        d = dict(src_dict)
        provider = d.pop("provider")

        category = d.pop("category")

        vendor = d.pop("vendor")

        shapes = []
        _shapes = d.pop("shapes")
        for shapes_item_data in _shapes:
            shapes_item = []
            _shapes_item = shapes_item_data
            for shapes_item_item_data in _shapes_item:
                shapes_item_item = CredentialField.from_dict(shapes_item_item_data)

                shapes_item.append(shapes_item_item)

            shapes.append(shapes_item)

        permissions = cast(list[str], d.pop("permissions"))

        required_permissions = cast(list[str], d.pop("required_permissions"))

        allow_list_address = d.pop("allow_list_address")

        allow_list_reason = ConnectionProviderDescriptorAllowListReason(d.pop("allow_list_reason"))

        _targets = d.pop("targets", UNSET)
        targets: list[ConnectionProviderDescriptorTargetsItem] | Unset = UNSET
        if _targets is not UNSET:
            targets = []
            for targets_item_data in _targets:
                targets_item = ConnectionProviderDescriptorTargetsItem(targets_item_data)

                targets.append(targets_item)

        also_serves = d.pop("also_serves", UNSET)

        connection_provider_descriptor = cls(
            provider=provider,
            category=category,
            vendor=vendor,
            shapes=shapes,
            permissions=permissions,
            required_permissions=required_permissions,
            allow_list_address=allow_list_address,
            allow_list_reason=allow_list_reason,
            targets=targets,
            also_serves=also_serves,
        )

        connection_provider_descriptor.additional_properties = d
        return connection_provider_descriptor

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
