import asyncio
from collections.abc import Callable


async def run_blocking_operation[OperationResult](
    *,
    operation: Callable[[], OperationResult],
) -> OperationResult:
    return await asyncio.get_running_loop().run_in_executor(None, operation)
