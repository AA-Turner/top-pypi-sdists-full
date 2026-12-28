"""
Main interface for sagemaker-inference-router-runtime service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_sagemaker_inference_router_runtime/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_sagemaker_inference_router_runtime import (
        Client,
        SageMakerInferenceRouterRuntimeClient,
    )

    session = get_session()
    async with session.create_client("sagemaker-inference-router-runtime") as client:
        client: SageMakerInferenceRouterRuntimeClient
        ...

    ```
"""

from .client import SageMakerInferenceRouterRuntimeClient

Client = SageMakerInferenceRouterRuntimeClient


__all__ = ("Client", "SageMakerInferenceRouterRuntimeClient")
