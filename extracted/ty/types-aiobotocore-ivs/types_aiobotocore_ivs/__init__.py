"""
Main interface for ivs service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_ivs/)

Copyright 2027 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_ivs import (
        Client,
        IVSClient,
        ListAdConfigurationsPaginator,
        ListChannelsPaginator,
        ListFailoverSlateConfigurationsPaginator,
        ListPlaybackKeyPairsPaginator,
        ListRecordingConfigurationsPaginator,
        ListStreamKeysPaginator,
        ListStreamsPaginator,
    )

    session = get_session()
    async with session.create_client("ivs") as client:
        client: IVSClient
        ...


    list_ad_configurations_paginator: ListAdConfigurationsPaginator = client.get_paginator("list_ad_configurations")
    list_channels_paginator: ListChannelsPaginator = client.get_paginator("list_channels")
    list_failover_slate_configurations_paginator: ListFailoverSlateConfigurationsPaginator = client.get_paginator("list_failover_slate_configurations")
    list_playback_key_pairs_paginator: ListPlaybackKeyPairsPaginator = client.get_paginator("list_playback_key_pairs")
    list_recording_configurations_paginator: ListRecordingConfigurationsPaginator = client.get_paginator("list_recording_configurations")
    list_stream_keys_paginator: ListStreamKeysPaginator = client.get_paginator("list_stream_keys")
    list_streams_paginator: ListStreamsPaginator = client.get_paginator("list_streams")
    ```
"""

from .client import IVSClient
from .paginator import (
    ListAdConfigurationsPaginator,
    ListChannelsPaginator,
    ListFailoverSlateConfigurationsPaginator,
    ListPlaybackKeyPairsPaginator,
    ListRecordingConfigurationsPaginator,
    ListStreamKeysPaginator,
    ListStreamsPaginator,
)

Client = IVSClient


__all__ = (
    "Client",
    "IVSClient",
    "ListAdConfigurationsPaginator",
    "ListChannelsPaginator",
    "ListFailoverSlateConfigurationsPaginator",
    "ListPlaybackKeyPairsPaginator",
    "ListRecordingConfigurationsPaginator",
    "ListStreamKeysPaginator",
    "ListStreamsPaginator",
)
