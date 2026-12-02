from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_branding_by_panel_hostname_response_200_palette import (
        GetBrandingByPanelHostnameResponse200Palette,
    )


T = TypeVar("T", bound="GetBrandingByPanelHostnameResponse200")


@_attrs_define
class GetBrandingByPanelHostnameResponse200:
    """
    Attributes:
        name (str):
        logo_url (str):
        primary_colour (str):
        support_url (str):
        terms_url (str): The reseller's own terms of service, linked under the sign-in form ('' when none is set).
        privacy_url (str): The reseller's own privacy policy ('' when none is set).
        locales (list[str]): The languages this panel offers, so the **sign-in page** can be in one of them. A reseller
            selling into one market should not have their customers meet an English login form and only get their own
            language once they are already through it.
        default_locale (str): The language the sign-in page opens in.
        locales_restricted (bool): True when the reseller narrowed the list.
        language_switcher (bool): Whether the sign-in page should render a language picker at all.
        currency_switcher (bool): Whether a currency picker should render. No `currencies` list rides on this response:
            a maintenance or sign-in page prices nothing, so the list would be dead weight on a response served when the
            estate is already unwell.
        oidc_client_id (str): The Keycloak client this panel signs in through.

            ⛔ The panel cannot sign anybody in without it. One build of the dashboard is served on `app.zinndigital.com` and
            on every reseller's own address, and each panel has its own client — so a `clientId` compiled into the bundle
            sends the browser to a client that does not name the hostname it is standing on, and Keycloak answers `Invalid
            parameter: redirect_uri`.

            ⭐ Disclosing it is safe and is not the tenancy control: a public OIDC client id travels in the query string of
            every authorisation request the browser makes. What confines a token minted by a reseller's panel to that
            reseller's own org subtree is the `azp` binding in the engine (`docs/99` §7.7a, D11085).

            Empty when the panel is serving but its client has not been created yet; the caller then falls back to the
            platform client, which refuses the redirect URI with a message about sign-in.
        oidc_authority (str): Where this panel's browser fetches OIDC metadata from — the reseller's **own** hostname,
            not ours.

            ⛔ **This is what keeps our name out of the address bar during sign-in** (#2990). The edge Worker serves
            Keycloak's `/realms/` and `/resources/` paths under the panel hostname and rewrites the absolute URLs Keycloak
            emits; but the SPA decides where to send the browser, and its compiled-in authority is `auth.zinndigital.com`.
            Without this field a reseller's customer still watches the address bar turn into ours for the whole of the one
            page they cannot avoid.

            ⭐ The tokens themselves are unchanged and still carry `iss: https://auth.zinndigital.com/realms/<realm>` —
            `KC_HOSTNAME` stays pinned, which is what makes the change safe. The discovery document's `issuer` is
            deliberately **not** rewritten so that it agrees with them.

            Empty when the panel is not actively serving; the caller then uses the platform authority, which works — only
            the address bar is worse.
        palette (GetBrandingByPanelHostnameResponse200Palette | Unset): The brand's colour tokens, so the **logged-out**
            sign-in card can paint itself.

            ⚖️ The owner asked directly on 2026-09-03 whether a visitor sent to a login from a members-only page reaches
            *"their branded login and not ours"*. They did not: the panel's own anonymous card renders above the session,
            where no authenticated brand lookup can run, so it showed our mark and our product name on a reseller's
            hostname.

            ⭐ Served here rather than on a new endpoint because this route is already unauthenticated, already keyed by
            hostname alone and already fetched before sign-in to resolve the OIDC client. One fetch, one answer — two
            endpoints could paint one brand's colours under another brand's name.
        font_stack (str | Unset): A complete CSS `font-family` value, fallbacks included.
        font_css_url (str | Unset): The self-hosted webfont stylesheet, from our own origin. Empty for a catalogue font.
        nav_position (str | Unset):
        density (str | Unset):
        corner_radius (str | Unset):
        colour_scheme (str | Unset):
        favicon_url (str | Unset): The brand's icon, already falling back to its logo.
    """

    name: str
    logo_url: str
    primary_colour: str
    support_url: str
    terms_url: str
    privacy_url: str
    locales: list[str]
    default_locale: str
    locales_restricted: bool
    language_switcher: bool
    currency_switcher: bool
    oidc_client_id: str
    oidc_authority: str
    palette: GetBrandingByPanelHostnameResponse200Palette | Unset = UNSET
    font_stack: str | Unset = UNSET
    font_css_url: str | Unset = UNSET
    nav_position: str | Unset = UNSET
    density: str | Unset = UNSET
    corner_radius: str | Unset = UNSET
    colour_scheme: str | Unset = UNSET
    favicon_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        support_url = self.support_url

        terms_url = self.terms_url

        privacy_url = self.privacy_url

        locales = self.locales

        default_locale = self.default_locale

        locales_restricted = self.locales_restricted

        language_switcher = self.language_switcher

        currency_switcher = self.currency_switcher

        oidc_client_id = self.oidc_client_id

        oidc_authority = self.oidc_authority

        palette: dict[str, Any] | Unset = UNSET
        if not isinstance(self.palette, Unset):
            palette = self.palette.to_dict()

        font_stack = self.font_stack

        font_css_url = self.font_css_url

        nav_position = self.nav_position

        density = self.density

        corner_radius = self.corner_radius

        colour_scheme = self.colour_scheme

        favicon_url = self.favicon_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "logo_url": logo_url,
                "primary_colour": primary_colour,
                "support_url": support_url,
                "terms_url": terms_url,
                "privacy_url": privacy_url,
                "locales": locales,
                "default_locale": default_locale,
                "locales_restricted": locales_restricted,
                "language_switcher": language_switcher,
                "currency_switcher": currency_switcher,
                "oidc_client_id": oidc_client_id,
                "oidc_authority": oidc_authority,
            }
        )
        if palette is not UNSET:
            field_dict["palette"] = palette
        if font_stack is not UNSET:
            field_dict["font_stack"] = font_stack
        if font_css_url is not UNSET:
            field_dict["font_css_url"] = font_css_url
        if nav_position is not UNSET:
            field_dict["nav_position"] = nav_position
        if density is not UNSET:
            field_dict["density"] = density
        if corner_radius is not UNSET:
            field_dict["corner_radius"] = corner_radius
        if colour_scheme is not UNSET:
            field_dict["colour_scheme"] = colour_scheme
        if favicon_url is not UNSET:
            field_dict["favicon_url"] = favicon_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.get_branding_by_panel_hostname_response_200_palette import (
            GetBrandingByPanelHostnameResponse200Palette,  # noqa: PLC0415
        )

        d = dict(src_dict)
        name = d.pop("name")

        logo_url = d.pop("logo_url")

        primary_colour = d.pop("primary_colour")

        support_url = d.pop("support_url")

        terms_url = d.pop("terms_url")

        privacy_url = d.pop("privacy_url")

        locales = cast(list[str], d.pop("locales"))

        default_locale = d.pop("default_locale")

        locales_restricted = d.pop("locales_restricted")

        language_switcher = d.pop("language_switcher")

        currency_switcher = d.pop("currency_switcher")

        oidc_client_id = d.pop("oidc_client_id")

        oidc_authority = d.pop("oidc_authority")

        _palette = d.pop("palette", UNSET)
        palette: GetBrandingByPanelHostnameResponse200Palette | Unset
        if isinstance(_palette, Unset):
            palette = UNSET
        else:
            palette = GetBrandingByPanelHostnameResponse200Palette.from_dict(_palette)

        font_stack = d.pop("font_stack", UNSET)

        font_css_url = d.pop("font_css_url", UNSET)

        nav_position = d.pop("nav_position", UNSET)

        density = d.pop("density", UNSET)

        corner_radius = d.pop("corner_radius", UNSET)

        colour_scheme = d.pop("colour_scheme", UNSET)

        favicon_url = d.pop("favicon_url", UNSET)

        get_branding_by_panel_hostname_response_200 = cls(
            name=name,
            logo_url=logo_url,
            primary_colour=primary_colour,
            support_url=support_url,
            terms_url=terms_url,
            privacy_url=privacy_url,
            locales=locales,
            default_locale=default_locale,
            locales_restricted=locales_restricted,
            language_switcher=language_switcher,
            currency_switcher=currency_switcher,
            oidc_client_id=oidc_client_id,
            oidc_authority=oidc_authority,
            palette=palette,
            font_stack=font_stack,
            font_css_url=font_css_url,
            nav_position=nav_position,
            density=density,
            corner_radius=corner_radius,
            colour_scheme=colour_scheme,
            favicon_url=favicon_url,
        )

        get_branding_by_panel_hostname_response_200.additional_properties = d
        return get_branding_by_panel_hostname_response_200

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
