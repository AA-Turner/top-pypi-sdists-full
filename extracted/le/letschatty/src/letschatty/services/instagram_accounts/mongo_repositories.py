"""Motor implementation of `InstagramAccountRepository`.

One live account per `ig_id` is enforced by the database (`uniq_live_ig_id`, `indexes.py`), never by a
read-then-write check. Token writes are conditional on `token_version`.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from ...models.instagram import (
    InstagramAccount,
    InstagramAccountStatus,
    InstagramAccountTaken,
    InstagramLoginMethod,
    RENEWAL_WINDOW,
    StatusChange,
)
from ...models.utils.types.identifier import StrObjectId
from ...models.whatsapp.time import utc_now

INSTAGRAM_ACCOUNTS = "instagram_accounts"


class MongoInstagramAccountRepository:
    def __init__(self, db: AsyncIOMotorDatabase):
        self.collection = db[INSTAGRAM_ACCOUNTS]

    @staticmethod
    def _account(document: Optional[Dict[str, Any]]) -> Optional[InstagramAccount]:
        return InstagramAccount.from_document(document) if document else None

    async def get(self, account_id: StrObjectId) -> Optional[InstagramAccount]:
        return self._account(await self.collection.find_one({"_id": ObjectId(account_id)}))

    async def live_by_ig_id(self, ig_id: str) -> Optional[InstagramAccount]:
        return self._account(await self.collection.find_one({"ig_id": ig_id, "live": True}))

    async def list_by_company(self, company_id: StrObjectId) -> List[InstagramAccount]:
        documents = await self.collection.find({"company_id": company_id}).sort("created_at", 1).to_list(None)
        return [InstagramAccount.from_document(d) for d in documents]

    async def list_due_for_renewal(self, now: datetime) -> List[InstagramAccount]:
        # The query is the `idx_renewal` index (partial on login_method); `needs_renewal` is the rule.
        documents = await self.collection.find({
            "login_method": InstagramLoginMethod.INSTAGRAM_LOGIN.value,
            "status": InstagramAccountStatus.CONNECTED.value,
            "$or": [{"token_expires_at": None}, {"token_expires_at": {"$lt": now + RENEWAL_WINDOW}}],
        }).to_list(None)
        accounts = [InstagramAccount.from_document(d) for d in documents]
        return [a for a in accounts if a.needs_renewal(now)]

    async def insert(self, account: InstagramAccount) -> None:
        document = account.to_document()
        document["_id"] = ObjectId(account.id)
        try:
            await self.collection.insert_one(document)
        except DuplicateKeyError as e:
            raise InstagramAccountTaken(company_id=str(account.company_id), details=f"ig_id {account.ig_id}") from e

    async def _update(self, query: Dict[str, Any], update: Dict[str, Any]) -> Optional[InstagramAccount]:
        document = await self.collection.find_one_and_update(query, update, return_document=ReturnDocument.AFTER)
        return self._account(document)

    async def rename(self, account_id: StrObjectId, name: str) -> Optional[InstagramAccount]:
        return await self._update({"_id": ObjectId(account_id)}, {"$set": {"name": name, "updated_at": utc_now()}})

    async def set_status(self, account_id: StrObjectId, status: InstagramAccountStatus) -> Optional[InstagramAccount]:
        now = utc_now()
        return await self._apply(account_id, InstagramAccount.status_change(status, now), now)

    async def disconnect_if_version(self, account_id: StrObjectId, expected_token_version: int) -> Optional[InstagramAccount]:
        now = utc_now()
        return await self._apply(account_id, InstagramAccount.disconnection_unless_reconnected(expected_token_version, now), now)

    async def _apply(self, account_id: StrObjectId, change: StatusChange, now: datetime) -> Optional[InstagramAccount]:
        query: Dict[str, Any] = {"_id": ObjectId(account_id), **change.conditions()}
        return await self._update(query, {"$set": {**change.fields, "updated_at": now}})

    async def set_token(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        expected_version: int,
    ) -> Optional[InstagramAccount]:
        return await self._update(
            {"_id": ObjectId(account_id), "token_version": expected_version},
            {"$set": {"token": token, "token_expires_at": expires_at, "updated_at": utc_now()},
             "$inc": {"token_version": 1}},
        )

    async def reconnect(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        login_method: InstagramLoginMethod,
        username: Optional[str] = None,
        profile_picture_url: Optional[str] = None,
    ) -> Optional[InstagramAccount]:
        fields = InstagramAccount.reconnection(token, expires_at, login_method, username, profile_picture_url)
        try:
            return await self._update(
                {"_id": ObjectId(account_id)},
                {"$set": {**fields, "updated_at": utc_now()}, "$inc": {"token_version": 1}},
            )
        except DuplicateKeyError as e:
            raise InstagramAccountTaken(details=f"account {account_id}") from e
