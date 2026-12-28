"""
Type annotations for odb service client paginators.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_odb.client import OdbClient
    from types_aiobotocore_odb.paginator import (
        ListAutonomousDatabaseBackupsPaginator,
        ListAutonomousDatabaseCharacterSetsPaginator,
        ListAutonomousDatabaseClonesPaginator,
        ListAutonomousDatabasePeersPaginator,
        ListAutonomousDatabaseRefreshableClonesPaginator,
        ListAutonomousDatabaseVersionsPaginator,
        ListAutonomousDatabasesPaginator,
        ListAutonomousVirtualMachinesPaginator,
        ListCloudAutonomousVmClustersPaginator,
        ListCloudExadataInfrastructuresPaginator,
        ListCloudVmClustersPaginator,
        ListDbNodesPaginator,
        ListDbServersPaginator,
        ListDbSystemShapesPaginator,
        ListExadbVmClustersPaginator,
        ListExascaleDbStorageVaultsPaginator,
        ListFlexComponentsPaginator,
        ListGiMinorVersionsPaginator,
        ListGiVersionsPaginator,
        ListOdbNetworksPaginator,
        ListOdbPeeringConnectionsPaginator,
        ListSystemVersionsPaginator,
    )

    session = get_session()
    with session.create_client("odb") as client:
        client: OdbClient

        list_autonomous_database_backups_paginator: ListAutonomousDatabaseBackupsPaginator = client.get_paginator("list_autonomous_database_backups")
        list_autonomous_database_character_sets_paginator: ListAutonomousDatabaseCharacterSetsPaginator = client.get_paginator("list_autonomous_database_character_sets")
        list_autonomous_database_clones_paginator: ListAutonomousDatabaseClonesPaginator = client.get_paginator("list_autonomous_database_clones")
        list_autonomous_database_peers_paginator: ListAutonomousDatabasePeersPaginator = client.get_paginator("list_autonomous_database_peers")
        list_autonomous_database_refreshable_clones_paginator: ListAutonomousDatabaseRefreshableClonesPaginator = client.get_paginator("list_autonomous_database_refreshable_clones")
        list_autonomous_database_versions_paginator: ListAutonomousDatabaseVersionsPaginator = client.get_paginator("list_autonomous_database_versions")
        list_autonomous_databases_paginator: ListAutonomousDatabasesPaginator = client.get_paginator("list_autonomous_databases")
        list_autonomous_virtual_machines_paginator: ListAutonomousVirtualMachinesPaginator = client.get_paginator("list_autonomous_virtual_machines")
        list_cloud_autonomous_vm_clusters_paginator: ListCloudAutonomousVmClustersPaginator = client.get_paginator("list_cloud_autonomous_vm_clusters")
        list_cloud_exadata_infrastructures_paginator: ListCloudExadataInfrastructuresPaginator = client.get_paginator("list_cloud_exadata_infrastructures")
        list_cloud_vm_clusters_paginator: ListCloudVmClustersPaginator = client.get_paginator("list_cloud_vm_clusters")
        list_db_nodes_paginator: ListDbNodesPaginator = client.get_paginator("list_db_nodes")
        list_db_servers_paginator: ListDbServersPaginator = client.get_paginator("list_db_servers")
        list_db_system_shapes_paginator: ListDbSystemShapesPaginator = client.get_paginator("list_db_system_shapes")
        list_exadb_vm_clusters_paginator: ListExadbVmClustersPaginator = client.get_paginator("list_exadb_vm_clusters")
        list_exascale_db_storage_vaults_paginator: ListExascaleDbStorageVaultsPaginator = client.get_paginator("list_exascale_db_storage_vaults")
        list_flex_components_paginator: ListFlexComponentsPaginator = client.get_paginator("list_flex_components")
        list_gi_minor_versions_paginator: ListGiMinorVersionsPaginator = client.get_paginator("list_gi_minor_versions")
        list_gi_versions_paginator: ListGiVersionsPaginator = client.get_paginator("list_gi_versions")
        list_odb_networks_paginator: ListOdbNetworksPaginator = client.get_paginator("list_odb_networks")
        list_odb_peering_connections_paginator: ListOdbPeeringConnectionsPaginator = client.get_paginator("list_odb_peering_connections")
        list_system_versions_paginator: ListSystemVersionsPaginator = client.get_paginator("list_system_versions")
    ```
"""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from aiobotocore.paginate import AioPageIterator, AioPaginator

from .type_defs import (
    ListAutonomousDatabaseBackupsInputPaginateTypeDef,
    ListAutonomousDatabaseBackupsOutputTypeDef,
    ListAutonomousDatabaseCharacterSetsInputPaginateTypeDef,
    ListAutonomousDatabaseCharacterSetsOutputTypeDef,
    ListAutonomousDatabaseClonesInputPaginateTypeDef,
    ListAutonomousDatabaseClonesOutputTypeDef,
    ListAutonomousDatabasePeersInputPaginateTypeDef,
    ListAutonomousDatabasePeersOutputTypeDef,
    ListAutonomousDatabaseRefreshableClonesInputPaginateTypeDef,
    ListAutonomousDatabaseRefreshableClonesOutputTypeDef,
    ListAutonomousDatabasesInputPaginateTypeDef,
    ListAutonomousDatabasesOutputTypeDef,
    ListAutonomousDatabaseVersionsInputPaginateTypeDef,
    ListAutonomousDatabaseVersionsOutputTypeDef,
    ListAutonomousVirtualMachinesInputPaginateTypeDef,
    ListAutonomousVirtualMachinesOutputTypeDef,
    ListCloudAutonomousVmClustersInputPaginateTypeDef,
    ListCloudAutonomousVmClustersOutputTypeDef,
    ListCloudExadataInfrastructuresInputPaginateTypeDef,
    ListCloudExadataInfrastructuresOutputTypeDef,
    ListCloudVmClustersInputPaginateTypeDef,
    ListCloudVmClustersOutputTypeDef,
    ListDbNodesInputPaginateTypeDef,
    ListDbNodesOutputTypeDef,
    ListDbServersInputPaginateTypeDef,
    ListDbServersOutputTypeDef,
    ListDbSystemShapesInputPaginateTypeDef,
    ListDbSystemShapesOutputTypeDef,
    ListExadbVmClustersInputPaginateTypeDef,
    ListExadbVmClustersOutputTypeDef,
    ListExascaleDbStorageVaultsInputPaginateTypeDef,
    ListExascaleDbStorageVaultsOutputTypeDef,
    ListFlexComponentsInputPaginateTypeDef,
    ListFlexComponentsOutputTypeDef,
    ListGiMinorVersionsInputPaginateTypeDef,
    ListGiMinorVersionsOutputTypeDef,
    ListGiVersionsInputPaginateTypeDef,
    ListGiVersionsOutputTypeDef,
    ListOdbNetworksInputPaginateTypeDef,
    ListOdbNetworksOutputTypeDef,
    ListOdbPeeringConnectionsInputPaginateTypeDef,
    ListOdbPeeringConnectionsOutputTypeDef,
    ListSystemVersionsInputPaginateTypeDef,
    ListSystemVersionsOutputTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "ListAutonomousDatabaseBackupsPaginator",
    "ListAutonomousDatabaseCharacterSetsPaginator",
    "ListAutonomousDatabaseClonesPaginator",
    "ListAutonomousDatabasePeersPaginator",
    "ListAutonomousDatabaseRefreshableClonesPaginator",
    "ListAutonomousDatabaseVersionsPaginator",
    "ListAutonomousDatabasesPaginator",
    "ListAutonomousVirtualMachinesPaginator",
    "ListCloudAutonomousVmClustersPaginator",
    "ListCloudExadataInfrastructuresPaginator",
    "ListCloudVmClustersPaginator",
    "ListDbNodesPaginator",
    "ListDbServersPaginator",
    "ListDbSystemShapesPaginator",
    "ListExadbVmClustersPaginator",
    "ListExascaleDbStorageVaultsPaginator",
    "ListFlexComponentsPaginator",
    "ListGiMinorVersionsPaginator",
    "ListGiVersionsPaginator",
    "ListOdbNetworksPaginator",
    "ListOdbPeeringConnectionsPaginator",
    "ListSystemVersionsPaginator",
)


if TYPE_CHECKING:
    _ListAutonomousDatabaseBackupsPaginatorBase = AioPaginator[
        ListAutonomousDatabaseBackupsOutputTypeDef
    ]
else:
    _ListAutonomousDatabaseBackupsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousDatabaseBackupsPaginator(_ListAutonomousDatabaseBackupsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseBackups.html#Odb.Paginator.ListAutonomousDatabaseBackups)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasebackupspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousDatabaseBackupsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousDatabaseBackupsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseBackups.html#Odb.Paginator.ListAutonomousDatabaseBackups.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasebackupspaginator)
        """


if TYPE_CHECKING:
    _ListAutonomousDatabaseCharacterSetsPaginatorBase = AioPaginator[
        ListAutonomousDatabaseCharacterSetsOutputTypeDef
    ]
else:
    _ListAutonomousDatabaseCharacterSetsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousDatabaseCharacterSetsPaginator(
    _ListAutonomousDatabaseCharacterSetsPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseCharacterSets.html#Odb.Paginator.ListAutonomousDatabaseCharacterSets)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasecharactersetspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousDatabaseCharacterSetsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousDatabaseCharacterSetsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseCharacterSets.html#Odb.Paginator.ListAutonomousDatabaseCharacterSets.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasecharactersetspaginator)
        """


if TYPE_CHECKING:
    _ListAutonomousDatabaseClonesPaginatorBase = AioPaginator[
        ListAutonomousDatabaseClonesOutputTypeDef
    ]
else:
    _ListAutonomousDatabaseClonesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousDatabaseClonesPaginator(_ListAutonomousDatabaseClonesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseClones.html#Odb.Paginator.ListAutonomousDatabaseClones)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabaseclonespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousDatabaseClonesInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousDatabaseClonesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseClones.html#Odb.Paginator.ListAutonomousDatabaseClones.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabaseclonespaginator)
        """


if TYPE_CHECKING:
    _ListAutonomousDatabasePeersPaginatorBase = AioPaginator[
        ListAutonomousDatabasePeersOutputTypeDef
    ]
else:
    _ListAutonomousDatabasePeersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousDatabasePeersPaginator(_ListAutonomousDatabasePeersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabasePeers.html#Odb.Paginator.ListAutonomousDatabasePeers)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasepeerspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousDatabasePeersInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousDatabasePeersOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabasePeers.html#Odb.Paginator.ListAutonomousDatabasePeers.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasepeerspaginator)
        """


if TYPE_CHECKING:
    _ListAutonomousDatabaseRefreshableClonesPaginatorBase = AioPaginator[
        ListAutonomousDatabaseRefreshableClonesOutputTypeDef
    ]
else:
    _ListAutonomousDatabaseRefreshableClonesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousDatabaseRefreshableClonesPaginator(
    _ListAutonomousDatabaseRefreshableClonesPaginatorBase
):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseRefreshableClones.html#Odb.Paginator.ListAutonomousDatabaseRefreshableClones)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabaserefreshableclonespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousDatabaseRefreshableClonesInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousDatabaseRefreshableClonesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseRefreshableClones.html#Odb.Paginator.ListAutonomousDatabaseRefreshableClones.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabaserefreshableclonespaginator)
        """


if TYPE_CHECKING:
    _ListAutonomousDatabaseVersionsPaginatorBase = AioPaginator[
        ListAutonomousDatabaseVersionsOutputTypeDef
    ]
else:
    _ListAutonomousDatabaseVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousDatabaseVersionsPaginator(_ListAutonomousDatabaseVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseVersions.html#Odb.Paginator.ListAutonomousDatabaseVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabaseversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousDatabaseVersionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousDatabaseVersionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabaseVersions.html#Odb.Paginator.ListAutonomousDatabaseVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabaseversionspaginator)
        """


if TYPE_CHECKING:
    _ListAutonomousDatabasesPaginatorBase = AioPaginator[ListAutonomousDatabasesOutputTypeDef]
else:
    _ListAutonomousDatabasesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousDatabasesPaginator(_ListAutonomousDatabasesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabases.html#Odb.Paginator.ListAutonomousDatabases)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousDatabasesInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousDatabasesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousDatabases.html#Odb.Paginator.ListAutonomousDatabases.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousdatabasespaginator)
        """


if TYPE_CHECKING:
    _ListAutonomousVirtualMachinesPaginatorBase = AioPaginator[
        ListAutonomousVirtualMachinesOutputTypeDef
    ]
else:
    _ListAutonomousVirtualMachinesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListAutonomousVirtualMachinesPaginator(_ListAutonomousVirtualMachinesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousVirtualMachines.html#Odb.Paginator.ListAutonomousVirtualMachines)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousvirtualmachinespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListAutonomousVirtualMachinesInputPaginateTypeDef]
    ) -> AioPageIterator[ListAutonomousVirtualMachinesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListAutonomousVirtualMachines.html#Odb.Paginator.ListAutonomousVirtualMachines.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listautonomousvirtualmachinespaginator)
        """


if TYPE_CHECKING:
    _ListCloudAutonomousVmClustersPaginatorBase = AioPaginator[
        ListCloudAutonomousVmClustersOutputTypeDef
    ]
else:
    _ListCloudAutonomousVmClustersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCloudAutonomousVmClustersPaginator(_ListCloudAutonomousVmClustersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListCloudAutonomousVmClusters.html#Odb.Paginator.ListCloudAutonomousVmClusters)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listcloudautonomousvmclusterspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCloudAutonomousVmClustersInputPaginateTypeDef]
    ) -> AioPageIterator[ListCloudAutonomousVmClustersOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListCloudAutonomousVmClusters.html#Odb.Paginator.ListCloudAutonomousVmClusters.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listcloudautonomousvmclusterspaginator)
        """


if TYPE_CHECKING:
    _ListCloudExadataInfrastructuresPaginatorBase = AioPaginator[
        ListCloudExadataInfrastructuresOutputTypeDef
    ]
else:
    _ListCloudExadataInfrastructuresPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCloudExadataInfrastructuresPaginator(_ListCloudExadataInfrastructuresPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListCloudExadataInfrastructures.html#Odb.Paginator.ListCloudExadataInfrastructures)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listcloudexadatainfrastructurespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCloudExadataInfrastructuresInputPaginateTypeDef]
    ) -> AioPageIterator[ListCloudExadataInfrastructuresOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListCloudExadataInfrastructures.html#Odb.Paginator.ListCloudExadataInfrastructures.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listcloudexadatainfrastructurespaginator)
        """


if TYPE_CHECKING:
    _ListCloudVmClustersPaginatorBase = AioPaginator[ListCloudVmClustersOutputTypeDef]
else:
    _ListCloudVmClustersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListCloudVmClustersPaginator(_ListCloudVmClustersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListCloudVmClusters.html#Odb.Paginator.ListCloudVmClusters)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listcloudvmclusterspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListCloudVmClustersInputPaginateTypeDef]
    ) -> AioPageIterator[ListCloudVmClustersOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListCloudVmClusters.html#Odb.Paginator.ListCloudVmClusters.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listcloudvmclusterspaginator)
        """


if TYPE_CHECKING:
    _ListDbNodesPaginatorBase = AioPaginator[ListDbNodesOutputTypeDef]
else:
    _ListDbNodesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDbNodesPaginator(_ListDbNodesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListDbNodes.html#Odb.Paginator.ListDbNodes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listdbnodespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDbNodesInputPaginateTypeDef]
    ) -> AioPageIterator[ListDbNodesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListDbNodes.html#Odb.Paginator.ListDbNodes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listdbnodespaginator)
        """


if TYPE_CHECKING:
    _ListDbServersPaginatorBase = AioPaginator[ListDbServersOutputTypeDef]
else:
    _ListDbServersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDbServersPaginator(_ListDbServersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListDbServers.html#Odb.Paginator.ListDbServers)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listdbserverspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDbServersInputPaginateTypeDef]
    ) -> AioPageIterator[ListDbServersOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListDbServers.html#Odb.Paginator.ListDbServers.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listdbserverspaginator)
        """


if TYPE_CHECKING:
    _ListDbSystemShapesPaginatorBase = AioPaginator[ListDbSystemShapesOutputTypeDef]
else:
    _ListDbSystemShapesPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListDbSystemShapesPaginator(_ListDbSystemShapesPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListDbSystemShapes.html#Odb.Paginator.ListDbSystemShapes)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listdbsystemshapespaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListDbSystemShapesInputPaginateTypeDef]
    ) -> AioPageIterator[ListDbSystemShapesOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListDbSystemShapes.html#Odb.Paginator.ListDbSystemShapes.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listdbsystemshapespaginator)
        """


if TYPE_CHECKING:
    _ListExadbVmClustersPaginatorBase = AioPaginator[ListExadbVmClustersOutputTypeDef]
else:
    _ListExadbVmClustersPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListExadbVmClustersPaginator(_ListExadbVmClustersPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListExadbVmClusters.html#Odb.Paginator.ListExadbVmClusters)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listexadbvmclusterspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListExadbVmClustersInputPaginateTypeDef]
    ) -> AioPageIterator[ListExadbVmClustersOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListExadbVmClusters.html#Odb.Paginator.ListExadbVmClusters.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listexadbvmclusterspaginator)
        """


if TYPE_CHECKING:
    _ListExascaleDbStorageVaultsPaginatorBase = AioPaginator[
        ListExascaleDbStorageVaultsOutputTypeDef
    ]
else:
    _ListExascaleDbStorageVaultsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListExascaleDbStorageVaultsPaginator(_ListExascaleDbStorageVaultsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListExascaleDbStorageVaults.html#Odb.Paginator.ListExascaleDbStorageVaults)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listexascaledbstoragevaultspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListExascaleDbStorageVaultsInputPaginateTypeDef]
    ) -> AioPageIterator[ListExascaleDbStorageVaultsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListExascaleDbStorageVaults.html#Odb.Paginator.ListExascaleDbStorageVaults.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listexascaledbstoragevaultspaginator)
        """


if TYPE_CHECKING:
    _ListFlexComponentsPaginatorBase = AioPaginator[ListFlexComponentsOutputTypeDef]
else:
    _ListFlexComponentsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListFlexComponentsPaginator(_ListFlexComponentsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListFlexComponents.html#Odb.Paginator.ListFlexComponents)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listflexcomponentspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListFlexComponentsInputPaginateTypeDef]
    ) -> AioPageIterator[ListFlexComponentsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListFlexComponents.html#Odb.Paginator.ListFlexComponents.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listflexcomponentspaginator)
        """


if TYPE_CHECKING:
    _ListGiMinorVersionsPaginatorBase = AioPaginator[ListGiMinorVersionsOutputTypeDef]
else:
    _ListGiMinorVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListGiMinorVersionsPaginator(_ListGiMinorVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListGiMinorVersions.html#Odb.Paginator.ListGiMinorVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listgiminorversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGiMinorVersionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListGiMinorVersionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListGiMinorVersions.html#Odb.Paginator.ListGiMinorVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listgiminorversionspaginator)
        """


if TYPE_CHECKING:
    _ListGiVersionsPaginatorBase = AioPaginator[ListGiVersionsOutputTypeDef]
else:
    _ListGiVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListGiVersionsPaginator(_ListGiVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListGiVersions.html#Odb.Paginator.ListGiVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listgiversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListGiVersionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListGiVersionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListGiVersions.html#Odb.Paginator.ListGiVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listgiversionspaginator)
        """


if TYPE_CHECKING:
    _ListOdbNetworksPaginatorBase = AioPaginator[ListOdbNetworksOutputTypeDef]
else:
    _ListOdbNetworksPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOdbNetworksPaginator(_ListOdbNetworksPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListOdbNetworks.html#Odb.Paginator.ListOdbNetworks)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listodbnetworkspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOdbNetworksInputPaginateTypeDef]
    ) -> AioPageIterator[ListOdbNetworksOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListOdbNetworks.html#Odb.Paginator.ListOdbNetworks.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listodbnetworkspaginator)
        """


if TYPE_CHECKING:
    _ListOdbPeeringConnectionsPaginatorBase = AioPaginator[ListOdbPeeringConnectionsOutputTypeDef]
else:
    _ListOdbPeeringConnectionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListOdbPeeringConnectionsPaginator(_ListOdbPeeringConnectionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListOdbPeeringConnections.html#Odb.Paginator.ListOdbPeeringConnections)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listodbpeeringconnectionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListOdbPeeringConnectionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListOdbPeeringConnectionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListOdbPeeringConnections.html#Odb.Paginator.ListOdbPeeringConnections.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listodbpeeringconnectionspaginator)
        """


if TYPE_CHECKING:
    _ListSystemVersionsPaginatorBase = AioPaginator[ListSystemVersionsOutputTypeDef]
else:
    _ListSystemVersionsPaginatorBase = AioPaginator  # type: ignore[assignment]


class ListSystemVersionsPaginator(_ListSystemVersionsPaginatorBase):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListSystemVersions.html#Odb.Paginator.ListSystemVersions)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listsystemversionspaginator)
    """

    def paginate(  # type: ignore[override]
        self, **kwargs: Unpack[ListSystemVersionsInputPaginateTypeDef]
    ) -> AioPageIterator[ListSystemVersionsOutputTypeDef]:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/odb/paginator/ListSystemVersions.html#Odb.Paginator.ListSystemVersions.paginate)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_odb/paginators/#listsystemversionspaginator)
        """
