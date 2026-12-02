from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.campaign_segment_scope import CampaignSegmentScope
from ..models.campaign_segment_status import CampaignSegmentStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.campaign_segment_condition import CampaignSegmentCondition
    from ..models.campaign_segment_group import CampaignSegmentGroup


T = TypeVar("T", bound="CampaignSegment")


@_attrs_define
class CampaignSegment:
    """
    Attributes:
        id (UUID):
        org_id (UUID): The segment's OWNER, not the orgs it selects.
        scope (CampaignSegmentScope):
        name (str):
        definition (CampaignSegmentCondition | CampaignSegmentGroup): A filter tree. Two node shapes and no third: a
            GROUP (`op` with `children`) or a CONDITION (`field`/`operator`/`value`). `not` takes exactly one child — an
            n-ary `not` reads as "none of these" to one author and "not all of these" to the next, and the difference is a
            campaign sent to the wrong people.
        status (CampaignSegmentStatus):
        description (str | Unset):
        created_by (str | Unset):
        created_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    scope: CampaignSegmentScope
    name: str
    definition: CampaignSegmentCondition | CampaignSegmentGroup
    status: CampaignSegmentStatus
    description: str | Unset = UNSET
    created_by: str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.campaign_segment_group import CampaignSegmentGroup  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        scope = self.scope.value

        name = self.name

        definition: dict[str, Any]
        if isinstance(self.definition, CampaignSegmentGroup):
            definition = self.definition.to_dict()
        else:
            definition = self.definition.to_dict()

        status = self.status.value

        description = self.description

        created_by = self.created_by

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "scope": scope,
                "name": name,
                "definition": definition,
                "status": status,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.campaign_segment_condition import CampaignSegmentCondition  # noqa: PLC0415
        from ..models.campaign_segment_group import CampaignSegmentGroup  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        scope = CampaignSegmentScope(d.pop("scope"))

        name = d.pop("name")

        def _parse_definition(data: object) -> CampaignSegmentCondition | CampaignSegmentGroup:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_campaign_segment_node_type_0 = CampaignSegmentGroup.from_dict(data)

                return componentsschemas_campaign_segment_node_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, dict):
                raise TypeError()
            componentsschemas_campaign_segment_node_type_1 = CampaignSegmentCondition.from_dict(data)

            return componentsschemas_campaign_segment_node_type_1

        definition = _parse_definition(d.pop("definition"))

        status = CampaignSegmentStatus(d.pop("status"))

        description = d.pop("description", UNSET)

        created_by = d.pop("created_by", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        campaign_segment = cls(
            id=id,
            org_id=org_id,
            scope=scope,
            name=name,
            definition=definition,
            status=status,
            description=description,
            created_by=created_by,
            created_at=created_at,
            updated_at=updated_at,
        )

        campaign_segment.additional_properties = d
        return campaign_segment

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
