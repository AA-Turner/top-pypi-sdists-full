from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.footprint_finding import FootprintFinding
    from ..models.footprint_run_detail_pairs import FootprintRunDetailPairs
    from ..models.footprint_run_detail_plugin_recommendations_item import FootprintRunDetailPluginRecommendationsItem
    from ..models.footprint_run_detail_sites_item import FootprintRunDetailSitesItem
    from ..models.footprint_run_summary import FootprintRunSummary


T = TypeVar("T", bound="FootprintRunDetail")


@_attrs_define
class FootprintRunDetail:
    """
    Attributes:
        run (FootprintRunSummary):
        plugin_recommendations (list[FootprintRunDetailPluginRecommendationsItem]): P5-071: per Zinn® plugin, every
            checked site whose pages showed a third-party plugin it replaces. `site_id` is set for a site we host (one-click
            install via `installSiteZinnPlugin`) and `null` for a site elsewhere (download instead).
        findings (list[FootprintFinding]):
        pairs (FootprintRunDetailPairs):
        sites (list[FootprintRunDetailSitesItem]):
    """

    run: FootprintRunSummary
    plugin_recommendations: list[FootprintRunDetailPluginRecommendationsItem]
    findings: list[FootprintFinding]
    pairs: FootprintRunDetailPairs
    sites: list[FootprintRunDetailSitesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        run = self.run.to_dict()

        plugin_recommendations = []
        for plugin_recommendations_item_data in self.plugin_recommendations:
            plugin_recommendations_item = plugin_recommendations_item_data.to_dict()
            plugin_recommendations.append(plugin_recommendations_item)

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        pairs = self.pairs.to_dict()

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "run": run,
                "plugin_recommendations": plugin_recommendations,
                "findings": findings,
                "pairs": pairs,
                "sites": sites,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_finding import FootprintFinding  # noqa: PLC0415
        from ..models.footprint_run_detail_pairs import FootprintRunDetailPairs  # noqa: PLC0415
        from ..models.footprint_run_detail_plugin_recommendations_item import (
            FootprintRunDetailPluginRecommendationsItem,  # noqa: PLC0415
        )
        from ..models.footprint_run_detail_sites_item import FootprintRunDetailSitesItem  # noqa: PLC0415
        from ..models.footprint_run_summary import FootprintRunSummary  # noqa: PLC0415

        d = dict(src_dict)
        run = FootprintRunSummary.from_dict(d.pop("run"))

        plugin_recommendations = []
        _plugin_recommendations = d.pop("plugin_recommendations")
        for plugin_recommendations_item_data in _plugin_recommendations:
            plugin_recommendations_item = FootprintRunDetailPluginRecommendationsItem.from_dict(
                plugin_recommendations_item_data
            )

            plugin_recommendations.append(plugin_recommendations_item)

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = FootprintFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        pairs = FootprintRunDetailPairs.from_dict(d.pop("pairs"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = FootprintRunDetailSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        footprint_run_detail = cls(
            run=run,
            plugin_recommendations=plugin_recommendations,
            findings=findings,
            pairs=pairs,
            sites=sites,
        )

        footprint_run_detail.additional_properties = d
        return footprint_run_detail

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
