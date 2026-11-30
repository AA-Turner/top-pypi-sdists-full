"""
Type annotations for credentialbroker-control service client waiters.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session

    from types_boto3_credentialbroker_control.client import CredentialBrokerControlClient
    from types_boto3_credentialbroker_control.waiter import (
        CredentialProviderDeletedWaiter,
        CredentialProviderPoolDeletedWaiter,
        CredentialProviderPoolReadyWaiter,
        CredentialProviderReadyWaiter,
    )

    session = Session()
    client: CredentialBrokerControlClient = session.client("credentialbroker-control")

    credential_provider_deleted_waiter: CredentialProviderDeletedWaiter = client.get_waiter("credential_provider_deleted")
    credential_provider_pool_deleted_waiter: CredentialProviderPoolDeletedWaiter = client.get_waiter("credential_provider_pool_deleted")
    credential_provider_pool_ready_waiter: CredentialProviderPoolReadyWaiter = client.get_waiter("credential_provider_pool_ready")
    credential_provider_ready_waiter: CredentialProviderReadyWaiter = client.get_waiter("credential_provider_ready")
    ```
"""

from __future__ import annotations

import sys

from botocore.waiter import Waiter

from .type_defs import (
    GetCredentialProviderPoolRequestWaitExtraTypeDef,
    GetCredentialProviderPoolRequestWaitTypeDef,
    GetCredentialProviderRequestWaitExtraTypeDef,
    GetCredentialProviderRequestWaitTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "CredentialProviderDeletedWaiter",
    "CredentialProviderPoolDeletedWaiter",
    "CredentialProviderPoolReadyWaiter",
    "CredentialProviderReadyWaiter",
)


class CredentialProviderDeletedWaiter(Waiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderDeleted.html#CredentialBrokerControl.Waiter.CredentialProviderDeleted)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderdeletedwaiter)
    """

    def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetCredentialProviderRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderDeleted.html#CredentialBrokerControl.Waiter.CredentialProviderDeleted.wait)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderdeletedwaiter)
        """


class CredentialProviderPoolDeletedWaiter(Waiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderPoolDeleted.html#CredentialBrokerControl.Waiter.CredentialProviderPoolDeleted)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderpooldeletedwaiter)
    """

    def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetCredentialProviderPoolRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderPoolDeleted.html#CredentialBrokerControl.Waiter.CredentialProviderPoolDeleted.wait)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderpooldeletedwaiter)
        """


class CredentialProviderPoolReadyWaiter(Waiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderPoolReady.html#CredentialBrokerControl.Waiter.CredentialProviderPoolReady)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderpoolreadywaiter)
    """

    def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetCredentialProviderPoolRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderPoolReady.html#CredentialBrokerControl.Waiter.CredentialProviderPoolReady.wait)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderpoolreadywaiter)
        """


class CredentialProviderReadyWaiter(Waiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderReady.html#CredentialBrokerControl.Waiter.CredentialProviderReady)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderreadywaiter)
    """

    def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetCredentialProviderRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/credentialbroker-control/waiter/CredentialProviderReady.html#CredentialBrokerControl.Waiter.CredentialProviderReady.wait)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_credentialbroker_control/waiters/#credentialproviderreadywaiter)
        """
