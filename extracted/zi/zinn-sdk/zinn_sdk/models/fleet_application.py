from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.fleet_application_category import FleetApplicationCategory
from ..models.runtime import Runtime
from ..models.stack_type import StackType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.fleet_application_licence_offer_type_0 import FleetApplicationLicenceOfferType0


T = TypeVar("T", bound="FleetApplication")


@_attrs_define
class FleetApplication:
    """One application the platform installs on its own fleet (docs/139). Distinct from `SiteApplication`, which is a
    **vendor** catalogue entry read live from the resold platform: this one is ours, so it carries our own copy rather
    than third-party marketing prose, and it names the stack it answers.

        Attributes:
            category (FleetApplicationCategory): What kind of software an application is (s1006 Q305): the buy screen groups
                the catalogue by it and offers each goal ("a website", "an online shop", "a ready-made app", "my own code",
                "online courses") every application of the categories that goal serves. A closed set — `other` is the engine's
                answer for an application it has not classified, and a client must still offer it (as a ready-made app).
            needs_licence (bool): Whether the application's installer needs the customer's own licence key (WHMCS). When
                `true`, creating a site with it requires `application_licence_key`.
            php_versions (list[str]): The PHP versions the application's vendor supports, oldest first. Empty means any
                version the product line offers. A site created with no `php_version` gets the last (newest) entry; any other
                version is refused with a 422 on `php_version`.
            key (str): The identifier sent back when creating a site, e.g. `strapi`. Example: strapi.
            name (str): The project's own name, as a proper noun. Not translated. Example: Strapi.
            stack_type (StackType): The application stack a site runs (docs/04 §1).

                `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only** (docs/139, docs/564): we install
                them ourselves from each project's own distribution, and the tuning that makes them work — PHP extensions
                through CloudLinux's selector, a per-account ini, LVE caps, a crontab, a Redis ACL user — has no equivalent on a
                resold package. A site on one of those stacks whose placement is not our fleet is refused rather than
                provisioned as an empty account.

                `php_app` and `one_click` are the two halves of "application hosting" and are not interchangeable. `one_click`
                installs from a resold platform's own catalogue and can only be built on a resold deploy target; `php_app`
                installs from the application project's own release onto the Zinn® fleet, tuned per application, and can only be
                built there. The applications each offers are read from different endpoints — `/v1/hosting/applications` for the
                first, `/v1/hosting/fleet-applications` for the second.
            runtime (Runtime): The runtime the web server serves the site with. `node`, `python` and `ruby` are long-lived
                application processes the web server itself runs (docs/715); `dotnet` is one the platform supervises and the web
                server proxies to (docs/681 §6b).
            summary (str): One sentence of **our** copy describing what it is for. Localised through the frontend catalogue;
                this is the English reference.
            admin_path (str): Where the customer signs in, relative to the site root. Example: /admin.
            needs_database (bool): Whether the install uses the account's MariaDB database. `false` for Payload, which has
                no MySQL adapter upstream and is wired to SQLite inside the account.
            licence_offer (FleetApplicationLicenceOfferType0 | None | Unset): The licence we sell with this application
                (create the site with `application_licence_source: zinn`), or `null` when it takes no licence or we are not
                selling one to the acting organisation just now (the sale has a launch switch; until it is on, only its pilot
                organisations are offered it). The price is per month, net of tax, in integer minor units.
            vendor_url (str | Unset): The project's own site. Rendered as a link, never followed by us.
            product_lines (list[str] | Unset): Only on `listCatalogApplications`: the active product lines whose application
                policy offers this application — the public site's one source for "which plans can install it" (D32723). A line
                with no policy row offers nothing (fails closed).
    """

    category: FleetApplicationCategory
    needs_licence: bool
    php_versions: list[str]
    key: str
    name: str
    stack_type: StackType
    runtime: Runtime
    summary: str
    admin_path: str
    needs_database: bool
    licence_offer: FleetApplicationLicenceOfferType0 | None | Unset = UNSET
    vendor_url: str | Unset = UNSET
    product_lines: list[str] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.fleet_application_licence_offer_type_0 import FleetApplicationLicenceOfferType0  # noqa: PLC0415

        category = self.category.value

        needs_licence = self.needs_licence

        php_versions = self.php_versions

        key = self.key

        name = self.name

        stack_type = self.stack_type.value

        runtime = self.runtime.value

        summary = self.summary

        admin_path = self.admin_path

        needs_database = self.needs_database

        licence_offer: dict[str, Any] | None | Unset
        if isinstance(self.licence_offer, Unset):
            licence_offer = UNSET
        elif isinstance(self.licence_offer, FleetApplicationLicenceOfferType0):
            licence_offer = self.licence_offer.to_dict()
        else:
            licence_offer = self.licence_offer

        vendor_url = self.vendor_url

        product_lines: list[str] | Unset = UNSET
        if not isinstance(self.product_lines, Unset):
            product_lines = self.product_lines

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "category": category,
                "needs_licence": needs_licence,
                "php_versions": php_versions,
                "key": key,
                "name": name,
                "stack_type": stack_type,
                "runtime": runtime,
                "summary": summary,
                "admin_path": admin_path,
                "needs_database": needs_database,
            }
        )
        if licence_offer is not UNSET:
            field_dict["licence_offer"] = licence_offer
        if vendor_url is not UNSET:
            field_dict["vendor_url"] = vendor_url
        if product_lines is not UNSET:
            field_dict["product_lines"] = product_lines

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fleet_application_licence_offer_type_0 import FleetApplicationLicenceOfferType0  # noqa: PLC0415

        d = dict(src_dict)
        category = FleetApplicationCategory(d.pop("category"))

        needs_licence = d.pop("needs_licence")

        php_versions = cast(list[str], d.pop("php_versions"))

        key = d.pop("key")

        name = d.pop("name")

        stack_type = StackType(d.pop("stack_type"))

        runtime = Runtime(d.pop("runtime"))

        summary = d.pop("summary")

        admin_path = d.pop("admin_path")

        needs_database = d.pop("needs_database")

        def _parse_licence_offer(data: object) -> FleetApplicationLicenceOfferType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                licence_offer_type_0 = FleetApplicationLicenceOfferType0.from_dict(data)

                return licence_offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(FleetApplicationLicenceOfferType0 | None | Unset, data)

        licence_offer = _parse_licence_offer(d.pop("licence_offer", UNSET))

        vendor_url = d.pop("vendor_url", UNSET)

        product_lines = cast(list[str], d.pop("product_lines", UNSET))

        fleet_application = cls(
            category=category,
            needs_licence=needs_licence,
            php_versions=php_versions,
            key=key,
            name=name,
            stack_type=stack_type,
            runtime=runtime,
            summary=summary,
            admin_path=admin_path,
            needs_database=needs_database,
            licence_offer=licence_offer,
            vendor_url=vendor_url,
            product_lines=product_lines,
        )

        return fleet_application
