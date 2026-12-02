from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.reseller_brand_colour_scheme import ResellerBrandColourScheme
from ..models.reseller_brand_corner_radius import ResellerBrandCornerRadius
from ..models.reseller_brand_density import ResellerBrandDensity
from ..models.reseller_brand_font_source import ResellerBrandFontSource
from ..models.reseller_brand_nav_position import ResellerBrandNavPosition
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.brand_accent_contrast import BrandAccentContrast
    from ..models.brand_dns_record import BrandDnsRecord
    from ..models.brand_hostname_claim import BrandHostnameClaim
    from ..models.reseller_brand_font_catalogue_item import ResellerBrandFontCatalogueItem
    from ..models.reseller_brand_layout_options import ResellerBrandLayoutOptions
    from ..models.reseller_brand_palette import ResellerBrandPalette


T = TypeVar("T", bound="ResellerBrand")


@_attrs_define
class ResellerBrand:
    """A reseller's brand, plus whether it is configured and entitled.

    Attributes:
        configured (bool): Whether a brand row exists yet. False renders an empty form, not a 404.
        entitled (bool): Whether white-label is on this org's plan at all.
        name (str):
        logo_url (str):
        primary_colour (str):
        support_url (str):
        status_url (str):
        terms_url (str):
        privacy_url (str):
        panel_hostname (str): Read-only here — provisioned on `/v1/reseller/brand/panel-hostname`, because a hostname
            you merely typed is a link to nowhere on every client's screen.
        panel_hostname_active (bool): Whether the edge is actually **serving** it. ⛔ Measured, not the edge's status
            word: a custom hostname can be `active` with a valid certificate and still answer 522, so the engine fetches the
            URL before this becomes `true`. Nothing links to the hostname until it does.
        panel_hostname_status (str): The edge's own status word, for display. Never branch on it.
        panel_hostname_records (list[BrandDnsRecord]):
        sending_domain (str): Read-only here — provisioned on `/v1/reseller/brand/sending-domain`, because an unverified
            domain does not deliver.
        sending_domain_verified (bool): Read-only. The mail provider's answer, not a setting.
        sending_domain_status (str): The provider's own status word, for display. Never branch on it.
        sending_domain_records (list[BrandDnsRecord]):
        client_developer_tools (bool | Unset): Whether your clients see the developer tools (off by default).
        panel_hostname_claim (BrandHostnameClaim | None | Unset): A hostname asked for and not yet proven (za-24), with
            the TXT record that proves it; `null` when there is none.
        palette (ResellerBrandPalette | Unset): Named design-system colour tokens, `{token: "#rrggbb"}`, over the closed
            set in `palette_tokens`.

            ⛔ Hex only, and that is a security boundary rather than a formatting rule: a CSS colour is a grammar including
            `url()`, `var()` and `image-set()`, so "any valid CSS colour" would accept an expression into a stylesheet
            served on somebody else's domain. A hex triple cannot reference anything.

            ⭐ `accent` is adopted from `primary_colour` when you do not name one, and `accent_ink` — the colour of text ON
            the accent — is **derived** from luminance rather than chosen. The commonest way a white-label panel looks
            broken is white label text on a pale brand colour, so that combination is not representable.
        font_source (ResellerBrandFontSource | Unset): `catalogue` for one of `font_catalogue`, `google` for a family we
            self-host.
        font_key (str | Unset): The catalogue key when `font_source` is `catalogue`.
        font_google_family (str | Unset): A Google family NAME, never a URL.

            ⛔ We fetch the family once, server-side, and serve the woff2 files from our own origin — so your clients never
            make a request to Google and their IP addresses never reach a third party. Install it with `POST
            /v1/reseller/brand/font` before selecting it here.
        nav_position (ResellerBrandNavPosition | Unset):
        density (ResellerBrandDensity | Unset):
        corner_radius (ResellerBrandCornerRadius | Unset):
        colour_scheme (ResellerBrandColourScheme | Unset): The scheme a client's **first** visit lands on. ⛔ A default,
            never a lock — the panel's own theme toggle still works, because removing a visitor's dark mode is an
            accessibility regression rather than a brand decision.
        favicon_sha256 (str | Unset): A favicon distinct from the panel logo. Upload it with `POST /v1/branding/logo`
            and `purpose=favicon`. Empty falls back to the logo — a 32px render of a wordmark beats somebody else's mark on
            your client's tab.
        favicon_url (str | Unset):
        email_logo_sha256 (str | Unset): The mark used in transactional mail (`purpose=email`). Separate because the
            constraints differ: mail clients render on a light background whatever the reader's theme, block SVG, and give
            no control over scaling.
        email_logo_url (str | Unset):
        dns_nameservers (list[str] | Unset): Deprecated and no longer used for anything (P5-160). Always empty for a
            brand saved since 2026-11-28. A reseller's own nameservers are `GET /v1/reseller/nameservers`.
        font_catalogue (list[ResellerBrandFontCatalogueItem] | Unset): The typefaces you may pick, served **with** the
            value so a new one appears in your picker on deploy rather than when somebody remembers to update the app too.
        layout_options (ResellerBrandLayoutOptions | Unset): The allowed values for each layout choice, keyed by field
            name.
        palette_tokens (list[str] | Unset): The colour tokens `palette` may name.
        accent_contrast (BrandAccentContrast | Unset): How readable your accent colour is, and the ink we will paint on
            it.

            ⚠️ **Reported, never enforced.** A legitimate corporate colour can be mid-grey, and refusing to save it would
            send you to support rather than to a better colour. What we do not do is let you set it without knowing.
    """

    configured: bool
    entitled: bool
    name: str
    logo_url: str
    primary_colour: str
    support_url: str
    status_url: str
    terms_url: str
    privacy_url: str
    panel_hostname: str
    panel_hostname_active: bool
    panel_hostname_status: str
    panel_hostname_records: list[BrandDnsRecord]
    sending_domain: str
    sending_domain_verified: bool
    sending_domain_status: str
    sending_domain_records: list[BrandDnsRecord]
    client_developer_tools: bool | Unset = UNSET
    panel_hostname_claim: BrandHostnameClaim | None | Unset = UNSET
    palette: ResellerBrandPalette | Unset = UNSET
    font_source: ResellerBrandFontSource | Unset = UNSET
    font_key: str | Unset = UNSET
    font_google_family: str | Unset = UNSET
    nav_position: ResellerBrandNavPosition | Unset = UNSET
    density: ResellerBrandDensity | Unset = UNSET
    corner_radius: ResellerBrandCornerRadius | Unset = UNSET
    colour_scheme: ResellerBrandColourScheme | Unset = UNSET
    favicon_sha256: str | Unset = UNSET
    favicon_url: str | Unset = UNSET
    email_logo_sha256: str | Unset = UNSET
    email_logo_url: str | Unset = UNSET
    dns_nameservers: list[str] | Unset = UNSET
    font_catalogue: list[ResellerBrandFontCatalogueItem] | Unset = UNSET
    layout_options: ResellerBrandLayoutOptions | Unset = UNSET
    palette_tokens: list[str] | Unset = UNSET
    accent_contrast: BrandAccentContrast | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.brand_hostname_claim import BrandHostnameClaim  # noqa: PLC0415

        configured = self.configured

        entitled = self.entitled

        name = self.name

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        support_url = self.support_url

        status_url = self.status_url

        terms_url = self.terms_url

        privacy_url = self.privacy_url

        panel_hostname = self.panel_hostname

        panel_hostname_active = self.panel_hostname_active

        panel_hostname_status = self.panel_hostname_status

        panel_hostname_records = []
        for panel_hostname_records_item_data in self.panel_hostname_records:
            panel_hostname_records_item = panel_hostname_records_item_data.to_dict()
            panel_hostname_records.append(panel_hostname_records_item)

        sending_domain = self.sending_domain

        sending_domain_verified = self.sending_domain_verified

        sending_domain_status = self.sending_domain_status

        sending_domain_records = []
        for sending_domain_records_item_data in self.sending_domain_records:
            sending_domain_records_item = sending_domain_records_item_data.to_dict()
            sending_domain_records.append(sending_domain_records_item)

        client_developer_tools = self.client_developer_tools

        panel_hostname_claim: dict[str, Any] | None | Unset
        if isinstance(self.panel_hostname_claim, Unset):
            panel_hostname_claim = UNSET
        elif isinstance(self.panel_hostname_claim, BrandHostnameClaim):
            panel_hostname_claim = self.panel_hostname_claim.to_dict()
        else:
            panel_hostname_claim = self.panel_hostname_claim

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

        favicon_url = self.favicon_url

        email_logo_sha256 = self.email_logo_sha256

        email_logo_url = self.email_logo_url

        dns_nameservers: list[str] | Unset = UNSET
        if not isinstance(self.dns_nameservers, Unset):
            dns_nameservers = self.dns_nameservers

        font_catalogue: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.font_catalogue, Unset):
            font_catalogue = []
            for font_catalogue_item_data in self.font_catalogue:
                font_catalogue_item = font_catalogue_item_data.to_dict()
                font_catalogue.append(font_catalogue_item)

        layout_options: dict[str, Any] | Unset = UNSET
        if not isinstance(self.layout_options, Unset):
            layout_options = self.layout_options.to_dict()

        palette_tokens: list[str] | Unset = UNSET
        if not isinstance(self.palette_tokens, Unset):
            palette_tokens = self.palette_tokens

        accent_contrast: dict[str, Any] | Unset = UNSET
        if not isinstance(self.accent_contrast, Unset):
            accent_contrast = self.accent_contrast.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "entitled": entitled,
                "name": name,
                "logo_url": logo_url,
                "primary_colour": primary_colour,
                "support_url": support_url,
                "status_url": status_url,
                "terms_url": terms_url,
                "privacy_url": privacy_url,
                "panel_hostname": panel_hostname,
                "panel_hostname_active": panel_hostname_active,
                "panel_hostname_status": panel_hostname_status,
                "panel_hostname_records": panel_hostname_records,
                "sending_domain": sending_domain,
                "sending_domain_verified": sending_domain_verified,
                "sending_domain_status": sending_domain_status,
                "sending_domain_records": sending_domain_records,
            }
        )
        if client_developer_tools is not UNSET:
            field_dict["client_developer_tools"] = client_developer_tools
        if panel_hostname_claim is not UNSET:
            field_dict["panel_hostname_claim"] = panel_hostname_claim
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
        if favicon_url is not UNSET:
            field_dict["favicon_url"] = favicon_url
        if email_logo_sha256 is not UNSET:
            field_dict["email_logo_sha256"] = email_logo_sha256
        if email_logo_url is not UNSET:
            field_dict["email_logo_url"] = email_logo_url
        if dns_nameservers is not UNSET:
            field_dict["dns_nameservers"] = dns_nameservers
        if font_catalogue is not UNSET:
            field_dict["font_catalogue"] = font_catalogue
        if layout_options is not UNSET:
            field_dict["layout_options"] = layout_options
        if palette_tokens is not UNSET:
            field_dict["palette_tokens"] = palette_tokens
        if accent_contrast is not UNSET:
            field_dict["accent_contrast"] = accent_contrast

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_accent_contrast import BrandAccentContrast  # noqa: PLC0415
        from ..models.brand_dns_record import BrandDnsRecord  # noqa: PLC0415
        from ..models.brand_hostname_claim import BrandHostnameClaim  # noqa: PLC0415
        from ..models.reseller_brand_font_catalogue_item import ResellerBrandFontCatalogueItem  # noqa: PLC0415
        from ..models.reseller_brand_layout_options import ResellerBrandLayoutOptions  # noqa: PLC0415
        from ..models.reseller_brand_palette import ResellerBrandPalette  # noqa: PLC0415

        d = dict(src_dict)
        configured = d.pop("configured")

        entitled = d.pop("entitled")

        name = d.pop("name")

        logo_url = d.pop("logo_url")

        primary_colour = d.pop("primary_colour")

        support_url = d.pop("support_url")

        status_url = d.pop("status_url")

        terms_url = d.pop("terms_url")

        privacy_url = d.pop("privacy_url")

        panel_hostname = d.pop("panel_hostname")

        panel_hostname_active = d.pop("panel_hostname_active")

        panel_hostname_status = d.pop("panel_hostname_status")

        panel_hostname_records = []
        _panel_hostname_records = d.pop("panel_hostname_records")
        for panel_hostname_records_item_data in _panel_hostname_records:
            panel_hostname_records_item = BrandDnsRecord.from_dict(panel_hostname_records_item_data)

            panel_hostname_records.append(panel_hostname_records_item)

        sending_domain = d.pop("sending_domain")

        sending_domain_verified = d.pop("sending_domain_verified")

        sending_domain_status = d.pop("sending_domain_status")

        sending_domain_records = []
        _sending_domain_records = d.pop("sending_domain_records")
        for sending_domain_records_item_data in _sending_domain_records:
            sending_domain_records_item = BrandDnsRecord.from_dict(sending_domain_records_item_data)

            sending_domain_records.append(sending_domain_records_item)

        client_developer_tools = d.pop("client_developer_tools", UNSET)

        def _parse_panel_hostname_claim(data: object) -> BrandHostnameClaim | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                panel_hostname_claim_type_0 = BrandHostnameClaim.from_dict(data)

                return panel_hostname_claim_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(BrandHostnameClaim | None | Unset, data)

        panel_hostname_claim = _parse_panel_hostname_claim(d.pop("panel_hostname_claim", UNSET))

        _palette = d.pop("palette", UNSET)
        palette: ResellerBrandPalette | Unset
        if isinstance(_palette, Unset):
            palette = UNSET
        else:
            palette = ResellerBrandPalette.from_dict(_palette)

        _font_source = d.pop("font_source", UNSET)
        font_source: ResellerBrandFontSource | Unset
        if isinstance(_font_source, Unset):
            font_source = UNSET
        else:
            font_source = ResellerBrandFontSource(_font_source)

        font_key = d.pop("font_key", UNSET)

        font_google_family = d.pop("font_google_family", UNSET)

        _nav_position = d.pop("nav_position", UNSET)
        nav_position: ResellerBrandNavPosition | Unset
        if isinstance(_nav_position, Unset):
            nav_position = UNSET
        else:
            nav_position = ResellerBrandNavPosition(_nav_position)

        _density = d.pop("density", UNSET)
        density: ResellerBrandDensity | Unset
        if isinstance(_density, Unset):
            density = UNSET
        else:
            density = ResellerBrandDensity(_density)

        _corner_radius = d.pop("corner_radius", UNSET)
        corner_radius: ResellerBrandCornerRadius | Unset
        if isinstance(_corner_radius, Unset):
            corner_radius = UNSET
        else:
            corner_radius = ResellerBrandCornerRadius(_corner_radius)

        _colour_scheme = d.pop("colour_scheme", UNSET)
        colour_scheme: ResellerBrandColourScheme | Unset
        if isinstance(_colour_scheme, Unset):
            colour_scheme = UNSET
        else:
            colour_scheme = ResellerBrandColourScheme(_colour_scheme)

        favicon_sha256 = d.pop("favicon_sha256", UNSET)

        favicon_url = d.pop("favicon_url", UNSET)

        email_logo_sha256 = d.pop("email_logo_sha256", UNSET)

        email_logo_url = d.pop("email_logo_url", UNSET)

        dns_nameservers = cast(list[str], d.pop("dns_nameservers", UNSET))

        _font_catalogue = d.pop("font_catalogue", UNSET)
        font_catalogue: list[ResellerBrandFontCatalogueItem] | Unset = UNSET
        if _font_catalogue is not UNSET:
            font_catalogue = []
            for font_catalogue_item_data in _font_catalogue:
                font_catalogue_item = ResellerBrandFontCatalogueItem.from_dict(font_catalogue_item_data)

                font_catalogue.append(font_catalogue_item)

        _layout_options = d.pop("layout_options", UNSET)
        layout_options: ResellerBrandLayoutOptions | Unset
        if isinstance(_layout_options, Unset):
            layout_options = UNSET
        else:
            layout_options = ResellerBrandLayoutOptions.from_dict(_layout_options)

        palette_tokens = cast(list[str], d.pop("palette_tokens", UNSET))

        _accent_contrast = d.pop("accent_contrast", UNSET)
        accent_contrast: BrandAccentContrast | Unset
        if isinstance(_accent_contrast, Unset):
            accent_contrast = UNSET
        else:
            accent_contrast = BrandAccentContrast.from_dict(_accent_contrast)

        reseller_brand = cls(
            configured=configured,
            entitled=entitled,
            name=name,
            logo_url=logo_url,
            primary_colour=primary_colour,
            support_url=support_url,
            status_url=status_url,
            terms_url=terms_url,
            privacy_url=privacy_url,
            panel_hostname=panel_hostname,
            panel_hostname_active=panel_hostname_active,
            panel_hostname_status=panel_hostname_status,
            panel_hostname_records=panel_hostname_records,
            sending_domain=sending_domain,
            sending_domain_verified=sending_domain_verified,
            sending_domain_status=sending_domain_status,
            sending_domain_records=sending_domain_records,
            client_developer_tools=client_developer_tools,
            panel_hostname_claim=panel_hostname_claim,
            palette=palette,
            font_source=font_source,
            font_key=font_key,
            font_google_family=font_google_family,
            nav_position=nav_position,
            density=density,
            corner_radius=corner_radius,
            colour_scheme=colour_scheme,
            favicon_sha256=favicon_sha256,
            favicon_url=favicon_url,
            email_logo_sha256=email_logo_sha256,
            email_logo_url=email_logo_url,
            dns_nameservers=dns_nameservers,
            font_catalogue=font_catalogue,
            layout_options=layout_options,
            palette_tokens=palette_tokens,
            accent_contrast=accent_contrast,
        )

        reseller_brand.additional_properties = d
        return reseller_brand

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
