"""
Main interface for sesv2 service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_sesv2/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_sesv2 import (
        Client,
        ListEmailIdentityCertificatesPaginator,
        ListMultiRegionEndpointsPaginator,
        ListRecommendationEventsPaginator,
        ListReputationEntitiesPaginator,
        ListResourceTenantsPaginator,
        ListTenantResourcesPaginator,
        ListTenantsPaginator,
        SESV2Client,
    )

    session = Session()
    client: SESV2Client = session.client("sesv2")

    list_email_identity_certificates_paginator: ListEmailIdentityCertificatesPaginator = client.get_paginator("list_email_identity_certificates")
    list_multi_region_endpoints_paginator: ListMultiRegionEndpointsPaginator = client.get_paginator("list_multi_region_endpoints")
    list_recommendation_events_paginator: ListRecommendationEventsPaginator = client.get_paginator("list_recommendation_events")
    list_reputation_entities_paginator: ListReputationEntitiesPaginator = client.get_paginator("list_reputation_entities")
    list_resource_tenants_paginator: ListResourceTenantsPaginator = client.get_paginator("list_resource_tenants")
    list_tenant_resources_paginator: ListTenantResourcesPaginator = client.get_paginator("list_tenant_resources")
    list_tenants_paginator: ListTenantsPaginator = client.get_paginator("list_tenants")
    ```
"""

from .client import SESV2Client
from .paginator import (
    ListEmailIdentityCertificatesPaginator,
    ListMultiRegionEndpointsPaginator,
    ListRecommendationEventsPaginator,
    ListReputationEntitiesPaginator,
    ListResourceTenantsPaginator,
    ListTenantResourcesPaginator,
    ListTenantsPaginator,
)

Client = SESV2Client


__all__ = (
    "Client",
    "ListEmailIdentityCertificatesPaginator",
    "ListMultiRegionEndpointsPaginator",
    "ListRecommendationEventsPaginator",
    "ListReputationEntitiesPaginator",
    "ListResourceTenantsPaginator",
    "ListTenantResourcesPaginator",
    "ListTenantsPaginator",
    "SESV2Client",
)
