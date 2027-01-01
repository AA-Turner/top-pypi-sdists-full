import asyncio

# asyncio.TimeoutError is its own class on Python 3.10 and an alias of the
# builtin from 3.11. Drivers running in threads raise the builtin one.
TIMEOUT_ERRORS = (TimeoutError, asyncio.TimeoutError)
