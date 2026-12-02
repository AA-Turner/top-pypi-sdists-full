from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.argo_state import ArgoState
    from ..models.deploy import Deploy
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="ListDeploysResponse200")


@_attrs_define
class ListDeploysResponse200:
    """
    Attributes:
        data (list[Deploy]):
        page (PageMeta):
        argo (ArgoState): Argo CD's state right now, read from Prometheus (`argocd_app_info`). The engine cannot reach
            the Argo CD API - it is behind Cloudflare Access - and deliberately holds no Kubernetes credential, so this is
            the one path that needs nothing granted.

            `available: false` means the state is UNKNOWN. It never means healthy. An empty app list is treated as
            unavailable for the same reason: Argo CD always has at least the root Application, so zero series means its
            metrics are not being scraped.
    """

    data: list[Deploy]
    page: PageMeta
    argo: ArgoState
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        argo = self.argo.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "argo": argo,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.argo_state import ArgoState  # noqa: PLC0415
        from ..models.deploy import Deploy  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = Deploy.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        argo = ArgoState.from_dict(d.pop("argo"))

        list_deploys_response_200 = cls(
            data=data,
            page=page,
            argo=argo,
        )

        list_deploys_response_200.additional_properties = d
        return list_deploys_response_200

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
