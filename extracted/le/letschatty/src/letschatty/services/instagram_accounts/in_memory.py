"""In-memory `InstagramAccountRepository` for tests. Same contract as the Mongo one (the contract suite runs both),
including `uniq_live_ig_id` and the conditional token write."""
from datetime import datetime
from typing import Dict, List, Optional

from ...models.instagram import (
    InstagramAccount,
    InstagramAccountStatus,
    InstagramAccountTaken,
    InstagramLoginMethod,
    StatusChange,
)
from ...models.utils.types.identifier import StrObjectId
from ...models.whatsapp.time import utc_now


class InMemoryInstagramAccountRepository:
    def __init__(self) -> None:
        self.accounts: Dict[str, InstagramAccount] = {}

    def _copy(self, account: Optional[InstagramAccount]) -> Optional[InstagramAccount]:
        return account.model_copy(deep=True) if account else None

    def _live_holder(self, ig_id: str, other_than: Optional[str] = None) -> Optional[InstagramAccount]:
        for account in self.accounts.values():
            if account.ig_id == ig_id and account.live and account.id != other_than:
                return account
        return None

    def _write(self, account_id: StrObjectId, **fields) -> Optional[InstagramAccount]:
        current = self.accounts.get(str(account_id))
        if current is None:
            return None
        # Validated like a document read back (a token `str` becomes `SecretStr`, an enum value its member).
        updated = InstagramAccount(**{**current.model_dump(by_alias=True), **fields, "updated_at": utc_now()})
        self.accounts[updated.id] = updated
        return self._copy(updated)

    async def get(self, account_id: StrObjectId) -> Optional[InstagramAccount]:
        return self._copy(self.accounts.get(str(account_id)))

    async def live_by_ig_id(self, ig_id: str) -> Optional[InstagramAccount]:
        return self._copy(self._live_holder(ig_id))

    async def list_by_company(self, company_id: StrObjectId) -> List[InstagramAccount]:
        found = [a for a in self.accounts.values() if a.company_id == company_id]
        return [a.model_copy(deep=True) for a in sorted(found, key=lambda a: a.created_at)]

    async def list_due_for_renewal(self, now: datetime) -> List[InstagramAccount]:
        return [a.model_copy(deep=True) for a in self.accounts.values() if a.needs_renewal(now)]

    async def insert(self, account: InstagramAccount) -> None:
        if account.live and self._live_holder(account.ig_id) is not None:
            raise InstagramAccountTaken(company_id=str(account.company_id), details=f"ig_id {account.ig_id}")
        self.accounts[account.id] = account.model_copy(deep=True)

    async def rename(self, account_id: StrObjectId, name: str) -> Optional[InstagramAccount]:
        return self._write(account_id, name=name)

    async def set_status(self, account_id: StrObjectId, status: InstagramAccountStatus) -> Optional[InstagramAccount]:
        current = self.accounts.get(str(account_id))
        if current is None:
            return None
        return self._apply(current, InstagramAccount.status_change(status, utc_now()))

    async def disconnect_if_version(self, account_id: StrObjectId, expected_token_version: int) -> Optional[InstagramAccount]:
        current = self.accounts.get(str(account_id))
        if current is None:
            return None
        return self._apply(current, InstagramAccount.disconnection_unless_reconnected(expected_token_version, utc_now()))

    def _apply(self, current: InstagramAccount, change: StatusChange) -> Optional[InstagramAccount]:
        if not change.applies_to(current):
            return None
        return self._write(current.id, **change.fields)

    async def set_token(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        expected_version: int,
    ) -> Optional[InstagramAccount]:
        current = self.accounts.get(str(account_id))
        if current is None or current.token_version != expected_version:
            return None
        return self._write(account_id, token=token, token_expires_at=expires_at, token_version=expected_version + 1)

    async def reconnect(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        login_method: InstagramLoginMethod,
        username: Optional[str] = None,
        profile_picture_url: Optional[str] = None,
    ) -> Optional[InstagramAccount]:
        current = self.accounts.get(str(account_id))
        if current is None:
            return None
        if self._live_holder(current.ig_id, other_than=current.id) is not None:
            raise InstagramAccountTaken(details=f"account {account_id}")
        fields = InstagramAccount.reconnection(token, expires_at, login_method, username, profile_picture_url)
        return self._write(account_id, **fields, token_version=current.token_version + 1)
