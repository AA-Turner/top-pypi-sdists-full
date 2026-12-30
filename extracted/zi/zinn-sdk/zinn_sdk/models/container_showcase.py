from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_showcase_blocked import ContainerShowcaseBlocked
from ..models.container_showcase_state import ContainerShowcaseState
from ..models.deploy_showcase_refusal import DeployShowcaseRefusal

T = TypeVar("T", bound="ContainerShowcase")


@_attrs_define
class ContainerShowcase:
    """
    Attributes:
        blocked (ContainerShowcaseBlocked):
        site (bool):
        social (bool):
        title (str):
        summary (str):
        state (ContainerShowcaseState):
        refusal (DeployShowcaseRefusal): Why staff refused the app; empty when they did not.
        listed (bool):
        picture_url (None | str):
    """

    blocked: ContainerShowcaseBlocked
    site: bool
    social: bool
    title: str
    summary: str
    state: ContainerShowcaseState
    refusal: DeployShowcaseRefusal
    listed: bool
    picture_url: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        blocked = self.blocked.value

        site = self.site

        social = self.social

        title = self.title

        summary = self.summary

        state = self.state.value

        refusal = self.refusal.value

        listed = self.listed

        picture_url: None | str
        picture_url = self.picture_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "blocked": blocked,
                "site": site,
                "social": social,
                "title": title,
                "summary": summary,
                "state": state,
                "refusal": refusal,
                "listed": listed,
                "picture_url": picture_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        blocked = ContainerShowcaseBlocked(d.pop("blocked"))

        site = d.pop("site")

        social = d.pop("social")

        title = d.pop("title")

        summary = d.pop("summary")

        state = ContainerShowcaseState(d.pop("state"))

        refusal = DeployShowcaseRefusal(d.pop("refusal"))

        listed = d.pop("listed")

        def _parse_picture_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        picture_url = _parse_picture_url(d.pop("picture_url"))

        container_showcase = cls(
            blocked=blocked,
            site=site,
            social=social,
            title=title,
            summary=summary,
            state=state,
            refusal=refusal,
            listed=listed,
            picture_url=picture_url,
        )

        container_showcase.additional_properties = d
        return container_showcase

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
