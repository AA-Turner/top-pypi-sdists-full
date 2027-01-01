"""
Main interface for route53 service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_route53/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_route53 import (
        Client,
        HealthCheckSourceCreatedWaiter,
        HealthCheckSourceDeletedWaiter,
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
        ResourceRecordSetsChangedWaiter,
        Route53Client,
    )

    session = Session()
    client: Route53Client = session.client("route53")

    health_check_source_created_waiter: HealthCheckSourceCreatedWaiter = client.get_waiter("health_check_source_created")
    health_check_source_deleted_waiter: HealthCheckSourceDeletedWaiter = client.get_waiter("health_check_source_deleted")
    resource_record_sets_changed_waiter: ResourceRecordSetsChangedWaiter = client.get_waiter("resource_record_sets_changed")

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

from .client import Route53Client
from .paginator import (
    ListCidrBlocksPaginator,
    ListCidrCollectionsPaginator,
    ListCidrLocationsPaginator,
    ListHealthChecksBySourcePaginator,
    ListHealthCheckSourcesPaginator,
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
from .waiter import (
    HealthCheckSourceCreatedWaiter,
    HealthCheckSourceDeletedWaiter,
    ResourceRecordSetsChangedWaiter,
)

Client = Route53Client


__all__ = (
    "Client",
    "HealthCheckSourceCreatedWaiter",
    "HealthCheckSourceDeletedWaiter",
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
    "ResourceRecordSetsChangedWaiter",
    "Route53Client",
)
