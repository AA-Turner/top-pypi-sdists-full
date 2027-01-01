"""
Shared utilities for Cekura SDK tracers.
"""

import asyncio
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger("cekura")

# API defaults
API_TIMEOUT = 30
API_MAX_RETRIES = 2

# Close idle OTLP gRPC connections before network middleboxes silently drop
# them (AWS NAT gateways do so after 350s), so the next call reconnects.
OTEL_GRPC_CHANNEL_OPTIONS = (("grpc.client_idle_timeout_ms", 60_000),)


def safe_json_value(value: Any, max_depth: int = 10, current_depth: int = 0) -> Any:
    """
    Recursively convert a value to a JSON-serializable format.
    Non-serializable objects are converted to strings or skipped.

    Args:
        value: Value to serialize
        max_depth: Maximum recursion depth to prevent infinite loops
        current_depth: Current recursion depth

    Returns:
        JSON-serializable value or None if not serializable
    """
    if current_depth >= max_depth:
        return str(value)[:100]

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, (list, tuple)):
        result = []
        for item in value:
            try:
                serialized = safe_json_value(item, max_depth, current_depth + 1)
                if serialized is not None:
                    result.append(serialized)
            except Exception:
                continue
        return result

    if isinstance(value, dict):
        result = {}
        for key, val in value.items():
            try:
                str_key = str(key) if not isinstance(key, str) else key
                serialized = safe_json_value(val, max_depth, current_depth + 1)
                if serialized is not None:
                    result[str_key] = serialized
            except Exception:
                continue
        return result

    try:
        return str(value)[:1000]
    except Exception:
        return None


class CekuraApiClient:
    """Shared HTTP client for Cekura API calls with retry logic."""

    def __init__(self, host: str, api_key: str, timeout: int = API_TIMEOUT, max_retries: int = API_MAX_RETRIES):
        self.host = host
        self.api_key = api_key
        self.timeout = timeout
        self.max_retries = max_retries
        # Created lazily because tracers are commonly constructed before
        # LiveKit forks a worker process. aiohttp sessions are loop-bound.
        self._session = None
        self._session_loop = None

    async def _get_session(self):
        """Return a reusable session bound to the current event loop."""
        import aiohttp

        loop = asyncio.get_running_loop()
        if (
            self._session is not None
            and not self._session.closed
            and self._session_loop is loop
        ):
            return self._session

        if self._session is not None and not self._session.closed:
            await self._session.close()

        self._session = aiohttp.ClientSession()
        self._session_loop = loop
        return self._session

    async def close(self) -> None:
        """Close the reusable HTTP session, if one has been created."""
        if self._session is not None and not self._session.closed:
            await self._session.close()
        self._session = None
        self._session_loop = None

    async def make_request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
        max_retries: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Make an API request with retry logic for timeouts and 5xx errors.

        Args:
            method: HTTP method ('GET' or 'POST')
            endpoint: API endpoint path
            json_data: Optional JSON payload for POST requests

        Returns:
            Dictionary with 'success', 'status_code', 'data' (for GET) or 'response' (for POST), and 'error' fields
        """
        try:
            import aiohttp
        except ImportError:
            logger.error("aiohttp not installed")
            return {"success": False, "error": "aiohttp not installed"}

        url = f"{self.host.rstrip('/')}{endpoint}"
        headers = {"X-CEKURA-API-KEY": self.api_key}
        if method == 'POST':
            headers["Content-Type"] = "application/json"

        request_timeout = self.timeout if timeout is None else timeout
        request_max_retries = self.max_retries if max_retries is None else max_retries

        for attempt in range(request_max_retries + 1):
            try:
                session = await self._get_session()
                request_method = session.get if method == 'GET' else session.post
                request_kwargs = {
                    'url': url,
                    'headers': headers,
                    'timeout': aiohttp.ClientTimeout(total=request_timeout)
                }
                if json_data and method == 'POST':
                    request_kwargs['json'] = json_data

                async with request_method(**request_kwargs) as response:
                    status = response.status

                    if 200 <= status < 300:
                        content_type = response.headers.get('Content-Type', '')
                        if 'application/json' in content_type:
                            data = await response.json()
                            return {"success": True, "status_code": status, "data": data}
                        else:
                            response_text = await response.text()
                            return {"success": True, "status_code": status, "response": response_text}
                    elif status >= 500:
                        response_text = await response.text()
                        if attempt < request_max_retries:
                            logger.warning(f"API request failed (status {status}), retrying... (attempt {attempt + 1}/{request_max_retries + 1})")
                            continue
                        else:
                            logger.error(f"API request failed after {request_max_retries + 1} attempts: {status}")
                            return {"success": False, "status_code": status, "error": response_text}
                    else:
                        response_text = await response.text()
                        logger.error(f"API request failed: {status}")
                        return {"success": False, "status_code": status, "error": response_text}
            except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                if attempt < request_max_retries:
                    logger.warning(f"API request error: {e}, retrying... (attempt {attempt + 1}/{request_max_retries + 1})")
                    continue
                else:
                    logger.error(f"API request failed after {request_max_retries + 1} attempts: {e}")
                    return {"success": False, "error": str(e)}
            except Exception as e:
                logger.error(f"Unexpected API request error: {e}")
                return {"success": False, "error": str(e)}
        return {"success": False, "error": "Max retries exceeded"}

    async def post(self, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        POST request with retry logic.

        Args:
            endpoint: API endpoint path
            payload: JSON payload to send

        Returns:
            Result dictionary with 'success', 'status_code', etc.
        """
        return await self.make_request('POST', endpoint, json_data=payload)

    async def get(self, endpoint: str) -> Dict[str, Any]:
        """
        GET request with retry logic.

        Args:
            endpoint: API endpoint path

        Returns:
            Result dictionary with 'success', 'data', etc.
        """
        return await self.make_request('GET', endpoint)
