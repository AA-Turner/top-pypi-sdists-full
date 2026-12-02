from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_dns_plan_advisories_item import MigrationDnsPlanAdvisoriesItem
from ..models.migration_dns_plan_blocks_item import MigrationDnsPlanBlocksItem

if TYPE_CHECKING:
    from ..models.migration_planned_record import MigrationPlannedRecord
    from ..models.migration_withheld_record import MigrationWithheldRecord


T = TypeVar("T", bound="MigrationDnsPlan")


@_attrs_define
class MigrationDnsPlan:
    """The **dry run**: exactly what the cutover will do to the zone, before it does it. Computed by the same function the
    cutover publishes from, so it cannot drift from what actually happens.

        Attributes:
            zone (str):
            destination (str): The origin address the site's own records will point at.
            blocked (bool): `true` means the cutover will publish **nothing** and leave the customer's DNS where it is. A
                half-published zone is worse than an unpublished one, because the customer is then authoritative for a zone that
                answers wrongly.
            blocks (list[MigrationDnsPlanBlocksItem]):
            advisories (list[MigrationDnsPlanAdvisoriesItem]):
            publish (list[MigrationPlannedRecord]):
            withheld (list[MigrationWithheldRecord]):
    """

    zone: str
    destination: str
    blocked: bool
    blocks: list[MigrationDnsPlanBlocksItem]
    advisories: list[MigrationDnsPlanAdvisoriesItem]
    publish: list[MigrationPlannedRecord]
    withheld: list[MigrationWithheldRecord]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        zone = self.zone

        destination = self.destination

        blocked = self.blocked

        blocks = []
        for blocks_item_data in self.blocks:
            blocks_item = blocks_item_data.value
            blocks.append(blocks_item)

        advisories = []
        for advisories_item_data in self.advisories:
            advisories_item = advisories_item_data.value
            advisories.append(advisories_item)

        publish = []
        for publish_item_data in self.publish:
            publish_item = publish_item_data.to_dict()
            publish.append(publish_item)

        withheld = []
        for withheld_item_data in self.withheld:
            withheld_item = withheld_item_data.to_dict()
            withheld.append(withheld_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "zone": zone,
                "destination": destination,
                "blocked": blocked,
                "blocks": blocks,
                "advisories": advisories,
                "publish": publish,
                "withheld": withheld,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_planned_record import MigrationPlannedRecord  # noqa: PLC0415
        from ..models.migration_withheld_record import MigrationWithheldRecord  # noqa: PLC0415

        d = dict(src_dict)
        zone = d.pop("zone")

        destination = d.pop("destination")

        blocked = d.pop("blocked")

        blocks = []
        _blocks = d.pop("blocks")
        for blocks_item_data in _blocks:
            blocks_item = MigrationDnsPlanBlocksItem(blocks_item_data)

            blocks.append(blocks_item)

        advisories = []
        _advisories = d.pop("advisories")
        for advisories_item_data in _advisories:
            advisories_item = MigrationDnsPlanAdvisoriesItem(advisories_item_data)

            advisories.append(advisories_item)

        publish = []
        _publish = d.pop("publish")
        for publish_item_data in _publish:
            publish_item = MigrationPlannedRecord.from_dict(publish_item_data)

            publish.append(publish_item)

        withheld = []
        _withheld = d.pop("withheld")
        for withheld_item_data in _withheld:
            withheld_item = MigrationWithheldRecord.from_dict(withheld_item_data)

            withheld.append(withheld_item)

        migration_dns_plan = cls(
            zone=zone,
            destination=destination,
            blocked=blocked,
            blocks=blocks,
            advisories=advisories,
            publish=publish,
            withheld=withheld,
        )

        migration_dns_plan.additional_properties = d
        return migration_dns_plan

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
