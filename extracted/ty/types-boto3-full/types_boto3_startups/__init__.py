"""
Main interface for startups service.

[Documentation](https://youtype.github.io/types_boto3_docs/types_boto3_startups/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from boto3.session import Session
    from types_boto3_startups import (
        Client,
        StartupsClient,
    )

    session = Session()
    client: StartupsClient = session.client("startups")
    ```
"""

from .client import StartupsClient

Client = StartupsClient


__all__ = ("Client", "StartupsClient")
