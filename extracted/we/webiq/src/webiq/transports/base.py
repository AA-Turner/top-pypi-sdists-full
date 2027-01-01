"""Base transport interfaces."""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

#: Default request timeout in seconds.
DEFAULT_TIMEOUT: float = 10.0


class BaseTransport(ABC):
    """Base class for synchronous transports."""

    @abstractmethod
    def request(
        self,
        *,
        method: str,
        path: str,
        json: Optional[Dict[str, Any]],
        timeout: Optional[float] = None,
    ) -> Any:
        """Make a synchronous API request.

        Args:
            method: HTTP method (e.g. "POST").
            path: Request path (e.g. "/search/web").
            json: JSON body payload.
            timeout: Per-request timeout in seconds.  When *None* the
                transport's default timeout is used.
        """
        ...


class BaseAsyncTransport(ABC):
    """Base class for asynchronous transports."""

    @abstractmethod
    async def request(
        self,
        *,
        method: str,
        path: str,
        json: Optional[Dict[str, Any]],
        timeout: Optional[float] = None,
    ) -> Any:
        """Make an asynchronous API request.

        Args:
            method: HTTP method (e.g. "POST").
            path: Request path (e.g. "/search/web").
            json: JSON body payload.
            timeout: Per-request timeout in seconds.  When *None* the
                transport's default timeout is used.
        """
        ...
