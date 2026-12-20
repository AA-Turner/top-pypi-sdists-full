from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_source import SiteSource
from ..models.stack_type import StackType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cdn_choice import SiteCdnChoice
    from ..models.site_deploy_target_offer import SiteDeployTargetOffer
    from ..models.site_dns_choice import SiteDnsChoice
    from ..models.site_provider_options_edge import SiteProviderOptionsEdge
    from ..models.site_provider_options_labels import SiteProviderOptionsLabels
    from ..models.site_provider_options_wordpress_install import SiteProviderOptionsWordpressInstall
    from ..models.site_provider_options_wordpress_theme import SiteProviderOptionsWordpressTheme


T = TypeVar("T", bound="SiteProviderOptions")


@_attrs_define
class SiteProviderOptions:
    """What this organization may choose from when creating a site: the CDN and DNS vendors, the application stacks, and
    the content sources. Vendor keys only — no account identifiers, labels or counts, and nothing about any other
    tenant's placement.

    `stacks` and `sources` are served rather than compiled into a client because both are properties of *this
    deployment*: a stack is offerable only once a blueprint ships for it, and a source is offerable only once something
    can build from it. A client that carried its own list would offer options the create call then refuses.

        Attributes:
            product_line (str): The product line the answer was computed for (echoed from the query). Example: mainstream.
            cdn (SiteCdnChoice):
            edge (SiteProviderOptionsEdge): Which CDN and DNS choices this product line has at all. `cdn` is `full` (the
                free Zinn® edge network on by default once the site has its own domain, Premium CDN, or the customer's own CDN),
                `byo_only` (the customer's own CDN only; files hosting) or `none`. `dns` is `ours_or_own` (our nameservers or
                the customer's own DNS), `optional` (our nameservers only if asked; cloud and private cloud) or `none`.
                `vendor_picker` is true only on Footprint-Free, the one line whose customer names the CDN and DNS vendor;
                elsewhere `cdn.vendors` and `dns.vendors` are empty and `POST /v1/sites` refuses `cdn_vendor` and `dns_vendor`.
            dns (SiteDnsChoice):
            stacks (list[StackType]): The `stack_type` values that can actually be provisioned on `stack_target` — those
                with a published blueprint AND runnable where the plan places the site. The vendor one-click catalogue exists
                only on a resold target, and the applications we install ourselves only on our fleet; a stack absent here is a
                `422` on create with `code: STACK_NOT_ON_TARGET` on `stack_type`. On our fleet the list is also held to the
                stacks the product line ships blueprints for (the Nextcloud line offers Nextcloud and ownCloud only). Example:
                ['php', 'static', 'wordpress'].
            stack_target (str): The deploy target `stacks` was computed for — where a site created now with the same
                `product_line` and `subscription_id` would be placed. Example: fleet.
            sources (list[SiteSource]): The `source` values a site can actually be built from. `migrate` and `wayback`
                appear only where the import workflows are deployed; elsewhere offering them would create a site with no content
                and no error.

                ⛔ `site_blueprint` is always present and is **not a starting point a customer picks from a list** — it is what a
                create carrying `site_blueprint_id` records. A client that offered it as a third radio beside `blueprint` would
                be showing two controls for one decision; the blueprint picker is the control. Example: ['blueprint',
                'site_blueprint'].
            wordpress_theme (SiteProviderOptionsWordpressTheme): The answers this product line accepts for a new WordPress
                site's theme. `default` installs nothing (WordPress's own default theme in the current release), `choose` is
                `theme` on `POST /v1/sites`, and `random` is `random_theme` — offered on Footprint-Free only. Served from the
                same rule the create enforces.
            deploy_targets (list[SiteDeployTargetOffer]): The edge hosts this organization can point a new site at — its own
                connected provider accounts, sold through the extra-externally-hosted-sites add-on.

                **Every** edge host appears, including the ones this organization cannot use right now, each carrying why. A
                picker that hid an unavailable target could not tell a customer that connecting an account or buying a slot
                would unlock it, and the add-on is offered nowhere else in the create flow.

                ⛔ This list is about **your own** accounts. Which of our platforms your plan places you on — the fleet, or a
                resold package — is not in it and is not a choice; see `deploy_target` on `SiteCreate`.
            labels (SiteProviderOptionsLabels | Unset): `Vendor -> customer-facing name` for every CDN and DNS network this
                answer names (`cdn.vendors`, the DNS pool, `dns.paid`, `dns.registrar_scoped`), from the platform's one name
                map, so the wizard names a network exactly as the CDN tab, the move targets and the connect form do. DNS
                networks carry their real name.
            default_stack (str | Unset): The stack the create form opens on for this line when the customer has not chosen
                one: the line's own product (Node on Developer Hosting, Nextcloud on the Nextcloud line), otherwise the first of
                `stacks` in display order. Always a member of `stacks`, or empty when `stacks` is empty. Example: wordpress.
            default_application (str | Unset): The fleet application the create form pre-selects with `default_stack` on a
                line whose product is one application on a choice stack (Magento Open Source on the Magento line), or empty.
                Always an application `default_stack` installs. A plan that names its own application still wins, and so does
                the customer's choice. Example: magento.
            wordpress_install (SiteProviderOptionsWordpressInstall | Unset): What the create wizard's "Advanced" install
                options may offer, from the same rule `POST /v1/sites` validates `wp_locale` and `wp_version` against.
    """

    product_line: str
    cdn: SiteCdnChoice
    edge: SiteProviderOptionsEdge
    dns: SiteDnsChoice
    stacks: list[StackType]
    stack_target: str
    sources: list[SiteSource]
    wordpress_theme: SiteProviderOptionsWordpressTheme
    deploy_targets: list[SiteDeployTargetOffer]
    labels: SiteProviderOptionsLabels | Unset = UNSET
    default_stack: str | Unset = UNSET
    default_application: str | Unset = UNSET
    wordpress_install: SiteProviderOptionsWordpressInstall | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_line = self.product_line

        cdn = self.cdn.to_dict()

        edge = self.edge.to_dict()

        dns = self.dns.to_dict()

        stacks = []
        for stacks_item_data in self.stacks:
            stacks_item = stacks_item_data.value
            stacks.append(stacks_item)

        stack_target = self.stack_target

        sources = []
        for sources_item_data in self.sources:
            sources_item = sources_item_data.value
            sources.append(sources_item)

        wordpress_theme = self.wordpress_theme.to_dict()

        deploy_targets = []
        for deploy_targets_item_data in self.deploy_targets:
            deploy_targets_item = deploy_targets_item_data.to_dict()
            deploy_targets.append(deploy_targets_item)

        labels: dict[str, Any] | Unset = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels.to_dict()

        default_stack = self.default_stack

        default_application = self.default_application

        wordpress_install: dict[str, Any] | Unset = UNSET
        if not isinstance(self.wordpress_install, Unset):
            wordpress_install = self.wordpress_install.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
                "cdn": cdn,
                "edge": edge,
                "dns": dns,
                "stacks": stacks,
                "stack_target": stack_target,
                "sources": sources,
                "wordpress_theme": wordpress_theme,
                "deploy_targets": deploy_targets,
            }
        )
        if labels is not UNSET:
            field_dict["labels"] = labels
        if default_stack is not UNSET:
            field_dict["default_stack"] = default_stack
        if default_application is not UNSET:
            field_dict["default_application"] = default_application
        if wordpress_install is not UNSET:
            field_dict["wordpress_install"] = wordpress_install

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cdn_choice import SiteCdnChoice  # noqa: PLC0415
        from ..models.site_deploy_target_offer import SiteDeployTargetOffer  # noqa: PLC0415
        from ..models.site_dns_choice import SiteDnsChoice  # noqa: PLC0415
        from ..models.site_provider_options_edge import SiteProviderOptionsEdge  # noqa: PLC0415
        from ..models.site_provider_options_labels import SiteProviderOptionsLabels  # noqa: PLC0415
        from ..models.site_provider_options_wordpress_install import SiteProviderOptionsWordpressInstall  # noqa: PLC0415
        from ..models.site_provider_options_wordpress_theme import SiteProviderOptionsWordpressTheme  # noqa: PLC0415

        d = dict(src_dict)
        product_line = d.pop("product_line")

        cdn = SiteCdnChoice.from_dict(d.pop("cdn"))

        edge = SiteProviderOptionsEdge.from_dict(d.pop("edge"))

        dns = SiteDnsChoice.from_dict(d.pop("dns"))

        stacks = []
        _stacks = d.pop("stacks")
        for stacks_item_data in _stacks:
            stacks_item = StackType(stacks_item_data)

            stacks.append(stacks_item)

        stack_target = d.pop("stack_target")

        sources = []
        _sources = d.pop("sources")
        for sources_item_data in _sources:
            sources_item = SiteSource(sources_item_data)

            sources.append(sources_item)

        wordpress_theme = SiteProviderOptionsWordpressTheme.from_dict(d.pop("wordpress_theme"))

        deploy_targets = []
        _deploy_targets = d.pop("deploy_targets")
        for deploy_targets_item_data in _deploy_targets:
            deploy_targets_item = SiteDeployTargetOffer.from_dict(deploy_targets_item_data)

            deploy_targets.append(deploy_targets_item)

        _labels = d.pop("labels", UNSET)
        labels: SiteProviderOptionsLabels | Unset
        if isinstance(_labels, Unset):
            labels = UNSET
        else:
            labels = SiteProviderOptionsLabels.from_dict(_labels)

        default_stack = d.pop("default_stack", UNSET)

        default_application = d.pop("default_application", UNSET)

        _wordpress_install = d.pop("wordpress_install", UNSET)
        wordpress_install: SiteProviderOptionsWordpressInstall | Unset
        if isinstance(_wordpress_install, Unset):
            wordpress_install = UNSET
        else:
            wordpress_install = SiteProviderOptionsWordpressInstall.from_dict(_wordpress_install)

        site_provider_options = cls(
            product_line=product_line,
            cdn=cdn,
            edge=edge,
            dns=dns,
            stacks=stacks,
            stack_target=stack_target,
            sources=sources,
            wordpress_theme=wordpress_theme,
            deploy_targets=deploy_targets,
            labels=labels,
            default_stack=default_stack,
            default_application=default_application,
            wordpress_install=wordpress_install,
        )

        site_provider_options.additional_properties = d
        return site_provider_options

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
