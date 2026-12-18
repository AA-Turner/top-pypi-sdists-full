"""
Type annotations for iam-toolbox service Client.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_iam_toolbox.client import IAMToolboxClient

    session = Session()
    client: IAMToolboxClient = session.client("iam-toolbox")
    ```
"""

from __future__ import annotations

import sys
from collections.abc import Mapping
from typing import Any

from botocore.client import BaseClient, ClientMeta
from botocore.errorfactory import BaseClientExceptions
from botocore.exceptions import ClientError as BotocoreClientError

from .paginator import GetRequestAuthorizationDetailsPaginator
from .type_defs import (
    GetRequestAuthorizationDetailsInputTypeDef,
    GetRequestAuthorizationDetailsOutputTypeDef,
    GetRequestAuthorizationPolicyInputTypeDef,
    GetRequestAuthorizationPolicyOutputTypeDef,
    TestRequestAuthorizationPoliciesInputTypeDef,
    TestRequestAuthorizationPoliciesOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Literal, Unpack
else:
    from typing_extensions import Literal, Unpack


__all__ = ("IAMToolboxClient",)


class Exceptions(BaseClientExceptions):
    AccessDeniedException: type[BotocoreClientError]
    ClientError: type[BotocoreClientError]
    InternalServerException: type[BotocoreClientError]
    ResourceNotFoundException: type[BotocoreClientError]
    ValidationException: type[BotocoreClientError]


class IAMToolboxClient(BaseClient):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox.html#IAMToolbox.Client)
    [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/)
    """

    meta: ClientMeta

    @property
    def exceptions(self) -> Exceptions:
        """
        IAMToolboxClient exceptions.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox.html#IAMToolbox.Client)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/#exceptions)
        """

    def can_paginate(self, operation_name: str) -> bool:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox/client/can_paginate.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/#can_paginate)
        """

    def generate_presigned_url(
        self,
        ClientMethod: str,
        Params: Mapping[str, Any] = ...,
        ExpiresIn: int = 3600,
        HttpMethod: str = ...,
    ) -> str:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox/client/generate_presigned_url.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/#generate_presigned_url)
        """

    def get_request_authorization_details(
        self, **kwargs: Unpack[GetRequestAuthorizationDetailsInputTypeDef]
    ) -> GetRequestAuthorizationDetailsOutputTypeDef:
        """
        Retrieves the authorization details for a specific access denied request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox/client/get_request_authorization_details.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/#get_request_authorization_details)
        """

    def get_request_authorization_policy(
        self, **kwargs: Unpack[GetRequestAuthorizationPolicyInputTypeDef]
    ) -> GetRequestAuthorizationPolicyOutputTypeDef:
        """
        Retrieves a policy that was evaluated for a specific access denied request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox/client/get_request_authorization_policy.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/#get_request_authorization_policy)
        """

    def test_request_authorization_policies(
        self, **kwargs: Unpack[TestRequestAuthorizationPoliciesInputTypeDef]
    ) -> TestRequestAuthorizationPoliciesOutputTypeDef:
        """
        Re-evaluates a copy of a captured authorization request after replacing one or
        more policies that were evaluated for the request.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox/client/test_request_authorization_policies.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/#test_request_authorization_policies)
        """

    def get_paginator(  # type: ignore[override]
        self, operation_name: Literal["get_request_authorization_details"]
    ) -> GetRequestAuthorizationDetailsPaginator:
        """
        Create a paginator for an operation.

        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/iam-toolbox/client/get_paginator.html)
        [Show types-boto3-full documentation](https://youtype.github.io/types_boto3_docs/types_boto3_iam_toolbox/client/#get_paginator)
        """
