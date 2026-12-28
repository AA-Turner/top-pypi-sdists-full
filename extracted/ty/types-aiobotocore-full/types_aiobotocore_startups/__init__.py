"""
Main interface for startups service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_startups/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_startups import (
        Client,
        StartupsClient,
    )

    session = get_session()
    async with session.create_client("startups") as client:
        client: StartupsClient
        ...

    ```
"""

from .client import StartupsClient

Client = StartupsClient


__all__ = ("Client", "StartupsClient")
