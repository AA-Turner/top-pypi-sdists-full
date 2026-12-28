"""
Main interface for sagemaker-gateway-runtime service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_sagemaker_gateway_runtime/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_sagemaker_gateway_runtime import (
        Client,
        SageMakerGatewayRuntimeClient,
    )

    session = get_session()
    async with session.create_client("sagemaker-gateway-runtime") as client:
        client: SageMakerGatewayRuntimeClient
        ...

    ```
"""

from .client import SageMakerGatewayRuntimeClient

Client = SageMakerGatewayRuntimeClient


__all__ = ("Client", "SageMakerGatewayRuntimeClient")
