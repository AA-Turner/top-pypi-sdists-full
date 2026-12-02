from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_deploy_target_offer_reason import SiteDeployTargetOfferReason
from ..models.stack_type import StackType

T = TypeVar("T", bound="SiteDeployTargetOffer")


@_attrs_define
class SiteDeployTargetOffer:
    """One edge host, and whether this organization may place a site on it.

    Attributes:
        stacks (list[StackType]): The `stack_type` values this edge host can serve — a build's output, so `static` and
            `node`. A client re-filters its stack picker from this when the customer chooses the host. Example: ['node',
            'static'].
        target (str): The value to send as `deploy_target` on `createSite`. Example: netlify.
        connect_provider (str): The `/v1/connections/{provider}` segment an account for this host is connected under —
            what a "connect your account" link points at. Note it is not always the host's own name: Cloudflare Pages is
            connected as `cloudflare` and GitHub Pages as `github`, because one token serves both of that provider's
            categories. Example: netlify.
        connected (bool): Whether this organization holds an active connection to that provider.
        publishes_uploads (bool): `true` when we publish the build to this host. `false` means the content arrives from
            your own repository instead — `render` and `azure_swa` expose no endpoint that accepts file bytes at all — so
            the site is deployed by your push, not by a button here. Said before the choice rather than after it.
        available (bool): Whether `createSite` would accept this `deploy_target` right now. Computed from exactly the
            same check the create performs, so a picker built from this list cannot offer a target the create then refuses.
        reason (SiteDeployTargetOfferReason): Why not, as a stable code — empty when `available` is `true`. A code
            rather than a sentence because this populates a picker that is rendered in 58 languages; the `422` from
            `createSite` carries the English sentence.

            `no_connection` — connect an account for `connect_provider`. `no_allowance` — the `external_deploy_targets`
            allowance is spent; buy more or free a slot. `not_selectable` — not an edge host at all (never returned in this
            list, which contains only edge hosts; reachable from `createSite`). Example: no_connection.
    """

    stacks: list[StackType]
    target: str
    connect_provider: str
    connected: bool
    publishes_uploads: bool
    available: bool
    reason: SiteDeployTargetOfferReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        stacks = []
        for stacks_item_data in self.stacks:
            stacks_item = stacks_item_data.value
            stacks.append(stacks_item)

        target = self.target

        connect_provider = self.connect_provider

        connected = self.connected

        publishes_uploads = self.publishes_uploads

        available = self.available

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "stacks": stacks,
                "target": target,
                "connect_provider": connect_provider,
                "connected": connected,
                "publishes_uploads": publishes_uploads,
                "available": available,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        stacks = []
        _stacks = d.pop("stacks")
        for stacks_item_data in _stacks:
            stacks_item = StackType(stacks_item_data)

            stacks.append(stacks_item)

        target = d.pop("target")

        connect_provider = d.pop("connect_provider")

        connected = d.pop("connected")

        publishes_uploads = d.pop("publishes_uploads")

        available = d.pop("available")

        reason = SiteDeployTargetOfferReason(d.pop("reason"))

        site_deploy_target_offer = cls(
            stacks=stacks,
            target=target,
            connect_provider=connect_provider,
            connected=connected,
            publishes_uploads=publishes_uploads,
            available=available,
            reason=reason,
        )

        site_deploy_target_offer.additional_properties = d
        return site_deploy_target_offer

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
