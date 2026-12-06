from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.trial_fit_sites_item import TrialFitSitesItem


T = TypeVar("T", bound="TrialFit")


@_attrs_define
class TrialFit:
    """A trial's unbound sites against a plan's site limit (ANS-OVERCAP).

    Attributes:
        trial_id (UUID):
        site_count (int):
        plan_holds (int | None): Sites the plan holds; null when it has no site limit.
        fits (bool):
        sites (list[TrialFitSitesItem]):
        keep_site_ids (list[UUID]):
        fitting_plan_code (None | str): The smallest active plan on the same line that holds every site.
        fitting_plan_name (None | str):
    """

    trial_id: UUID
    site_count: int
    plan_holds: int | None
    fits: bool
    sites: list[TrialFitSitesItem]
    keep_site_ids: list[UUID]
    fitting_plan_code: None | str
    fitting_plan_name: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        trial_id = str(self.trial_id)

        site_count = self.site_count

        plan_holds: int | None
        plan_holds = self.plan_holds

        fits = self.fits

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        keep_site_ids = []
        for keep_site_ids_item_data in self.keep_site_ids:
            keep_site_ids_item = str(keep_site_ids_item_data)
            keep_site_ids.append(keep_site_ids_item)

        fitting_plan_code: None | str
        fitting_plan_code = self.fitting_plan_code

        fitting_plan_name: None | str
        fitting_plan_name = self.fitting_plan_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "trial_id": trial_id,
                "site_count": site_count,
                "plan_holds": plan_holds,
                "fits": fits,
                "sites": sites,
                "keep_site_ids": keep_site_ids,
                "fitting_plan_code": fitting_plan_code,
                "fitting_plan_name": fitting_plan_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.trial_fit_sites_item import TrialFitSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        trial_id = UUID(d.pop("trial_id"))

        site_count = d.pop("site_count")

        def _parse_plan_holds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        plan_holds = _parse_plan_holds(d.pop("plan_holds"))

        fits = d.pop("fits")

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = TrialFitSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        keep_site_ids = []
        _keep_site_ids = d.pop("keep_site_ids")
        for keep_site_ids_item_data in _keep_site_ids:
            keep_site_ids_item = UUID(keep_site_ids_item_data)

            keep_site_ids.append(keep_site_ids_item)

        def _parse_fitting_plan_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        fitting_plan_code = _parse_fitting_plan_code(d.pop("fitting_plan_code"))

        def _parse_fitting_plan_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        fitting_plan_name = _parse_fitting_plan_name(d.pop("fitting_plan_name"))

        trial_fit = cls(
            trial_id=trial_id,
            site_count=site_count,
            plan_holds=plan_holds,
            fits=fits,
            sites=sites,
            keep_site_ids=keep_site_ids,
            fitting_plan_code=fitting_plan_code,
            fitting_plan_name=fitting_plan_name,
        )

        trial_fit.additional_properties = d
        return trial_fit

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
