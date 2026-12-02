from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_capabilities_site_moves_archive import PartnerCapabilitiesSiteMovesArchive
    from ..models.partner_capabilities_site_moves_plans_item import PartnerCapabilitiesSiteMovesPlansItem


T = TypeVar("T", bound="PartnerCapabilitiesSiteMoves")


@_attrs_define
class PartnerCapabilitiesSiteMoves:
    """The site-move contract (`createPartnerSiteMove`). Every value is derived: `served` from the mounted route, `plans`
    from the same functions a move is refused on.

        Attributes:
            version (int): `2` added `dns`, `source`, `step`, `progress`, `elapsed_seconds`, `switch`, `rollback_advised`,
                the customer-DNS watch and `retryPartnerSiteMove`.
            served (bool): `true` when every linked customer may move a site — open your button on this. While `false`, only
                your TEST customer can (`test_customers_only`), and any other customer is refused with `moves_not_open`.
            test_customers_only (bool):
            archive (PartnerCapabilitiesSiteMovesArchive):
            statuses (list[str]):
            refusal_codes (list[str]):
            plans (list[PartnerCapabilitiesSiteMovesPlansItem]):
    """

    version: int
    served: bool
    test_customers_only: bool
    archive: PartnerCapabilitiesSiteMovesArchive
    statuses: list[str]
    refusal_codes: list[str]
    plans: list[PartnerCapabilitiesSiteMovesPlansItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        served = self.served

        test_customers_only = self.test_customers_only

        archive = self.archive.to_dict()

        statuses = self.statuses

        refusal_codes = self.refusal_codes

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "served": served,
                "test_customers_only": test_customers_only,
                "archive": archive,
                "statuses": statuses,
                "refusal_codes": refusal_codes,
                "plans": plans,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_capabilities_site_moves_archive import PartnerCapabilitiesSiteMovesArchive  # noqa: PLC0415
        from ..models.partner_capabilities_site_moves_plans_item import PartnerCapabilitiesSiteMovesPlansItem  # noqa: PLC0415

        d = dict(src_dict)
        version = d.pop("version")

        served = d.pop("served")

        test_customers_only = d.pop("test_customers_only")

        archive = PartnerCapabilitiesSiteMovesArchive.from_dict(d.pop("archive"))

        statuses = cast(list[str], d.pop("statuses"))

        refusal_codes = cast(list[str], d.pop("refusal_codes"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = PartnerCapabilitiesSiteMovesPlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        partner_capabilities_site_moves = cls(
            version=version,
            served=served,
            test_customers_only=test_customers_only,
            archive=archive,
            statuses=statuses,
            refusal_codes=refusal_codes,
            plans=plans,
        )

        partner_capabilities_site_moves.additional_properties = d
        return partner_capabilities_site_moves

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
