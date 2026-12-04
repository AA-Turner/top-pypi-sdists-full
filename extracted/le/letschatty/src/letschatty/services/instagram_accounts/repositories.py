"""Port of the Instagram account aggregate (Instagram TDD D2, §5).

The ONE write path of `instagram_accounts`: use cases depend on this protocol, production wires
`CachedInstagramAccountRepository(MongoInstagramAccountRepository(db), cache)`, tests wire
`InMemoryInstagramAccountRepository`. Both run the same contract suite.

Every write returns the account as it was left, or None when nothing was written (unknown id, or a conditional
write that lost): the caller never has to read again to know what happened, and the cache knows which keys to drop.
"""
from datetime import datetime
from typing import List, Optional, Protocol

from ...models.instagram import InstagramAccount, InstagramAccountStatus, InstagramLoginMethod
from ...models.utils.types.identifier import StrObjectId


class InstagramAccountRepository(Protocol):
    async def get(self, account_id: StrObjectId) -> Optional[InstagramAccount]: ...

    async def live_by_ig_id(self, ig_id: str) -> Optional[InstagramAccount]:
        """The live account (pending or connected) of that `ig_id`, in any company. What a webhook routes by."""
        ...

    async def list_by_company(self, company_id: StrObjectId) -> List[InstagramAccount]: ...

    async def list_due_for_renewal(self, now: datetime) -> List[InstagramAccount]:
        """Connected Instagram Login accounts whose token `needs_renewal(now)`. Never a Unified Login one."""
        ...

    async def insert(self, account: InstagramAccount) -> None:
        """Raises `InstagramAccountTaken` when its `ig_id` is already live (`uniq_live_ig_id`)."""
        ...

    async def rename(self, account_id: StrObjectId, name: str) -> Optional[InstagramAccount]: ...

    async def set_status(self, account_id: StrObjectId, status: InstagramAccountStatus) -> Optional[InstagramAccount]:
        """`connected` stamps `connected_at`; `disconnected` also frees the `ig_id` (`live=False`) and stamps
        `disconnected_at`. A disconnected account is never set back to another status here: that is `reconnect`."""
        ...

    async def disconnect_if_version(self, account_id: StrObjectId, expected_token_version: int) -> Optional[InstagramAccount]:
        """Disconnects (`disconnected`, `live=False`) only if the token is still at `expected_token_version`
        (`InstagramAccount.disconnection_unless_reconnected`). None = not written: unknown id, or reconnected
        meanwhile."""
        ...

    async def set_token(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        expected_version: int,
    ) -> Optional[InstagramAccount]:
        """A renewed token, only if the token is still at `expected_version` (CB-IG-37: a reconnection meanwhile
        wins). Bumps `token_version`. None = not written."""
        ...

    async def reconnect(
        self,
        account_id: StrObjectId,
        token: str,
        expires_at: Optional[datetime],
        login_method: InstagramLoginMethod,
        username: Optional[str] = None,
        profile_picture_url: Optional[str] = None,
    ) -> Optional[InstagramAccount]:
        """The same account connected again (maybe with the other login method, CB-IG-55): new token and method,
        `token_version` bumped, live again and `pending` until the subscription finishes. Raises
        `InstagramAccountTaken` if its `ig_id` is live in another account meanwhile."""
        ...
