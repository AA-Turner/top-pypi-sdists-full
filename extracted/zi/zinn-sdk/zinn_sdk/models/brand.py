from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.brand_nav_link import BrandNavLink
    from ..models.brand_palette import BrandPalette


T = TypeVar("T", bound="Brand")


@_attrs_define
class Brand:
    """A resolved brand identity. The platform's own values stand in for anything a brand has not set, so a client never
    has to decide a fallback, except that `support_url` and `status_url` stay empty for the client of a branded
    reseller.

        Attributes:
            name (str): The name shown in the page title, the sidebar header and the browser tab.
            dashboard_url (str): Where this brand's panel lives. The brand's own attached hostname when it has one,
                otherwise the platform panel — never a hostname that does not resolve yet, because a link the customer cannot
                reach is worse than the leak it hides.
            support_url (str): The brand's support page. Empty for the client of a branded reseller that set none: such a
                client reaches the reseller only, never the platform.
            status_url (str): The brand's status page. Empty for the client of a branded reseller that set none, the same
                rule as `support_url`; the panel then shows no status entry.
            terms_url (str): The reseller's own terms of service, for its CLIENTS only (the panel footer and the sign-in
                screen). Empty for everyone else, our own customers included: a branded client is never handed the platform's
                terms as its provider's.
            privacy_url (str): The reseller's own privacy policy; the same rule as `terms_url`.
            logo_url (str): Empty when the brand has set no logo; the client then renders the name.
            primary_colour (str): Empty when the brand has set no colour; the client then uses its default.
            is_white_label (bool): `false` for Zinn®'s own identity. Lets a surface say "this is white-labelled" without
                comparing the name to a literal.
            is_client_of_reseller (bool): `true` when your organisation buys through an active reseller programme above it
                (at any depth), whether or not that reseller bought white-label. This is the COMMERCIAL answer: the catalogue,
                prices and upsells you are shown follow it, so a reseller's client is always quoted its reseller's offer and
                prices (`GET /v1/catalog/app/plans`), never the public list. `false` for a direct customer and for an
                organisation that runs its own active reseller programme.
            is_client_of_branded_reseller (bool): `true` only when a white-label brand belongs to an organisation **above**
                yours, so that brand speaks to you. Implies `is_client_of_reseller`.

                ⛔ Not the same question as `is_white_label`, and support links turn on the difference: a reseller and their
                client both resolve the reseller's brand, so both read `is_white_label: true`. Only the client is kept away from
                Zinn® support (a client reaches their provider, never us); a surface keyed on `is_white_label` alone would take
                our own help away from the reseller too. Voice, support routing and help links follow this flag; a reseller
                without white-label shows the platform identity.
            provider_takes_tickets (bool): `true` only for a white-label reseller's client whose reseller answers tickets in
                its own support desk. Tickets that client opens go to the reseller, so the panel offers the ticket form;
                otherwise the panel shows the reseller's own support link.
            developer_tools (bool): Whether this panel shows the developer tools (API keys, the API console and the command-
                line tool). Always `true`, except for a white-label reseller's client whose reseller has not switched
                `client_developer_tools` on (off by default).
            locales (list[str]): The languages this panel may be shown in, in registry order. Every language we ship, unless
                the caller is a reseller's client and that reseller narrowed the list. Never empty.

                Served here rather than on its own endpoint so the language switcher and the brand can never disagree about
                which tenant they are rendering.
            default_locale (str): The language a new account under this brand starts in. Always a member of `locales`.
            locales_restricted (bool): `true` when a reseller narrowed the list, so a surface can explain why a language is
                missing instead of looking broken.
            language_switcher (bool): `false` when the reseller has removed the language control from their clients' panel.
                Render no picker — not a disabled one. `locales` stays populated regardless: hiding a control never narrows the
                set of languages that exist, and `default_locale` still has to be renderable.
            currencies (list[str]): The currencies this panel may quote in, in registry order. Every currency we can charge,
                unless the caller is a reseller's client and that reseller narrowed the list. Never empty.
            default_currency (str): What a viewer under this brand is quoted in before they choose. Always a member of
                `currencies`.
            currencies_restricted (bool): `true` when a reseller narrowed the list, so a surface can explain why a currency
                is missing instead of looking broken.
            currency_switcher (bool): `false` when the reseller has removed the currency control. Every client of that
                reseller is then quoted in `default_currency`.
            palette (BrandPalette): Design-system colour tokens the brand chose, `{token: "#rrggbb"}`. **Empty for the
                platform**, which means *"use the design system's own"* — expressed as absence rather than as our values, so a
                restyle of the design system cannot leave a panel painting yesterday's colours with every test green.
            font_stack (str): A complete CSS `font-family` value, fallbacks included. Never a bare family name: a brand
                whose webfont fails to load must land somewhere chosen, not on the browser's default serif. `""` for a white-
                label brand that never chose a typeface: keep the house font.
            font_css_url (str): A stylesheet installing a self-hosted Google family, or `""` for a catalogue font that needs
                no bytes.

                ⛔ Served from **our** origin, never `fonts.googleapis.com`. A `<link>` to Google on a white-label panel sends
                every client's IP address and a `Referer` naming their provider's hostname to a third party on each page load.
            nav_position (str):
            density (str):
            corner_radius (str):
            colour_scheme (str): The scheme a first visit lands on.
            favicon_url (str): The brand's icon, already falling back to its logo. Empty means *"leave whatever the surface
                has"* — never our mark, because on a reseller's hostname that is the leak.
            email_logo_url (str): The mark for transactional mail; falls back to the panel logo.
            menu_items (list[BrandNavLink]): Custom navigation links the provider added, **already filtered** to what this
                reader may see.
            lines_not_offered (list[str] | Unset): Product-line codes that your reseller does not sell to you, and that you
                hold no live subscription in. The panel's menu hides those lines' screens, as `GET /v1/catalog/app/plans` hides
                their plans. Always empty for a direct customer. A line you already hold stays listed in your menu, because
                existing clients keep running when their reseller stops selling a line.
    """

    name: str
    dashboard_url: str
    support_url: str
    status_url: str
    terms_url: str
    privacy_url: str
    logo_url: str
    primary_colour: str
    is_white_label: bool
    is_client_of_reseller: bool
    is_client_of_branded_reseller: bool
    provider_takes_tickets: bool
    developer_tools: bool
    locales: list[str]
    default_locale: str
    locales_restricted: bool
    language_switcher: bool
    currencies: list[str]
    default_currency: str
    currencies_restricted: bool
    currency_switcher: bool
    palette: BrandPalette
    font_stack: str
    font_css_url: str
    nav_position: str
    density: str
    corner_radius: str
    colour_scheme: str
    favicon_url: str
    email_logo_url: str
    menu_items: list[BrandNavLink]
    lines_not_offered: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        dashboard_url = self.dashboard_url

        support_url = self.support_url

        status_url = self.status_url

        terms_url = self.terms_url

        privacy_url = self.privacy_url

        logo_url = self.logo_url

        primary_colour = self.primary_colour

        is_white_label = self.is_white_label

        is_client_of_reseller = self.is_client_of_reseller

        is_client_of_branded_reseller = self.is_client_of_branded_reseller

        provider_takes_tickets = self.provider_takes_tickets

        developer_tools = self.developer_tools

        locales = self.locales

        default_locale = self.default_locale

        locales_restricted = self.locales_restricted

        language_switcher = self.language_switcher

        currencies = self.currencies

        default_currency = self.default_currency

        currencies_restricted = self.currencies_restricted

        currency_switcher = self.currency_switcher

        palette = self.palette.to_dict()

        font_stack = self.font_stack

        font_css_url = self.font_css_url

        nav_position = self.nav_position

        density = self.density

        corner_radius = self.corner_radius

        colour_scheme = self.colour_scheme

        favicon_url = self.favicon_url

        email_logo_url = self.email_logo_url

        menu_items = []
        for menu_items_item_data in self.menu_items:
            menu_items_item = menu_items_item_data.to_dict()
            menu_items.append(menu_items_item)

        lines_not_offered: list[str] | Unset = UNSET
        if not isinstance(self.lines_not_offered, Unset):
            lines_not_offered = self.lines_not_offered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "dashboard_url": dashboard_url,
                "support_url": support_url,
                "status_url": status_url,
                "terms_url": terms_url,
                "privacy_url": privacy_url,
                "logo_url": logo_url,
                "primary_colour": primary_colour,
                "is_white_label": is_white_label,
                "is_client_of_reseller": is_client_of_reseller,
                "is_client_of_branded_reseller": is_client_of_branded_reseller,
                "provider_takes_tickets": provider_takes_tickets,
                "developer_tools": developer_tools,
                "locales": locales,
                "default_locale": default_locale,
                "locales_restricted": locales_restricted,
                "language_switcher": language_switcher,
                "currencies": currencies,
                "default_currency": default_currency,
                "currencies_restricted": currencies_restricted,
                "currency_switcher": currency_switcher,
                "palette": palette,
                "font_stack": font_stack,
                "font_css_url": font_css_url,
                "nav_position": nav_position,
                "density": density,
                "corner_radius": corner_radius,
                "colour_scheme": colour_scheme,
                "favicon_url": favicon_url,
                "email_logo_url": email_logo_url,
                "menu_items": menu_items,
            }
        )
        if lines_not_offered is not UNSET:
            field_dict["lines_not_offered"] = lines_not_offered

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.brand_nav_link import BrandNavLink  # noqa: PLC0415
        from ..models.brand_palette import BrandPalette  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        dashboard_url = d.pop("dashboard_url")

        support_url = d.pop("support_url")

        status_url = d.pop("status_url")

        terms_url = d.pop("terms_url")

        privacy_url = d.pop("privacy_url")

        logo_url = d.pop("logo_url")

        primary_colour = d.pop("primary_colour")

        is_white_label = d.pop("is_white_label")

        is_client_of_reseller = d.pop("is_client_of_reseller")

        is_client_of_branded_reseller = d.pop("is_client_of_branded_reseller")

        provider_takes_tickets = d.pop("provider_takes_tickets")

        developer_tools = d.pop("developer_tools")

        locales = cast(list[str], d.pop("locales"))

        default_locale = d.pop("default_locale")

        locales_restricted = d.pop("locales_restricted")

        language_switcher = d.pop("language_switcher")

        currencies = cast(list[str], d.pop("currencies"))

        default_currency = d.pop("default_currency")

        currencies_restricted = d.pop("currencies_restricted")

        currency_switcher = d.pop("currency_switcher")

        palette = BrandPalette.from_dict(d.pop("palette"))

        font_stack = d.pop("font_stack")

        font_css_url = d.pop("font_css_url")

        nav_position = d.pop("nav_position")

        density = d.pop("density")

        corner_radius = d.pop("corner_radius")

        colour_scheme = d.pop("colour_scheme")

        favicon_url = d.pop("favicon_url")

        email_logo_url = d.pop("email_logo_url")

        menu_items = []
        _menu_items = d.pop("menu_items")
        for menu_items_item_data in _menu_items:
            menu_items_item = BrandNavLink.from_dict(menu_items_item_data)

            menu_items.append(menu_items_item)

        lines_not_offered = cast(list[str], d.pop("lines_not_offered", UNSET))

        brand = cls(
            name=name,
            dashboard_url=dashboard_url,
            support_url=support_url,
            status_url=status_url,
            terms_url=terms_url,
            privacy_url=privacy_url,
            logo_url=logo_url,
            primary_colour=primary_colour,
            is_white_label=is_white_label,
            is_client_of_reseller=is_client_of_reseller,
            is_client_of_branded_reseller=is_client_of_branded_reseller,
            provider_takes_tickets=provider_takes_tickets,
            developer_tools=developer_tools,
            locales=locales,
            default_locale=default_locale,
            locales_restricted=locales_restricted,
            language_switcher=language_switcher,
            currencies=currencies,
            default_currency=default_currency,
            currencies_restricted=currencies_restricted,
            currency_switcher=currency_switcher,
            palette=palette,
            font_stack=font_stack,
            font_css_url=font_css_url,
            nav_position=nav_position,
            density=density,
            corner_radius=corner_radius,
            colour_scheme=colour_scheme,
            favicon_url=favicon_url,
            email_logo_url=email_logo_url,
            menu_items=menu_items,
            lines_not_offered=lines_not_offered,
        )

        brand.additional_properties = d
        return brand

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
