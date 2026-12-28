"""
Main interface for payments service.

[Documentation](https://youtype.github.io/types_aiobotocore_docs/types_aiobotocore_payments/)

Copyright 2026 Vlad Emelianov

Usage::

    ```python
    from aiobotocore.session import get_session
    from types_aiobotocore_payments import (
        Client,
        GetAccountBalancePaginator,
        ListFinancialRecordsPaginator,
        ListPaymentInstrumentsPaginator,
        PaymentsClient,
    )

    session = get_session()
    async with session.create_client("payments") as client:
        client: PaymentsClient
        ...


    get_account_balance_paginator: GetAccountBalancePaginator = client.get_paginator("get_account_balance")
    list_financial_records_paginator: ListFinancialRecordsPaginator = client.get_paginator("list_financial_records")
    list_payment_instruments_paginator: ListPaymentInstrumentsPaginator = client.get_paginator("list_payment_instruments")
    ```
"""

from .client import PaymentsClient
from .paginator import (
    GetAccountBalancePaginator,
    ListFinancialRecordsPaginator,
    ListPaymentInstrumentsPaginator,
)

Client = PaymentsClient


__all__ = (
    "Client",
    "GetAccountBalancePaginator",
    "ListFinancialRecordsPaginator",
    "ListPaymentInstrumentsPaginator",
    "PaymentsClient",
)
