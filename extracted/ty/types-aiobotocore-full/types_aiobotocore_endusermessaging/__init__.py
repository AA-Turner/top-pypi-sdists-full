"""
Main interface for endusermessaging service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_endusermessaging/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_endusermessaging import (
        BrandProfileActiveWaiter,
        Client,
        EndUserMessagingClient,
        JobSuccessWaiter,
        ListAgreementAcceptancesPaginator,
        ListAgreementsPaginator,
        ListBrandProfileAttributesPaginator,
        ListBrandProfilesPaginator,
        ListJobsPaginator,
        ListNotifyCodeConfigurationsPaginator,
        ListRegistrationsFromBrandProfilePaginator,
    )

    session = get_session()
    async with session.create_client("endusermessaging") as client:
        client: EndUserMessagingClient
        ...


    brand_profile_active_waiter: BrandProfileActiveWaiter = client.get_waiter("brand_profile_active")
    job_success_waiter: JobSuccessWaiter = client.get_waiter("job_success")

    list_agreement_acceptances_paginator: ListAgreementAcceptancesPaginator = client.get_paginator("list_agreement_acceptances")
    list_agreements_paginator: ListAgreementsPaginator = client.get_paginator("list_agreements")
    list_brand_profile_attributes_paginator: ListBrandProfileAttributesPaginator = client.get_paginator("list_brand_profile_attributes")
    list_brand_profiles_paginator: ListBrandProfilesPaginator = client.get_paginator("list_brand_profiles")
    list_jobs_paginator: ListJobsPaginator = client.get_paginator("list_jobs")
    list_notify_code_configurations_paginator: ListNotifyCodeConfigurationsPaginator = client.get_paginator("list_notify_code_configurations")
    list_registrations_from_brand_profile_paginator: ListRegistrationsFromBrandProfilePaginator = client.get_paginator("list_registrations_from_brand_profile")
    ```
"""

from .client import EndUserMessagingClient
from .paginator import (
    ListAgreementAcceptancesPaginator,
    ListAgreementsPaginator,
    ListBrandProfileAttributesPaginator,
    ListBrandProfilesPaginator,
    ListJobsPaginator,
    ListNotifyCodeConfigurationsPaginator,
    ListRegistrationsFromBrandProfilePaginator,
)
from .waiter import BrandProfileActiveWaiter, JobSuccessWaiter

Client = EndUserMessagingClient


__all__ = (
    "BrandProfileActiveWaiter",
    "Client",
    "EndUserMessagingClient",
    "JobSuccessWaiter",
    "ListAgreementAcceptancesPaginator",
    "ListAgreementsPaginator",
    "ListBrandProfileAttributesPaginator",
    "ListBrandProfilesPaginator",
    "ListJobsPaginator",
    "ListNotifyCodeConfigurationsPaginator",
    "ListRegistrationsFromBrandProfilePaginator",
)
