"""
Type annotations for mediaconnect service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_mediaconnect.client import MediaConnectClient
    from types_aiobotocore_mediaconnect.waiter import (
        DestinationEndpointConnectedWaiter,
        DestinationEndpointDeregisteredWaiter,
        DestinationEndpointDisconnectedWaiter,
        DestinationEndpointRegisteredWaiter,
        FlowActiveWaiter,
        FlowDeletedWaiter,
        FlowStandbyWaiter,
        InputActiveWaiter,
        InputDeletedWaiter,
        InputStandbyWaiter,
        OutputActiveWaiter,
        OutputDeletedWaiter,
        OutputRoutedWaiter,
        OutputStandbyWaiter,
        OutputUnroutedWaiter,
        SourceEndpointConnectedWaiter,
        SourceEndpointConnectingWaiter,
        SourceEndpointDeregisteredWaiter,
        SourceEndpointDisconnectedWaiter,
        SourceEndpointDisconnectingWaiter,
        SourceEndpointRegisteredWaiter,
    )

    session = get_session()
    async with session.create_client("mediaconnect") as client:
        client: MediaConnectClient

        destination_endpoint_connected_waiter: DestinationEndpointConnectedWaiter = client.get_waiter("destination_endpoint_connected")
        destination_endpoint_deregistered_waiter: DestinationEndpointDeregisteredWaiter = client.get_waiter("destination_endpoint_deregistered")
        destination_endpoint_disconnected_waiter: DestinationEndpointDisconnectedWaiter = client.get_waiter("destination_endpoint_disconnected")
        destination_endpoint_registered_waiter: DestinationEndpointRegisteredWaiter = client.get_waiter("destination_endpoint_registered")
        flow_active_waiter: FlowActiveWaiter = client.get_waiter("flow_active")
        flow_deleted_waiter: FlowDeletedWaiter = client.get_waiter("flow_deleted")
        flow_standby_waiter: FlowStandbyWaiter = client.get_waiter("flow_standby")
        input_active_waiter: InputActiveWaiter = client.get_waiter("input_active")
        input_deleted_waiter: InputDeletedWaiter = client.get_waiter("input_deleted")
        input_standby_waiter: InputStandbyWaiter = client.get_waiter("input_standby")
        output_active_waiter: OutputActiveWaiter = client.get_waiter("output_active")
        output_deleted_waiter: OutputDeletedWaiter = client.get_waiter("output_deleted")
        output_routed_waiter: OutputRoutedWaiter = client.get_waiter("output_routed")
        output_standby_waiter: OutputStandbyWaiter = client.get_waiter("output_standby")
        output_unrouted_waiter: OutputUnroutedWaiter = client.get_waiter("output_unrouted")
        source_endpoint_connected_waiter: SourceEndpointConnectedWaiter = client.get_waiter("source_endpoint_connected")
        source_endpoint_connecting_waiter: SourceEndpointConnectingWaiter = client.get_waiter("source_endpoint_connecting")
        source_endpoint_deregistered_waiter: SourceEndpointDeregisteredWaiter = client.get_waiter("source_endpoint_deregistered")
        source_endpoint_disconnected_waiter: SourceEndpointDisconnectedWaiter = client.get_waiter("source_endpoint_disconnected")
        source_endpoint_disconnecting_waiter: SourceEndpointDisconnectingWaiter = client.get_waiter("source_endpoint_disconnecting")
        source_endpoint_registered_waiter: SourceEndpointRegisteredWaiter = client.get_waiter("source_endpoint_registered")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import (
    DescribeFlowRequestWaitExtraExtraTypeDef,
    DescribeFlowRequestWaitExtraTypeDef,
    DescribeFlowRequestWaitTypeDef,
    GetDestinationEndpointRequestWaitExtraExtraExtraTypeDef,
    GetDestinationEndpointRequestWaitExtraExtraTypeDef,
    GetDestinationEndpointRequestWaitExtraTypeDef,
    GetDestinationEndpointRequestWaitTypeDef,
    GetRouterInputRequestWaitExtraExtraTypeDef,
    GetRouterInputRequestWaitExtraTypeDef,
    GetRouterInputRequestWaitTypeDef,
    GetRouterOutputRequestWaitExtraExtraExtraExtraTypeDef,
    GetRouterOutputRequestWaitExtraExtraExtraTypeDef,
    GetRouterOutputRequestWaitExtraExtraTypeDef,
    GetRouterOutputRequestWaitExtraTypeDef,
    GetRouterOutputRequestWaitTypeDef,
    GetSourceEndpointRequestWaitExtraExtraExtraExtraExtraTypeDef,
    GetSourceEndpointRequestWaitExtraExtraExtraExtraTypeDef,
    GetSourceEndpointRequestWaitExtraExtraExtraTypeDef,
    GetSourceEndpointRequestWaitExtraExtraTypeDef,
    GetSourceEndpointRequestWaitExtraTypeDef,
    GetSourceEndpointRequestWaitTypeDef,
)

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = (
    "DestinationEndpointConnectedWaiter",
    "DestinationEndpointDeregisteredWaiter",
    "DestinationEndpointDisconnectedWaiter",
    "DestinationEndpointRegisteredWaiter",
    "FlowActiveWaiter",
    "FlowDeletedWaiter",
    "FlowStandbyWaiter",
    "InputActiveWaiter",
    "InputDeletedWaiter",
    "InputStandbyWaiter",
    "OutputActiveWaiter",
    "OutputDeletedWaiter",
    "OutputRoutedWaiter",
    "OutputStandbyWaiter",
    "OutputUnroutedWaiter",
    "SourceEndpointConnectedWaiter",
    "SourceEndpointConnectingWaiter",
    "SourceEndpointDeregisteredWaiter",
    "SourceEndpointDisconnectedWaiter",
    "SourceEndpointDisconnectingWaiter",
    "SourceEndpointRegisteredWaiter",
)


class DestinationEndpointConnectedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointConnected.html#MediaConnect.Waiter.DestinationEndpointConnected)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointconnectedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetDestinationEndpointRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointConnected.html#MediaConnect.Waiter.DestinationEndpointConnected.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointconnectedwaiter)
        """


class DestinationEndpointDeregisteredWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointDeregistered.html#MediaConnect.Waiter.DestinationEndpointDeregistered)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointderegisteredwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetDestinationEndpointRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointDeregistered.html#MediaConnect.Waiter.DestinationEndpointDeregistered.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointderegisteredwaiter)
        """


class DestinationEndpointDisconnectedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointDisconnected.html#MediaConnect.Waiter.DestinationEndpointDisconnected)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointdisconnectedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetDestinationEndpointRequestWaitExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointDisconnected.html#MediaConnect.Waiter.DestinationEndpointDisconnected.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointdisconnectedwaiter)
        """


class DestinationEndpointRegisteredWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointRegistered.html#MediaConnect.Waiter.DestinationEndpointRegistered)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointregisteredwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetDestinationEndpointRequestWaitExtraExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/DestinationEndpointRegistered.html#MediaConnect.Waiter.DestinationEndpointRegistered.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#destinationendpointregisteredwaiter)
        """


class FlowActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/FlowActive.html#MediaConnect.Waiter.FlowActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#flowactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeFlowRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/FlowActive.html#MediaConnect.Waiter.FlowActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#flowactivewaiter)
        """


class FlowDeletedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/FlowDeleted.html#MediaConnect.Waiter.FlowDeleted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#flowdeletedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeFlowRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/FlowDeleted.html#MediaConnect.Waiter.FlowDeleted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#flowdeletedwaiter)
        """


class FlowStandbyWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/FlowStandby.html#MediaConnect.Waiter.FlowStandby)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#flowstandbywaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[DescribeFlowRequestWaitExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/FlowStandby.html#MediaConnect.Waiter.FlowStandby.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#flowstandbywaiter)
        """


class InputActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/InputActive.html#MediaConnect.Waiter.InputActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#inputactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterInputRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/InputActive.html#MediaConnect.Waiter.InputActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#inputactivewaiter)
        """


class InputDeletedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/InputDeleted.html#MediaConnect.Waiter.InputDeleted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#inputdeletedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterInputRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/InputDeleted.html#MediaConnect.Waiter.InputDeleted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#inputdeletedwaiter)
        """


class InputStandbyWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/InputStandby.html#MediaConnect.Waiter.InputStandby)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#inputstandbywaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterInputRequestWaitExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/InputStandby.html#MediaConnect.Waiter.InputStandby.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#inputstandbywaiter)
        """


class OutputActiveWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputActive.html#MediaConnect.Waiter.OutputActive)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputactivewaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterOutputRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputActive.html#MediaConnect.Waiter.OutputActive.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputactivewaiter)
        """


class OutputDeletedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputDeleted.html#MediaConnect.Waiter.OutputDeleted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputdeletedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterOutputRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputDeleted.html#MediaConnect.Waiter.OutputDeleted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputdeletedwaiter)
        """


class OutputRoutedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputRouted.html#MediaConnect.Waiter.OutputRouted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputroutedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterOutputRequestWaitExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputRouted.html#MediaConnect.Waiter.OutputRouted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputroutedwaiter)
        """


class OutputStandbyWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputStandby.html#MediaConnect.Waiter.OutputStandby)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputstandbywaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterOutputRequestWaitExtraExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputStandby.html#MediaConnect.Waiter.OutputStandby.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputstandbywaiter)
        """


class OutputUnroutedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputUnrouted.html#MediaConnect.Waiter.OutputUnrouted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputunroutedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetRouterOutputRequestWaitExtraExtraExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/OutputUnrouted.html#MediaConnect.Waiter.OutputUnrouted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#outputunroutedwaiter)
        """


class SourceEndpointConnectedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointConnected.html#MediaConnect.Waiter.SourceEndpointConnected)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointconnectedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSourceEndpointRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointConnected.html#MediaConnect.Waiter.SourceEndpointConnected.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointconnectedwaiter)
        """


class SourceEndpointConnectingWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointConnecting.html#MediaConnect.Waiter.SourceEndpointConnecting)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointconnectingwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSourceEndpointRequestWaitExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointConnecting.html#MediaConnect.Waiter.SourceEndpointConnecting.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointconnectingwaiter)
        """


class SourceEndpointDeregisteredWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointDeregistered.html#MediaConnect.Waiter.SourceEndpointDeregistered)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointderegisteredwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSourceEndpointRequestWaitExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointDeregistered.html#MediaConnect.Waiter.SourceEndpointDeregistered.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointderegisteredwaiter)
        """


class SourceEndpointDisconnectedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointDisconnected.html#MediaConnect.Waiter.SourceEndpointDisconnected)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointdisconnectedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSourceEndpointRequestWaitExtraExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointDisconnected.html#MediaConnect.Waiter.SourceEndpointDisconnected.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointdisconnectedwaiter)
        """


class SourceEndpointDisconnectingWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointDisconnecting.html#MediaConnect.Waiter.SourceEndpointDisconnecting)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointdisconnectingwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSourceEndpointRequestWaitExtraExtraExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointDisconnecting.html#MediaConnect.Waiter.SourceEndpointDisconnecting.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointdisconnectingwaiter)
        """


class SourceEndpointRegisteredWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointRegistered.html#MediaConnect.Waiter.SourceEndpointRegistered)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointregisteredwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetSourceEndpointRequestWaitExtraExtraExtraExtraExtraTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/mediaconnect/waiter/SourceEndpointRegistered.html#MediaConnect.Waiter.SourceEndpointRegistered.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_mediaconnect/waiters/#sourceendpointregisteredwaiter)
        """
