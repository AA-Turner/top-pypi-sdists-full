"""Redis cache-aside over `InstagramAccountRepository` (Instagram TDD §4.2, decorator, ADR-001).

Every Instagram webhook routes by `live_by_ig_id`, and every send reads the account: both are cached, with the
same 10-minute expiry and the same rules as the WhatsApp accounts (`whatsapp_accounts/cached_repositories.py`):

- Only what exists is cached: an unknown `ig_id` always goes to MongoDB.
- Every write deletes the keys AFTER writing, even when it raised (it may have landed): the account's
  (`instagram_accounts:item:<id>`) and its route (`instagram_accounts:live:<ig_id>`). So after a 190 the account
  stops routing at once, and the sender never uses the old token (`set_token`, `set_status`, `reconnect`).
- A cache error never fails the caller: reads go to MongoDB, a failed delete is logged and expires with its TTL.

The cached value holds the token (as the account document does); nothing logs it.
"""
import json
import logging
from datetime import datetime
from typing import List, Optional

from ...models.cache.cache_protocol import CacheProtocol
from ...models.instagram import InstagramAccount, InstagramAccountStatus, InstagramLoginMethod
from ...models.utils.types.identifier import StrObjectId
from ..whatsapp_accounts.cached_repositories import ACCOUNT_TTL_SECONDS, _parsed, _write, invalidate
from .repositories import InstagramAccountRepository

logger = logging.getLogger(__name__)


def instagram_account_cache_key(account_id: StrObjectId) -> str:
    return f"instagram_accounts:item:{account_id}"


def instagram_route_cache_key(ig_id: str) -> str:
    return f"instagram_accounts:live:{ig_id}"


def _to_json(account: InstagramAccount) -> str:
    document = account.model_dump(mode="json", by_alias=True, exclude={"token"})
    document["token"] = account.token.get_secret_value()
    return json.dumps(document)


def _from_json(value: str) -> InstagramAccount:
    return InstagramAccount.from_document(json.loads(value))


class CachedInstagramAccountRepository:
    """`InstagramAccountRepository` that caches `get` and `live_by_ig_id` and deletes both keys on every write."""

    def __init__(self, inner: InstagramAccountRepository, cache: CacheProtocol):
        self.inner = inner
        self.cache = cache

    async def get(self, account_id: StrObjectId) -> Optional[InstagramAccount]:
        key = instagram_account_cache_key(account_id)
        cached = await _parsed(self.cache, key, _from_json)
        if cached is not None:
            return cached
        account = await self.inner.get(account_id)
        if account is not None:
            await _write(self.cache, key, _to_json(account))
        return account

    async def live_by_ig_id(self, ig_id: str) -> Optional[InstagramAccount]:
        key = instagram_route_cache_key(ig_id)
        cached = await _parsed(self.cache, key, _from_json)
        if cached is not None and cached.live:
            return cached
        account = await self.inner.live_by_ig_id(ig_id)
        if account is not None:
            await _write(self.cache, key, _to_json(account))
        return account

    async def list_by_company(self, company_id: StrObjectId) -> List[InstagramAccount]:
        return await self.inner.list_by_company(company_id)

    async def list_due_for_renewal(self, now: datetime) -> List[InstagramAccount]:
        return await self.inner.list_due_for_renewal(now)

    async def _forget(self, account_id: StrObjectId, account: Optional[InstagramAccount]) -> None:
        """Both keys of the account. Without the account after the write (nothing written, or the write raised),
        its `ig_id` is read from MongoDB to drop the route too."""
        await invalidate(self.cache, instagram_account_cache_key(account_id))
        if account is None:
            try:
                account = await self.inner.get(account_id)
            except Exception as e:  # noqa: BLE001
                logger.error("Could not read Instagram account %s to invalidate its route: it expires in %ss (%s)",
                             account_id, ACCOUNT_TTL_SECONDS, e)
                return
        if account is not None:
            await invalidate(self.cache, instagram_route_cache_key(account.ig_id))

    async def insert(self, account: InstagramAccount) -> None:
        try:
            await self.inner.insert(account)
        finally:
            await invalidate(self.cache, instagram_account_cache_key(account.id))
            await invalidate(self.cache, instagram_route_cache_key(account.ig_id))

    async def rename(self, account_id: StrObjectId, name: str) -> Optional[InstagramAccount]:
        account = None
        try:
            account = await self.inner.rename(account_id, name)
            return account
        finally:
            await self._forget(account_id, account)

    async def set_status(self, account_id: StrObjectId, status: InstagramAccountStatus) -> Optional[InstagramAccount]:
        account = None
        try:
            account = await self.inner.set_status(account_id, status)
            return account
        finally:
            await self._forget(account_id, account)

    async def disconnect_if_version(self, account_id: StrObjectId, expected_token_version: int) -> Optional[InstagramAccount]:
        account = None
        try:
            account = await self.inner.disconnect_if_version(account_id, expected_token_version)
            return account
        finally:
            await self._forget(account_id, account)

    async def set_token(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        expected_version: int,
    ) -> Optional[InstagramAccount]:
        account = None
        try:
            account = await self.inner.set_token(account_id, token, expires_at, expected_version)
            return account
        finally:
            await self._forget(account_id, account)

    async def reconnect(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        login_method: InstagramLoginMethod,
        username: Optional[str] = None,
        profile_picture_url: Optional[str] = None,
    ) -> Optional[InstagramAccount]:
        account = None
        try:
            account = await self.inner.reconnect(
                account_id, token, expires_at, login_method, username=username, profile_picture_url=profile_picture_url
            )
            return account
        finally:
            await self._forget(account_id, account)
