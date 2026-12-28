"""
Type annotations for wellarchitected service client waiters.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/waiters/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session

    from types_aiobotocore_wellarchitected.client import WellArchitectedClient
    from types_aiobotocore_wellarchitected.waiter import (
        AgentOrganizationalReportCompletedWaiter,
    )

    session = get_session()
    async with session.create_client("wellarchitected") as client:
        client: WellArchitectedClient

        agent_organizational_report_completed_waiter: AgentOrganizationalReportCompletedWaiter = client.get_waiter("agent_organizational_report_completed")
    ```
"""

from __future__ import annotations

import sys

from aiobotocore.waiter import AIOWaiter

from .type_defs import GetAgentOrganizationalReportRequestWaitTypeDef

if sys.version_info >= (3, 12):
    from typing import Unpack
else:
    from typing_extensions import Unpack


__all__ = ("AgentOrganizationalReportCompletedWaiter",)


class AgentOrganizationalReportCompletedWaiter(AIOWaiter):
    """
    [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/waiter/AgentOrganizationalReportCompleted.html#WellArchitected.Waiter.AgentOrganizationalReportCompleted)
    [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/waiters/#agentorganizationalreportcompletedwaiter)
    """

    async def wait(  # type: ignore[override]
        self, **kwargs: Unpack[GetAgentOrganizationalReportRequestWaitTypeDef]
    ) -> None:
        """
        [Show boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/wellarchitected/waiter/AgentOrganizationalReportCompleted.html#WellArchitected.Waiter.AgentOrganizationalReportCompleted.wait)
        [Show types-aiobotocore-full documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_wellarchitected/waiters/#agentorganizationalreportcompletedwaiter)
        """
