"""
Type annotations for acm-pca service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_acm_pca.client import ACMPCAClient
    from types_aiobotocore_acm_pca.paginator import (
        ListCertificateAuthoritiesPaginator,
        ListCertificateAuthorityAssociationsPaginator,
        ListCertificateAuthorityReplicasPaginator,
        ListPermissionsPaginator,
        ListTagsPaginator,
    )

    session = get_session()
    with session.create_client("acm-pca") as client:
        client: ACMPCAClient

        list_certificate_authorities_paginator: ListCertificateAuthoritiesPaginator = client.get_paginator("list_certificate_authorities")
        list_certificate_authority_associations_paginator: ListCertificateAuthorityAssociationsPaginator = client.get_paginator("list_certificate_authority_associations")
        list_certificate_authority_replicas_paginator: ListCertificateAuthorityReplicasPaginator = client.get_paginator("list_certificate_authority_replicas")
        list_permissions_paginator: ListPermissionsPaginator = client.get_paginator("list_permissions")
        list_tags_paginator: ListTagsPaginator = client.get_paginator("list_tags")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListCertificateAuthoritiesRequestPaginateTypeDef,
    ListCertificateAuthoritiesResponseTypeDef,
    ListCertificateAuthorityAssociationsRequestPaginateTypeDef,
    ListCertificateAuthorityAssociationsResponseTypeDef,
    ListCertificateAuthorityReplicasRequestPaginateTypeDef,
    ListCertificateAuthorityReplicasResponseTypeDef,
    ListPermissionsRequestPaginateTypeDef,
    ListPermissionsResponseTypeDef,
    ListTagsRequestPaginateTypeDef,
    ListTagsResponseTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListCertificateAuthoritiesPaginator",
    "ListCertificateAuthorityAssociationsPaginator",
    "ListCertificateAuthorityReplicasPaginator",
    "ListPermissionsPaginator",
    "ListTagsPaginator",
)


if TYPE_CHECKING:
    _ListCertificateAuthoritiesPaginatorBase = AioPaginator[
        ListCertificateAuthoritiesResponseTypeDef
    ]
else:
    _ListCertificateAuthoritiesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCertificateAuthoritiesPaginator(_ListCertificateAuthoritiesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListCertificateAuthorities.html#ACMPCA.Paginator.ListCertificateAuthorities)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listcertificateauthoritiespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCertificateAuthoritiesRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCertificateAuthoritiesResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListCertificateAuthorities.html#ACMPCA.Paginator.ListCertificateAuthorities.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listcertificateauthoritiespaginator)
        """


if TYPE_CHECKING:
    _ListCertificateAuthorityAssociationsPaginatorBase = AioPaginator[
        ListCertificateAuthorityAssociationsResponseTypeDef
    ]
else:
    _ListCertificateAuthorityAssociationsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCertificateAuthorityAssociationsPaginator(
    _ListCertificateAuthorityAssociationsPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListCertificateAuthorityAssociations.html#ACMPCA.Paginator.ListCertificateAuthorityAssociations)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listcertificateauthorityassociationspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCertificateAuthorityAssociationsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCertificateAuthorityAssociationsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListCertificateAuthorityAssociations.html#ACMPCA.Paginator.ListCertificateAuthorityAssociations.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listcertificateauthorityassociationspaginator)
        """


if TYPE_CHECKING:
    _ListCertificateAuthorityReplicasPaginatorBase = AioPaginator[
        ListCertificateAuthorityReplicasResponseTypeDef
    ]
else:
    _ListCertificateAuthorityReplicasPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCertificateAuthorityReplicasPaginator(_ListCertificateAuthorityReplicasPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListCertificateAuthorityReplicas.html#ACMPCA.Paginator.ListCertificateAuthorityReplicas)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listcertificateauthorityreplicaspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCertificateAuthorityReplicasRequestPaginateTypeDef]
    ) -> AioPageIterator[ListCertificateAuthorityReplicasResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListCertificateAuthorityReplicas.html#ACMPCA.Paginator.ListCertificateAuthorityReplicas.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listcertificateauthorityreplicaspaginator)
        """


if TYPE_CHECKING:
    _ListPermissionsPaginatorBase = AioPaginator[ListPermissionsResponseTypeDef]
else:
    _ListPermissionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListPermissionsPaginator(_ListPermissionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListPermissions.html#ACMPCA.Paginator.ListPermissions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listpermissionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListPermissionsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListPermissionsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListPermissions.html#ACMPCA.Paginator.ListPermissions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listpermissionspaginator)
        """


if TYPE_CHECKING:
    _ListTagsPaginatorBase = AioPaginator[ListTagsResponseTypeDef]
else:
    _ListTagsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListTagsPaginator(_ListTagsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListTags.html#ACMPCA.Paginator.ListTags)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listtagspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListTagsRequestPaginateTypeDef]
    ) -> AioPageIterator[ListTagsResponseTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/acm-pca/paginator/ListTags.html#ACMPCA.Paginator.ListTags.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_acm_pca/paginators/#listtagspaginator)
        """
