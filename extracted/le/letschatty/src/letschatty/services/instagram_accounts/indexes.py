"""Indexes of Instagram DMs (Instagram TDD §4.1). Single source of truth: api-chatty's index migration creates exactly
these (`manage_indexes.py create`, before the deploy), and the integration tests create them on a throwaway database.

The unique ones ARE the guarantees: one live account per `ig_id`; one person per (company, account, IGSID).
The two Instagram singleton sources are in `whatsapp_accounts/indexes.py` (`SINGLETON_SOURCE_TYPES`), with the
other per-account singletons.
"""
from typing import Dict, List

from pymongo import ASCENDING, IndexModel

from .mongo_repositories import INSTAGRAM_ACCOUNTS

CLIENTS = "clients"

INSTAGRAM_INDEXES: Dict[str, List[IndexModel]] = {
    INSTAGRAM_ACCOUNTS: [
        IndexModel([("company_id", ASCENDING)], name="idx_company"),
        IndexModel(
            [("ig_id", ASCENDING)],
            name="uniq_live_ig_id",
            unique=True,
            partialFilterExpression={"live": True},
        ),
        IndexModel(
            [("status", ASCENDING), ("token_expires_at", ASCENDING)],
            name="idx_renewal",
            partialFilterExpression={"login_method": "instagram_login"},
        ),
    ],
    CLIENTS: [
        # Like `uniq_company_bsuids`: partial, so the WhatsApp contacts (no `instagram`) are not in it.
        IndexModel(
            [("company_id", ASCENDING), ("instagram.account_id", ASCENDING), ("instagram.igsid", ASCENDING)],
            name="uniq_company_ig_account_igsid",
            unique=True,
            partialFilterExpression={"instagram.igsid": {"$gt": ""}},
        ),
    ],
}
