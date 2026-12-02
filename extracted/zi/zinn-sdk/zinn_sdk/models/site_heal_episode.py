from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_heal_episode_state import SiteHealEpisodeState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_heal_episode_actions_item import SiteHealEpisodeActionsItem


T = TypeVar("T", bound="SiteHealEpisode")


@_attrs_define
class SiteHealEpisode:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        state (SiteHealEpisodeState):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str | Unset):
        classification (str | Unset): `box_down`, `plugin_fatal`, `theme_fatal`, `quota_full`, `database` (cannot
            connect), `database_empty` (connects, but holds no WordPress site - the customer's), `site_forbidden` (the site
            answers 403 Forbidden from its own access rules - the customer's), `plugins_missing` (an active plugin's folder
            is there but its main file is gone - the customer's, unless one of our own plugin updates touched the site
            within 24 h), `customer_content` (a WordPress site answering 404 whose docroot holds the customer's own files
            but no index file and no WordPress - the customer's, unless one of our own docroot writers (a restore, import,
            move, staging publish, app install, update or clean) wrote the site within 24 h), `site_overloaded` (a
            PHP/WordPress site's server took the request and the site did not answer in time, it was the only site failing
            on that server, and other sites there answered after it started failing - its PHP workers are busy; the
            customer's; an episode still down after 1 h, or once a second site on its server fails, becomes `origin`),
            `redirect_loop` (the site sends visitors round in a redirect loop, or to an address no browser can open, from an
            .htaccess rule of the kind V1's repair turns off - ours: the `htaccess_loop_fix` rung comments the rule out,
            keeps the old file as a version, re-probes and puts the file back if the site is still down),
            `redirect_loop_customer` (a redirect loop from the site's own settings, with no such .htaccess rule - the
            customer's), `disk_full`, or `origin` (empty until classified).
        detail (str | Unset):
        actions (list[SiteHealEpisodeActionsItem] | Unset):
        opened_at (datetime.datetime | None | Unset):
        resolved_at (datetime.datetime | None | Unset):
        notified_down_at (datetime.datetime | None | Unset):
        notified_fixed_at (datetime.datetime | None | Unset):
        dry_run (bool | Unset):
    """

    id: UUID
    site_id: UUID
    state: SiteHealEpisodeState
    org_id: UUID | Unset = UNSET
    domain: str | Unset = UNSET
    classification: str | Unset = UNSET
    detail: str | Unset = UNSET
    actions: list[SiteHealEpisodeActionsItem] | Unset = UNSET
    opened_at: datetime.datetime | None | Unset = UNSET
    resolved_at: datetime.datetime | None | Unset = UNSET
    notified_down_at: datetime.datetime | None | Unset = UNSET
    notified_fixed_at: datetime.datetime | None | Unset = UNSET
    dry_run: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        state = self.state.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        domain = self.domain

        classification = self.classification

        detail = self.detail

        actions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.actions, Unset):
            actions = []
            for actions_item_data in self.actions:
                actions_item = actions_item_data.to_dict()
                actions.append(actions_item)

        opened_at: None | str | Unset
        if isinstance(self.opened_at, Unset):
            opened_at = UNSET
        elif isinstance(self.opened_at, datetime.datetime):
            opened_at = self.opened_at.isoformat()
        else:
            opened_at = self.opened_at

        resolved_at: None | str | Unset
        if isinstance(self.resolved_at, Unset):
            resolved_at = UNSET
        elif isinstance(self.resolved_at, datetime.datetime):
            resolved_at = self.resolved_at.isoformat()
        else:
            resolved_at = self.resolved_at

        notified_down_at: None | str | Unset
        if isinstance(self.notified_down_at, Unset):
            notified_down_at = UNSET
        elif isinstance(self.notified_down_at, datetime.datetime):
            notified_down_at = self.notified_down_at.isoformat()
        else:
            notified_down_at = self.notified_down_at

        notified_fixed_at: None | str | Unset
        if isinstance(self.notified_fixed_at, Unset):
            notified_fixed_at = UNSET
        elif isinstance(self.notified_fixed_at, datetime.datetime):
            notified_fixed_at = self.notified_fixed_at.isoformat()
        else:
            notified_fixed_at = self.notified_fixed_at

        dry_run = self.dry_run

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "siteId": site_id,
                "state": state,
            }
        )
        if org_id is not UNSET:
            field_dict["orgId"] = org_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if classification is not UNSET:
            field_dict["classification"] = classification
        if detail is not UNSET:
            field_dict["detail"] = detail
        if actions is not UNSET:
            field_dict["actions"] = actions
        if opened_at is not UNSET:
            field_dict["openedAt"] = opened_at
        if resolved_at is not UNSET:
            field_dict["resolvedAt"] = resolved_at
        if notified_down_at is not UNSET:
            field_dict["notifiedDownAt"] = notified_down_at
        if notified_fixed_at is not UNSET:
            field_dict["notifiedFixedAt"] = notified_fixed_at
        if dry_run is not UNSET:
            field_dict["dryRun"] = dry_run

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_heal_episode_actions_item import SiteHealEpisodeActionsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("siteId"))

        state = SiteHealEpisodeState(d.pop("state"))

        _org_id = d.pop("orgId", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        domain = d.pop("domain", UNSET)

        classification = d.pop("classification", UNSET)

        detail = d.pop("detail", UNSET)

        _actions = d.pop("actions", UNSET)
        actions: list[SiteHealEpisodeActionsItem] | Unset = UNSET
        if _actions is not UNSET:
            actions = []
            for actions_item_data in _actions:
                actions_item = SiteHealEpisodeActionsItem.from_dict(actions_item_data)

                actions.append(actions_item)

        def _parse_opened_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                opened_at_type_0 = datetime.datetime.fromisoformat(data)

                return opened_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        opened_at = _parse_opened_at(d.pop("openedAt", UNSET))

        def _parse_resolved_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resolved_at_type_0 = datetime.datetime.fromisoformat(data)

                return resolved_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        resolved_at = _parse_resolved_at(d.pop("resolvedAt", UNSET))

        def _parse_notified_down_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_down_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_down_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        notified_down_at = _parse_notified_down_at(d.pop("notifiedDownAt", UNSET))

        def _parse_notified_fixed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_fixed_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_fixed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        notified_fixed_at = _parse_notified_fixed_at(d.pop("notifiedFixedAt", UNSET))

        dry_run = d.pop("dryRun", UNSET)

        site_heal_episode = cls(
            id=id,
            site_id=site_id,
            state=state,
            org_id=org_id,
            domain=domain,
            classification=classification,
            detail=detail,
            actions=actions,
            opened_at=opened_at,
            resolved_at=resolved_at,
            notified_down_at=notified_down_at,
            notified_fixed_at=notified_fixed_at,
            dry_run=dry_run,
        )

        site_heal_episode.additional_properties = d
        return site_heal_episode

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
