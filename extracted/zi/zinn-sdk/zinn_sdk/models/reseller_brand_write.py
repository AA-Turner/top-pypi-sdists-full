from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_brand_write_colour_scheme import ResellerBrandWriteColourScheme
from ..models.reseller_brand_write_corner_radius import ResellerBrandWriteCornerRadius
from ..models.reseller_brand_write_density import ResellerBrandWriteDensity
from ..models.reseller_brand_write_font_source import ResellerBrandWriteFontSource
from ..models.reseller_brand_write_nav_position import ResellerBrandWriteNavPosition
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.reseller_brand_write_palette import ResellerBrandWritePalette


T = TypeVar("T", bound="ResellerBrandWrite")


@_attrs_define
class ResellerBrandWrite:
    """The parts of a brand a reseller authors. ⛔ `panel_hostname`, `sending_domain`, `sending_domain_verified` and
    `logo_url` are deliberately absent — see the endpoint description. The logo has its own door: `POST
    /v1/branding/logo`.

        Attributes:
            name (str): What your clients are told they are using. Never blank.
            primary_colour (str | Unset):
            support_url (str | Unset):
            status_url (str | Unset):
            terms_url (str | Unset): Your terms of service, linked in your clients' panel footer and on the sign-in screen.
                Left unchanged when omitted, so a client that does not know the field never clears it.
            privacy_url (str | Unset): Your privacy policy; the same rules as `terms_url`.
            client_developer_tools (bool | Unset): Show the developer tools (API keys, API console, command-line tool) to
                your clients, under neutral names. Off by default. Omit it to leave the setting unchanged.
            palette (ResellerBrandWritePalette | Unset): Named colour tokens, hex values only. An unrecognised token is a
                **422 naming it**, not a silent drop — a field that is ignored is how somebody comes to believe the platform is
                broken when their colour does not appear. An empty value deletes a token.
            font_source (ResellerBrandWriteFontSource | Unset):
            font_key (str | Unset):
            font_google_family (str | Unset): Install it with `POST /v1/reseller/brand/font` first — this field selects a
                family we already hold, and setting it alone would name a stylesheet with nothing behind it.
            nav_position (ResellerBrandWriteNavPosition | Unset):
            density (ResellerBrandWriteDensity | Unset):
            corner_radius (ResellerBrandWriteCornerRadius | Unset):
            colour_scheme (ResellerBrandWriteColourScheme | Unset):
            favicon_sha256 (str | Unset):
            email_logo_sha256 (str | Unset):
            dns_nameservers (list[str] | Unset): Deprecated, and only an empty list is accepted: a list that names a host is
                refused with `refusal.branding.nameserversOwnScreen` (422). Your own nameservers are set up with `PUT
                /v1/reseller/nameservers` and `POST /v1/reseller/nameservers/verify`, and they are used for your clients'
                domains only once their glue answers.
    """

    name: str
    primary_colour: str | Unset = UNSET
    support_url: str | Unset = UNSET
    status_url: str | Unset = UNSET
    terms_url: str | Unset = UNSET
    privacy_url: str | Unset = UNSET
    client_developer_tools: bool | Unset = UNSET
    palette: ResellerBrandWritePalette | Unset = UNSET
    font_source: ResellerBrandWriteFontSource | Unset = UNSET
    font_key: str | Unset = UNSET
    font_google_family: str | Unset = UNSET
    nav_position: ResellerBrandWriteNavPosition | Unset = UNSET
    density: ResellerBrandWriteDensity | Unset = UNSET
    corner_radius: ResellerBrandWriteCornerRadius | Unset = UNSET
    colour_scheme: ResellerBrandWriteColourScheme | Unset = UNSET
    favicon_sha256: str | Unset = UNSET
    email_logo_sha256: str | Unset = UNSET
    dns_nameservers: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        primary_colour = self.primary_colour

        support_url = self.support_url

        status_url = self.status_url

        terms_url = self.terms_url

        privacy_url = self.privacy_url

        client_developer_tools = self.client_developer_tools

        palette: dict[str, Any] | Unset = UNSET
        if not isinstance(self.palette, Unset):
            palette = self.palette.to_dict()

        font_source: str | Unset = UNSET
        if not isinstance(self.font_source, Unset):
            font_source = self.font_source.value

        font_key = self.font_key

        font_google_family = self.font_google_family

        nav_position: str | Unset = UNSET
        if not isinstance(self.nav_position, Unset):
            nav_position = self.nav_position.value

        density: str | Unset = UNSET
        if not isinstance(self.density, Unset):
            density = self.density.value

        corner_radius: str | Unset = UNSET
        if not isinstance(self.corner_radius, Unset):
            corner_radius = self.corner_radius.value

        colour_scheme: str | Unset = UNSET
        if not isinstance(self.colour_scheme, Unset):
            colour_scheme = self.colour_scheme.value

        favicon_sha256 = self.favicon_sha256

        email_logo_sha256 = self.email_logo_sha256

        dns_nameservers: list[str] | Unset = UNSET
        if not isinstance(self.dns_nameservers, Unset):
            dns_nameservers = self.dns_nameservers

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
            }
        )
        if primary_colour is not UNSET:
            field_dict["primary_colour"] = primary_colour
        if support_url is not UNSET:
            field_dict["support_url"] = support_url
        if status_url is not UNSET:
            field_dict["status_url"] = status_url
        if terms_url is not UNSET:
            field_dict["terms_url"] = terms_url
        if privacy_url is not UNSET:
            field_dict["privacy_url"] = privacy_url
        if client_developer_tools is not UNSET:
            field_dict["client_developer_tools"] = client_developer_tools
        if palette is not UNSET:
            field_dict["palette"] = palette
        if font_source is not UNSET:
            field_dict["font_source"] = font_source
        if font_key is not UNSET:
            field_dict["font_key"] = font_key
        if font_google_family is not UNSET:
            field_dict["font_google_family"] = font_google_family
        if nav_position is not UNSET:
            field_dict["nav_position"] = nav_position
        if density is not UNSET:
            field_dict["density"] = density
        if corner_radius is not UNSET:
            field_dict["corner_radius"] = corner_radius
        if colour_scheme is not UNSET:
            field_dict["colour_scheme"] = colour_scheme
        if favicon_sha256 is not UNSET:
            field_dict["favicon_sha256"] = favicon_sha256
        if email_logo_sha256 is not UNSET:
            field_dict["email_logo_sha256"] = email_logo_sha256
        if dns_nameservers is not UNSET:
            field_dict["dns_nameservers"] = dns_nameservers

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.reseller_brand_write_palette import ResellerBrandWritePalette  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        primary_colour = d.pop("primary_colour", UNSET)

        support_url = d.pop("support_url", UNSET)

        status_url = d.pop("status_url", UNSET)

        terms_url = d.pop("terms_url", UNSET)

        privacy_url = d.pop("privacy_url", UNSET)

        client_developer_tools = d.pop("client_developer_tools", UNSET)

        _palette = d.pop("palette", UNSET)
        palette: ResellerBrandWritePalette | Unset
        if isinstance(_palette, Unset):
            palette = UNSET
        else:
            palette = ResellerBrandWritePalette.from_dict(_palette)

        _font_source = d.pop("font_source", UNSET)
        font_source: ResellerBrandWriteFontSource | Unset
        if isinstance(_font_source, Unset):
            font_source = UNSET
        else:
            font_source = ResellerBrandWriteFontSource(_font_source)

        font_key = d.pop("font_key", UNSET)

        font_google_family = d.pop("font_google_family", UNSET)

        _nav_position = d.pop("nav_position", UNSET)
        nav_position: ResellerBrandWriteNavPosition | Unset
        if isinstance(_nav_position, Unset):
            nav_position = UNSET
        else:
            nav_position = ResellerBrandWriteNavPosition(_nav_position)

        _density = d.pop("density", UNSET)
        density: ResellerBrandWriteDensity | Unset
        if isinstance(_density, Unset):
            density = UNSET
        else:
            density = ResellerBrandWriteDensity(_density)

        _corner_radius = d.pop("corner_radius", UNSET)
        corner_radius: ResellerBrandWriteCornerRadius | Unset
        if isinstance(_corner_radius, Unset):
            corner_radius = UNSET
        else:
            corner_radius = ResellerBrandWriteCornerRadius(_corner_radius)

        _colour_scheme = d.pop("colour_scheme", UNSET)
        colour_scheme: ResellerBrandWriteColourScheme | Unset
        if isinstance(_colour_scheme, Unset):
            colour_scheme = UNSET
        else:
            colour_scheme = ResellerBrandWriteColourScheme(_colour_scheme)

        favicon_sha256 = d.pop("favicon_sha256", UNSET)

        email_logo_sha256 = d.pop("email_logo_sha256", UNSET)

        dns_nameservers = cast(list[str], d.pop("dns_nameservers", UNSET))

        reseller_brand_write = cls(
            name=name,
            primary_colour=primary_colour,
            support_url=support_url,
            status_url=status_url,
            terms_url=terms_url,
            privacy_url=privacy_url,
            client_developer_tools=client_developer_tools,
            palette=palette,
            font_source=font_source,
            font_key=font_key,
            font_google_family=font_google_family,
            nav_position=nav_position,
            density=density,
            corner_radius=corner_radius,
            colour_scheme=colour_scheme,
            favicon_sha256=favicon_sha256,
            email_logo_sha256=email_logo_sha256,
            dns_nameservers=dns_nameservers,
        )

        reseller_brand_write.additional_properties = d
        return reseller_brand_write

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
