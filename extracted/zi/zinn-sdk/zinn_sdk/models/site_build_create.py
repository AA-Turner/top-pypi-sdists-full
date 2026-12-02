from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBuildCreate")


@_attrs_define
class SiteBuildCreate:
    """
    Attributes:
        brief (str): What the site is for, who it is for, and which pages it needs. A tighter brief produces a better
            site than a longer one.
        provider (str | Unset): Force a provider. Omit for the cheapest route this organization's funding allows,
            resolved exactly as every other customer-funded AI surface resolves it.
        model (str | Unset): Force a model. Omit to let the resolver choose.
        site_id (None | Unset | UUID): The site this build is FOR, chosen before building. Recorded on the draft as its
            intended destination (`SiteBuild.site_id`) so the publish step opens on that site; it deploys nothing by itself.
            Must be one of the organization's own sites, or the request is answered 404 and nothing is built. Omit (or null)
            for "a new site, set up when I publish". A rebuild keeps its parent's site.
        use_credits (bool | Unset): P4-090 — the customer's explicit yes, for THIS build, to run on Zinn® credits
            because their own AI key is broken. Without it a broken own key refuses the build (422, a `credential_problem`
            `failure` and a priced `credits_offer`) before anything is spent. Never set by a client on its own. Default:
            False.
    """

    brief: str
    provider: str | Unset = UNSET
    model: str | Unset = UNSET
    site_id: None | Unset | UUID = UNSET
    use_credits: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        brief = self.brief

        provider = self.provider

        model = self.model

        site_id: None | str | Unset
        if isinstance(self.site_id, Unset):
            site_id = UNSET
        elif isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        use_credits = self.use_credits

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brief": brief,
            }
        )
        if provider is not UNSET:
            field_dict["provider"] = provider
        if model is not UNSET:
            field_dict["model"] = model
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if use_credits is not UNSET:
            field_dict["use_credits"] = use_credits

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        brief = d.pop("brief")

        provider = d.pop("provider", UNSET)

        model = d.pop("model", UNSET)

        def _parse_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        site_id = _parse_site_id(d.pop("site_id", UNSET))

        use_credits = d.pop("use_credits", UNSET)

        site_build_create = cls(
            brief=brief,
            provider=provider,
            model=model,
            site_id=site_id,
            use_credits=use_credits,
        )

        site_build_create.additional_properties = d
        return site_build_create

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
