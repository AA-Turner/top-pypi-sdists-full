"""
Type annotations for route53 service client paginators.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_route53.client import Route53Client
    from types_boto3_route53.paginator import (
        ListCidrBlocksPaginator,
        ListCidrCollectionsPaginator,
        ListCidrLocationsPaginator,
        ListHealthCheckSourcesPaginator,
        ListHealthChecksBySourcePaginator,
        ListHealthChecksPaginator,
        ListHostedZoneChangeBatchesPaginator,
        ListHostedZonesByVPCPaginator,
        ListHostedZonesPaginator,
        ListQueryLoggingConfigsPaginator,
        ListResourceRecordSetChangesPaginator,
        ListResourceRecordSetProtectionsPaginator,
        ListResourceRecordSetsPaginator,
        ListVPCAssociationAuthorizationsPaginator,
    )

    session = Session()
    client: Route53Client = session.client("route53")

    list_cidr_blocks_paginator: ListCidrBlocksPaginator = client.get_paginator("list_cidr_blocks")
    list_cidr_collections_paginator: ListCidrCollectionsPaginator = client.get_paginator("list_cidr_collections")
    list_cidr_locations_paginator: ListCidrLocationsPaginator = client.get_paginator("list_cidr_locations")
    list_health_check_sources_paginator: ListHealthCheckSourcesPaginator = client.get_paginator("list_health_check_sources")
    list_health_checks_by_source_paginator: ListHealthChecksBySourcePaginator = client.get_paginator("list_health_checks_by_source")
    list_health_checks_paginator: ListHealthChecksPaginator = client.get_paginator("list_health_checks")
    list_hosted_zone_change_batches_paginator: ListHostedZoneChangeBatchesPaginator = client.get_paginator("list_hosted_zone_change_batches")
    list_hosted_zones_by_vpc_paginator: ListHostedZonesByVPCPaginator = client.get_paginator("list_hosted_zones_by_vpc")
    list_hosted_zones_paginator: ListHostedZonesPaginator = client.get_paginator("list_hosted_zones")
    list_query_logging_configs_paginator: ListQueryLoggingConfigsPaginator = client.get_paginator("list_query_logging_configs")
    list_resource_record_set_changes_paginator: ListResourceRecordSetChangesPaginator = client.get_paginator("list_resource_record_set_changes")
    list_resource_record_set_protections_paginator: ListResourceRecordSetProtectionsPaginator = client.get_paginator("list_resource_record_set_protections")
    list_resource_record_sets_paginator: ListResourceRecordSetsPaginator = client.get_paginator("list_resource_record_sets")
    list_vpc_association_authorizations_paginator: ListVPCAssociationAuthorizationsPaginator = client.get_paginator("list_vpc_association_authorizations")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from botocore.paginate import PageIterator, Paginator

from .type_defs import (
    ListCidrBlocksRequestPaginateTypeDef,
    ListCidrBlocksResponseTypeDef,
    ListCidrCollectionsRequestPaginateTypeDef,
    ListCidrCollectionsResponseTypeDef,
    ListCidrLocationsRequestPaginateTypeDef,
    ListCidrLocationsResponseTypeDef,
    ListHealthChecksBySourceRequestPaginateTypeDef,
    ListHealthChecksBySourceResponseTypeDef,
    ListHealthCheckSourcesRequestPaginateTypeDef,
    ListHealthCheckSourcesResponseTypeDef,
    ListHealthChecksRequestPaginateTypeDef,
    ListHealthChecksResponseTypeDef,
    ListHostedZoneChangeBatchesRequestPaginateTypeDef,
    ListHostedZoneChangeBatchesResponseTypeDef,
    ListHostedZonesByVPCRequestPaginateTypeDef,
    ListHostedZonesByVPCResponseTypeDef,
    ListHostedZonesRequestPaginateTypeDef,
    ListHostedZonesResponseTypeDef,
    ListQueryLoggingConfigsRequestPaginateTypeDef,
    ListQueryLoggingConfigsResponseTypeDef,
    ListResourceRecordSetChangesRequestPaginateTypeDef,
    ListResourceRecordSetChangesResponseTypeDef,
    ListResourceRecordSetProtectionsRequestPaginateTypeDef,
    ListResourceRecordSetProtectionsResponseTypeDef,
    ListResourceRecordSetsRequestPaginateTypeDef,
    ListResourceRecordSetsResponseTypeDef,
    ListVPCAssociationAuthorizationsRequestPaginateTypeDef,
    ListVPCAssociationAuthorizationsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListCidrBlocksPaginator",
    "ListCidrCollectionsPaginator",
    "ListCidrLocationsPaginator",
    "ListHealthCheckSourcesPaginator",
    "ListHealthChecksBySourcePaginator",
    "ListHealthChecksPaginator",
    "ListHostedZoneChangeBatchesPaginator",
    "ListHostedZonesByVPCPaginator",
    "ListHostedZonesPaginator",
    "ListQueryLoggingConfigsPaginator",
    "ListResourceRecordSetChangesPaginator",
    "ListResourceRecordSetProtectionsPaginator",
    "ListResourceRecordSetsPaginator",
    "ListVPCAssociationAuthorizationsPaginator",
)


if TYPE_CHECKING:
    _ListCidrBlocksPaginatorBase = Paginator[ListCidrBlocksResponseTypeDef]
else:
    _ListCidrBlocksPaginatorBase = Paginator  # type: ignore[assignment]


class ListCidrBlocksPaginator(_ListCidrBlocksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListCidrBlocks.html#Route53.Paginator.ListCidrBlocks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listcidrblockspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCidrBlocksRequestPaginateTypeDef]
    ) -> PageIterator[ListCidrBlocksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListCidrBlocks.html#Route53.Paginator.ListCidrBlocks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listcidrblockspaginator)
        """


if TYPE_CHECKING:
    _ListCidrCollectionsPaginatorBase = Paginator[ListCidrCollectionsResponseTypeDef]
else:
    _ListCidrCollectionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCidrCollectionsPaginator(_ListCidrCollectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListCidrCollections.html#Route53.Paginator.ListCidrCollections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listcidrcollectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCidrCollectionsRequestPaginateTypeDef]
    ) -> PageIterator[ListCidrCollectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListCidrCollections.html#Route53.Paginator.ListCidrCollections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listcidrcollectionspaginator)
        """


if TYPE_CHECKING:
    _ListCidrLocationsPaginatorBase = Paginator[ListCidrLocationsResponseTypeDef]
else:
    _ListCidrLocationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListCidrLocationsPaginator(_ListCidrLocationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListCidrLocations.html#Route53.Paginator.ListCidrLocations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listcidrlocationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCidrLocationsRequestPaginateTypeDef]
    ) -> PageIterator[ListCidrLocationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListCidrLocations.html#Route53.Paginator.ListCidrLocations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listcidrlocationspaginator)
        """


if TYPE_CHECKING:
    _ListHealthCheckSourcesPaginatorBase = Paginator[ListHealthCheckSourcesResponseTypeDef]
else:
    _ListHealthCheckSourcesPaginatorBase = Paginator  # type: ignore[assignment]


class ListHealthCheckSourcesPaginator(_ListHealthCheckSourcesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHealthCheckSources.html#Route53.Paginator.ListHealthCheckSources)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhealthchecksourcespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHealthCheckSourcesRequestPaginateTypeDef]
    ) -> PageIterator[ListHealthCheckSourcesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHealthCheckSources.html#Route53.Paginator.ListHealthCheckSources.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhealthchecksourcespaginator)
        """


if TYPE_CHECKING:
    _ListHealthChecksBySourcePaginatorBase = Paginator[ListHealthChecksBySourceResponseTypeDef]
else:
    _ListHealthChecksBySourcePaginatorBase = Paginator  # type: ignore[assignment]


class ListHealthChecksBySourcePaginator(_ListHealthChecksBySourcePaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHealthChecksBySource.html#Route53.Paginator.ListHealthChecksBySource)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhealthchecksbysourcepaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHealthChecksBySourceRequestPaginateTypeDef]
    ) -> PageIterator[ListHealthChecksBySourceResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHealthChecksBySource.html#Route53.Paginator.ListHealthChecksBySource.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhealthchecksbysourcepaginator)
        """


if TYPE_CHECKING:
    _ListHealthChecksPaginatorBase = Paginator[ListHealthChecksResponseTypeDef]
else:
    _ListHealthChecksPaginatorBase = Paginator  # type: ignore[assignment]


class ListHealthChecksPaginator(_ListHealthChecksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHealthChecks.html#Route53.Paginator.ListHealthChecks)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhealthcheckspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHealthChecksRequestPaginateTypeDef]
    ) -> PageIterator[ListHealthChecksResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHealthChecks.html#Route53.Paginator.ListHealthChecks.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhealthcheckspaginator)
        """


if TYPE_CHECKING:
    _ListHostedZoneChangeBatchesPaginatorBase = Paginator[
        ListHostedZoneChangeBatchesResponseTypeDef
    ]
else:
    _ListHostedZoneChangeBatchesPaginatorBase = Paginator  # type: ignore[assignment]


class ListHostedZoneChangeBatchesPaginator(_ListHostedZoneChangeBatchesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHostedZoneChangeBatches.html#Route53.Paginator.ListHostedZoneChangeBatches)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhostedzonechangebatchespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHostedZoneChangeBatchesRequestPaginateTypeDef]
    ) -> PageIterator[ListHostedZoneChangeBatchesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHostedZoneChangeBatches.html#Route53.Paginator.ListHostedZoneChangeBatches.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhostedzonechangebatchespaginator)
        """


if TYPE_CHECKING:
    _ListHostedZonesByVPCPaginatorBase = Paginator[ListHostedZonesByVPCResponseTypeDef]
else:
    _ListHostedZonesByVPCPaginatorBase = Paginator  # type: ignore[assignment]


class ListHostedZonesByVPCPaginator(_ListHostedZonesByVPCPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHostedZonesByVPC.html#Route53.Paginator.ListHostedZonesByVPC)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhostedzonesbyvpcpaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHostedZonesByVPCRequestPaginateTypeDef]
    ) -> PageIterator[ListHostedZonesByVPCResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHostedZonesByVPC.html#Route53.Paginator.ListHostedZonesByVPC.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhostedzonesbyvpcpaginator)
        """


if TYPE_CHECKING:
    _ListHostedZonesPaginatorBase = Paginator[ListHostedZonesResponseTypeDef]
else:
    _ListHostedZonesPaginatorBase = Paginator  # type: ignore[assignment]


class ListHostedZonesPaginator(_ListHostedZonesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHostedZones.html#Route53.Paginator.ListHostedZones)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhostedzonespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListHostedZonesRequestPaginateTypeDef]
    ) -> PageIterator[ListHostedZonesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListHostedZones.html#Route53.Paginator.ListHostedZones.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listhostedzonespaginator)
        """


if TYPE_CHECKING:
    _ListQueryLoggingConfigsPaginatorBase = Paginator[ListQueryLoggingConfigsResponseTypeDef]
else:
    _ListQueryLoggingConfigsPaginatorBase = Paginator  # type: ignore[assignment]


class ListQueryLoggingConfigsPaginator(_ListQueryLoggingConfigsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListQueryLoggingConfigs.html#Route53.Paginator.ListQueryLoggingConfigs)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listqueryloggingconfigspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListQueryLoggingConfigsRequestPaginateTypeDef]
    ) -> PageIterator[ListQueryLoggingConfigsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListQueryLoggingConfigs.html#Route53.Paginator.ListQueryLoggingConfigs.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listqueryloggingconfigspaginator)
        """


if TYPE_CHECKING:
    _ListResourceRecordSetChangesPaginatorBase = Paginator[
        ListResourceRecordSetChangesResponseTypeDef
    ]
else:
    _ListResourceRecordSetChangesPaginatorBase = Paginator  # type: ignore[assignment]


class ListResourceRecordSetChangesPaginator(_ListResourceRecordSetChangesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListResourceRecordSetChanges.html#Route53.Paginator.ListResourceRecordSetChanges)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listresourcerecordsetchangespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResourceRecordSetChangesRequestPaginateTypeDef]
    ) -> PageIterator[ListResourceRecordSetChangesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListResourceRecordSetChanges.html#Route53.Paginator.ListResourceRecordSetChanges.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listresourcerecordsetchangespaginator)
        """


if TYPE_CHECKING:
    _ListResourceRecordSetProtectionsPaginatorBase = Paginator[
        ListResourceRecordSetProtectionsResponseTypeDef
    ]
else:
    _ListResourceRecordSetProtectionsPaginatorBase = Paginator  # type: ignore[assignment]


class ListResourceRecordSetProtectionsPaginator(_ListResourceRecordSetProtectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListResourceRecordSetProtections.html#Route53.Paginator.ListResourceRecordSetProtections)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listresourcerecordsetprotectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResourceRecordSetProtectionsRequestPaginateTypeDef]
    ) -> PageIterator[ListResourceRecordSetProtectionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListResourceRecordSetProtections.html#Route53.Paginator.ListResourceRecordSetProtections.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listresourcerecordsetprotectionspaginator)
        """


if TYPE_CHECKING:
    _ListResourceRecordSetsPaginatorBase = Paginator[ListResourceRecordSetsResponseTypeDef]
else:
    _ListResourceRecordSetsPaginatorBase = Paginator  # type: ignore[assignment]


class ListResourceRecordSetsPaginator(_ListResourceRecordSetsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListResourceRecordSets.html#Route53.Paginator.ListResourceRecordSets)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listresourcerecordsetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListResourceRecordSetsRequestPaginateTypeDef]
    ) -> PageIterator[ListResourceRecordSetsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListResourceRecordSets.html#Route53.Paginator.ListResourceRecordSets.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listresourcerecordsetspaginator)
        """


if TYPE_CHECKING:
    _ListVPCAssociationAuthorizationsPaginatorBase = Paginator[
        ListVPCAssociationAuthorizationsResponseTypeDef
    ]
else:
    _ListVPCAssociationAuthorizationsPaginatorBase = Paginator  # type: ignore[assignment]


class ListVPCAssociationAuthorizationsPaginator(_ListVPCAssociationAuthorizationsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListVPCAssociationAuthorizations.html#Route53.Paginator.ListVPCAssociationAuthorizations)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listvpcassociationauthorizationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListVPCAssociationAuthorizationsRequestPaginateTypeDef]
    ) -> PageIterator[ListVPCAssociationAuthorizationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/route53/paginator/ListVPCAssociationAuthorizations.html#Route53.Paginator.ListVPCAssociationAuthorizations.paginate)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/paginators/#listvpcassociationauthorizationspaginator)
        """
