from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_google_link_features_item import SeoGoogleLinkFeaturesItem
from ..models.seo_google_link_status import SeoGoogleLinkStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.seo_google_link_choices import SeoGoogleLinkChoices


T = TypeVar("T", bound="SeoGoogleLink")


@_attrs_define
class SeoGoogleLink:
    """
    Attributes:
        connected (bool):
        status (SeoGoogleLinkStatus):
        account_email (str):
        features (list[SeoGoogleLinkFeaturesItem]):
        search_console_property (str):
        analytics_property (str):
        business_location (str):
        redirect_uri (str): Where Google returns the browser (shown for support).
        choices (SeoGoogleLinkChoices | Unset): Only with `choices=1`.
    """

    connected: bool
    status: SeoGoogleLinkStatus
    account_email: str
    features: list[SeoGoogleLinkFeaturesItem]
    search_console_property: str
    analytics_property: str
    business_location: str
    redirect_uri: str
    choices: SeoGoogleLinkChoices | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connected = self.connected

        status = self.status.value

        account_email = self.account_email

        features = []
        for features_item_data in self.features:
            features_item = features_item_data.value
            features.append(features_item)

        search_console_property = self.search_console_property

        analytics_property = self.analytics_property

        business_location = self.business_location

        redirect_uri = self.redirect_uri

        choices: dict[str, Any] | Unset = UNSET
        if not isinstance(self.choices, Unset):
            choices = self.choices.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connected": connected,
                "status": status,
                "account_email": account_email,
                "features": features,
                "search_console_property": search_console_property,
                "analytics_property": analytics_property,
                "business_location": business_location,
                "redirect_uri": redirect_uri,
            }
        )
        if choices is not UNSET:
            field_dict["choices"] = choices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_google_link_choices import SeoGoogleLinkChoices  # noqa: PLC0415

        d = dict(src_dict)
        connected = d.pop("connected")

        status = SeoGoogleLinkStatus(d.pop("status"))

        account_email = d.pop("account_email")

        features = []
        _features = d.pop("features")
        for features_item_data in _features:
            features_item = SeoGoogleLinkFeaturesItem(features_item_data)

            features.append(features_item)

        search_console_property = d.pop("search_console_property")

        analytics_property = d.pop("analytics_property")

        business_location = d.pop("business_location")

        redirect_uri = d.pop("redirect_uri")

        _choices = d.pop("choices", UNSET)
        choices: SeoGoogleLinkChoices | Unset
        if isinstance(_choices, Unset):
            choices = UNSET
        else:
            choices = SeoGoogleLinkChoices.from_dict(_choices)

        seo_google_link = cls(
            connected=connected,
            status=status,
            account_email=account_email,
            features=features,
            search_console_property=search_console_property,
            analytics_property=analytics_property,
            business_location=business_location,
            redirect_uri=redirect_uri,
            choices=choices,
        )

        seo_google_link.additional_properties = d
        return seo_google_link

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
