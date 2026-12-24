from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DeployButtonSnippets")


@_attrs_define
class DeployButtonSnippets:
    """
    Attributes:
        repo (str):  Example: https://github.com/acme/shop.
        locale (str):  Example: en.
        label (str):  Example: Deploy to Zinn®.
        deploy_url (str):  Example: https://zinndigital.com/deploy?repo=https%3A%2F%2Fgithub.com%2Facme%2Fshop.
        image_url (str):  Example: https://api.zinndigital.com/v1/public/deploy/button.svg.
        markdown (str): One line to paste into a README.md.
        html (str): The same button as an HTML link.
    """

    repo: str
    locale: str
    label: str
    deploy_url: str
    image_url: str
    markdown: str
    html: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        repo = self.repo

        locale = self.locale

        label = self.label

        deploy_url = self.deploy_url

        image_url = self.image_url

        markdown = self.markdown

        html = self.html

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "repo": repo,
                "locale": locale,
                "label": label,
                "deploy_url": deploy_url,
                "image_url": image_url,
                "markdown": markdown,
                "html": html,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        repo = d.pop("repo")

        locale = d.pop("locale")

        label = d.pop("label")

        deploy_url = d.pop("deploy_url")

        image_url = d.pop("image_url")

        markdown = d.pop("markdown")

        html = d.pop("html")

        deploy_button_snippets = cls(
            repo=repo,
            locale=locale,
            label=label,
            deploy_url=deploy_url,
            image_url=image_url,
            markdown=markdown,
            html=html,
        )

        deploy_button_snippets.additional_properties = d
        return deploy_button_snippets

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
