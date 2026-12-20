from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_server_capacity import ComputeServerCapacity
    from ..models.compute_server_site import ComputeServerSite
    from ..models.compute_server_sites_application_choices_item import ComputeServerSitesApplicationChoicesItem
    from ..models.compute_server_sites_licence_offer_type_0 import ComputeServerSitesLicenceOfferType0
    from ..models.compute_server_sites_php_versions_by_line import ComputeServerSitesPhpVersionsByLine


T = TypeVar("T", bound="ComputeServerSites")


@_attrs_define
class ComputeServerSites:
    """The sites on one server plus whether a new one can be deployed there.

    Attributes:
        server_id (UUID):
        application_choices (list[ComputeServerSitesApplicationChoicesItem]): CP-APPS. Every application the deploy
            dialog lists, grouped like the create-site picker (`website` for wordpress/php/static/node/python, else the
            application's category,: `node` is the customer's own Node.js app, named `Node.js`, `python` their own WSGI app,
            named `Python`). An entry the server's standard stack cannot run carries `available: false` and its `refusal`
            code (`app_needs_runtime` for packaged Node.js applications other than Strapi, Payload, n8n and Ghost (CP-G3:
            Ghost on the server's MariaDB, no memory bar), `app_needs_more_memory` when Magento is asked for on a server
            with under 8 GB of memory (on 8 GB+ the first store lays down its OpenSearch and Valkey stack on the box),
            `app_needs_4gb_memory` when Payload is asked for on a server with under 4 GB, or whose size was not read,
            `strapi_needs_4gb_memory` the same for Strapi, `n8n_needs_4gb_memory` for n8n). An entry with
            `needs_licence_key` (WHMCS) takes a licence: from our WHMCS reseller pool by default
            (`application_licence_source: zinn`), or the customer's own key (`own` plus `application_licence_key`).
        licence_offer (ComputeServerSitesLicenceOfferType0 | None): CP-APPS r3. The WHMCS licence we sell with a deploy
            (the default `application_licence_source: zinn`): its tier and monthly price, billed from the first successful
            install. `null` while none is on sale to this organisation; the dialog then offers the customer's own key only.
        managed (bool): True when the platform runs this server as a site host.
        can_deploy (bool):
        refusal (None | str):
        capacity (ComputeServerCapacity | None):
        applications (list[str]):
        php_versions (list[str]): The PHP versions offered for the default (`mainstream`) line, narrowed to the builds
            this server has once it answers (an Ubuntu 24.04 box runs 8.1 and newer only).
        product_lines (list[str]): The lines a site can be deployed here as, default first (`mainstream`,
            `footprint_free`).
        php_versions_by_line (ComputeServerSitesPhpVersionsByLine): The PHP versions offered per entry of
            `product_lines`, newest first, narrowed to the builds this server has; a deploy naming another version is
            refused (`bad_php_version`).
        data (list[ComputeServerSite]):
        php_default (str | Unset): CP-G6. The server's own PHP default for a new site (`putComputeServerPhp`); a deploy
            naming no version starts on it while the server and the line still offer it. Empty means the product line's
            default.
    """

    server_id: UUID
    application_choices: list[ComputeServerSitesApplicationChoicesItem]
    licence_offer: ComputeServerSitesLicenceOfferType0 | None
    managed: bool
    can_deploy: bool
    refusal: None | str
    capacity: ComputeServerCapacity | None
    applications: list[str]
    php_versions: list[str]
    product_lines: list[str]
    php_versions_by_line: ComputeServerSitesPhpVersionsByLine
    data: list[ComputeServerSite]
    php_default: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_server_capacity import ComputeServerCapacity  # noqa: PLC0415
        from ..models.compute_server_sites_licence_offer_type_0 import ComputeServerSitesLicenceOfferType0  # noqa: PLC0415

        server_id = str(self.server_id)

        application_choices = []
        for application_choices_item_data in self.application_choices:
            application_choices_item = application_choices_item_data.to_dict()
            application_choices.append(application_choices_item)

        licence_offer: dict[str, Any] | None
        if isinstance(self.licence_offer, ComputeServerSitesLicenceOfferType0):
            licence_offer = self.licence_offer.to_dict()
        else:
            licence_offer = self.licence_offer

        managed = self.managed

        can_deploy = self.can_deploy

        refusal: None | str
        refusal = self.refusal

        capacity: dict[str, Any] | None
        if isinstance(self.capacity, ComputeServerCapacity):
            capacity = self.capacity.to_dict()
        else:
            capacity = self.capacity

        applications = self.applications

        php_versions = self.php_versions

        product_lines = self.product_lines

        php_versions_by_line = self.php_versions_by_line.to_dict()

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        php_default = self.php_default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "server_id": server_id,
                "application_choices": application_choices,
                "licence_offer": licence_offer,
                "managed": managed,
                "can_deploy": can_deploy,
                "refusal": refusal,
                "capacity": capacity,
                "applications": applications,
                "php_versions": php_versions,
                "product_lines": product_lines,
                "php_versions_by_line": php_versions_by_line,
                "data": data,
            }
        )
        if php_default is not UNSET:
            field_dict["php_default"] = php_default

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_capacity import ComputeServerCapacity  # noqa: PLC0415
        from ..models.compute_server_site import ComputeServerSite  # noqa: PLC0415
        from ..models.compute_server_sites_application_choices_item import ComputeServerSitesApplicationChoicesItem  # noqa: PLC0415
        from ..models.compute_server_sites_licence_offer_type_0 import ComputeServerSitesLicenceOfferType0  # noqa: PLC0415
        from ..models.compute_server_sites_php_versions_by_line import ComputeServerSitesPhpVersionsByLine  # noqa: PLC0415

        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        application_choices = []
        _application_choices = d.pop("application_choices")
        for application_choices_item_data in _application_choices:
            application_choices_item = ComputeServerSitesApplicationChoicesItem.from_dict(application_choices_item_data)

            application_choices.append(application_choices_item)

        def _parse_licence_offer(data: object) -> ComputeServerSitesLicenceOfferType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                licence_offer_type_0 = ComputeServerSitesLicenceOfferType0.from_dict(data)

                return licence_offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeServerSitesLicenceOfferType0 | None, data)

        licence_offer = _parse_licence_offer(d.pop("licence_offer"))

        managed = d.pop("managed")

        can_deploy = d.pop("can_deploy")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        def _parse_capacity(data: object) -> ComputeServerCapacity | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                capacity_type_0 = ComputeServerCapacity.from_dict(data)

                return capacity_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeServerCapacity | None, data)

        capacity = _parse_capacity(d.pop("capacity"))

        applications = cast(list[str], d.pop("applications"))

        php_versions = cast(list[str], d.pop("php_versions"))

        product_lines = cast(list[str], d.pop("product_lines"))

        php_versions_by_line = ComputeServerSitesPhpVersionsByLine.from_dict(d.pop("php_versions_by_line"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeServerSite.from_dict(data_item_data)

            data.append(data_item)

        php_default = d.pop("php_default", UNSET)

        compute_server_sites = cls(
            server_id=server_id,
            application_choices=application_choices,
            licence_offer=licence_offer,
            managed=managed,
            can_deploy=can_deploy,
            refusal=refusal,
            capacity=capacity,
            applications=applications,
            php_versions=php_versions,
            product_lines=product_lines,
            php_versions_by_line=php_versions_by_line,
            data=data,
            php_default=php_default,
        )

        compute_server_sites.additional_properties = d
        return compute_server_sites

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
