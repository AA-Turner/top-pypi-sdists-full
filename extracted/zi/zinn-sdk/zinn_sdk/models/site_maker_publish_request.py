from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_maker_disposition import SiteMakerDisposition
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteMakerPublishRequest")


@_attrs_define
class SiteMakerPublishRequest:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        disposition (SiteMakerDisposition): What to do with what is already on the destination. `add_to` keeps every
            existing byte, `revamp` replaces presentation and keeps content, `replace` is destructive and requires a typed
            confirmation and a completed backup. `wordpress` (offered only on a WordPress or WooCommerce site on our own
            hosting, and its default) builds the draft INSIDE WordPress: a block theme made from the design, one WordPress
            page per built page, the home page set as the front page. Nothing existing is deleted, the previous theme stays
            installed, and a full backup is taken first.
        confirm_hostname (str | Unset): The site's own primary domain, typed by a human. Required for `replace` and
            compared exactly (case and surrounding space are ignored). ⛔ Not a boolean: a flag is satisfied by any client
            that sets it, so it would confirm that a field exists rather than that somebody read the domain.
        install_plugins (list[str] | Unset): Slugs from the curated catalogue. Re-vetted server-side; anything else is
            dropped and counted. The client's list is a request, never an authority.
        include_generated_plugin (bool | Unset): Regenerate and re-scan the custom plugin, and install it if it passes.
            Default: False.
    """

    site_id: UUID
    disposition: SiteMakerDisposition
    confirm_hostname: str | Unset = UNSET
    install_plugins: list[str] | Unset = UNSET
    include_generated_plugin: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        disposition = self.disposition.value

        confirm_hostname = self.confirm_hostname

        install_plugins: list[str] | Unset = UNSET
        if not isinstance(self.install_plugins, Unset):
            install_plugins = self.install_plugins

        include_generated_plugin = self.include_generated_plugin

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "disposition": disposition,
            }
        )
        if confirm_hostname is not UNSET:
            field_dict["confirm_hostname"] = confirm_hostname
        if install_plugins is not UNSET:
            field_dict["install_plugins"] = install_plugins
        if include_generated_plugin is not UNSET:
            field_dict["include_generated_plugin"] = include_generated_plugin

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        disposition = SiteMakerDisposition(d.pop("disposition"))

        confirm_hostname = d.pop("confirm_hostname", UNSET)

        install_plugins = cast(list[str], d.pop("install_plugins", UNSET))

        include_generated_plugin = d.pop("include_generated_plugin", UNSET)

        site_maker_publish_request = cls(
            site_id=site_id,
            disposition=disposition,
            confirm_hostname=confirm_hostname,
            install_plugins=install_plugins,
            include_generated_plugin=include_generated_plugin,
        )

        site_maker_publish_request.additional_properties = d
        return site_maker_publish_request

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
