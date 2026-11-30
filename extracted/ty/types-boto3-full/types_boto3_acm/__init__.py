"""
Main interface for acm service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_acm/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_acm import (
        ACMClient,
        AcmeDomainValidationDeletedWaiter,
        AcmeDomainValidationValidatedWaiter,
        AcmeEndpointActiveWaiter,
        AcmeEndpointDeletedWaiter,
        CertificateValidatedWaiter,
        Client,
        ListAcmeAccountsPaginator,
        ListAcmeDomainValidationsPaginator,
        ListAcmeEndpointsPaginator,
        ListAcmeExternalAccountBindingsPaginator,
        ListCertificateDomainValidationsPaginator,
        ListCertificatesPaginator,
        ListInventoryFindingsPaginator,
        ListInventoryRelatedResourcesPaginator,
        ListInventoryUsagesPaginator,
        SearchCertificatesPaginator,
        SearchInventoryPaginator,
    )

    session = Session()
    client: ACMClient = session.client("acm")

    acme_domain_validation_deleted_waiter: AcmeDomainValidationDeletedWaiter = client.get_waiter("acme_domain_validation_deleted")
    acme_domain_validation_validated_waiter: AcmeDomainValidationValidatedWaiter = client.get_waiter("acme_domain_validation_validated")
    acme_endpoint_active_waiter: AcmeEndpointActiveWaiter = client.get_waiter("acme_endpoint_active")
    acme_endpoint_deleted_waiter: AcmeEndpointDeletedWaiter = client.get_waiter("acme_endpoint_deleted")
    certificate_validated_waiter: CertificateValidatedWaiter = client.get_waiter("certificate_validated")

    list_acme_accounts_paginator: ListAcmeAccountsPaginator = client.get_paginator("list_acme_accounts")
    list_acme_domain_validations_paginator: ListAcmeDomainValidationsPaginator = client.get_paginator("list_acme_domain_validations")
    list_acme_endpoints_paginator: ListAcmeEndpointsPaginator = client.get_paginator("list_acme_endpoints")
    list_acme_external_account_bindings_paginator: ListAcmeExternalAccountBindingsPaginator = client.get_paginator("list_acme_external_account_bindings")
    list_certificate_domain_validations_paginator: ListCertificateDomainValidationsPaginator = client.get_paginator("list_certificate_domain_validations")
    list_certificates_paginator: ListCertificatesPaginator = client.get_paginator("list_certificates")
    list_inventory_findings_paginator: ListInventoryFindingsPaginator = client.get_paginator("list_inventory_findings")
    list_inventory_related_resources_paginator: ListInventoryRelatedResourcesPaginator = client.get_paginator("list_inventory_related_resources")
    list_inventory_usages_paginator: ListInventoryUsagesPaginator = client.get_paginator("list_inventory_usages")
    search_certificates_paginator: SearchCertificatesPaginator = client.get_paginator("search_certificates")
    search_inventory_paginator: SearchInventoryPaginator = client.get_paginator("search_inventory")
    ```
"""

from .client import ACMClient
from .paginator import (
    ListAcmeAccountsPaginator,
    ListAcmeDomainValidationsPaginator,
    ListAcmeEndpointsPaginator,
    ListAcmeExternalAccountBindingsPaginator,
    ListCertificateDomainValidationsPaginator,
    ListCertificatesPaginator,
    ListInventoryFindingsPaginator,
    ListInventoryRelatedResourcesPaginator,
    ListInventoryUsagesPaginator,
    SearchCertificatesPaginator,
    SearchInventoryPaginator,
)
from .waiter import (
    AcmeDomainValidationDeletedWaiter,
    AcmeDomainValidationValidatedWaiter,
    AcmeEndpointActiveWaiter,
    AcmeEndpointDeletedWaiter,
    CertificateValidatedWaiter,
)

Client = ACMClient


__all__ = (
    "ACMClient",
    "AcmeDomainValidationDeletedWaiter",
    "AcmeDomainValidationValidatedWaiter",
    "AcmeEndpointActiveWaiter",
    "AcmeEndpointDeletedWaiter",
    "CertificateValidatedWaiter",
    "Client",
    "ListAcmeAccountsPaginator",
    "ListAcmeDomainValidationsPaginator",
    "ListAcmeEndpointsPaginator",
    "ListAcmeExternalAccountBindingsPaginator",
    "ListCertificateDomainValidationsPaginator",
    "ListCertificatesPaginator",
    "ListInventoryFindingsPaginator",
    "ListInventoryRelatedResourcesPaginator",
    "ListInventoryUsagesPaginator",
    "SearchCertificatesPaginator",
    "SearchInventoryPaginator",
)
