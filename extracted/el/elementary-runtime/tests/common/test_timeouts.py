import asyncio

import pytest

from elementary_runtime.common.timeouts import TIMEOUT_ERRORS


async def test_wait_for_timeout_is_caught() -> None:
    with pytest.raises(TIMEOUT_ERRORS):
        await asyncio.wait_for(asyncio.Event().wait(), timeout=0.01)


def test_builtin_timeout_is_caught() -> None:
    with pytest.raises(TIMEOUT_ERRORS):
        raise TimeoutError("timed out")
