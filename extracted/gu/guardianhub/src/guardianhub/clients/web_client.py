import base64
import json
from typing import Any, AsyncIterator, Dict, List, Optional

import httpx

from guardianhub import get_logger
from guardianhub.clients.sovereign_base_client import InternalAuthenticator, SovereignBaseClient
from guardianhub.config.settings import settings

logger = get_logger(__name__)

DEFAULT_GATEWAY_URL = "http://web-gateway-service.yantram-core.svc.cluster.local:8030"


def _caller() -> str:
    return str(getattr(settings.service, "name", "") or "unknown-service")


class WebClient(SovereignBaseClient):
    def __init__(
        self,
        shared_client: Optional[httpx.AsyncClient] = None,
        search_url: Optional[str] = None,
        scrape_url: Optional[str] = None,
        timeout: float = 90.0,
        gateway_url: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ):
        gateway = (gateway_url or settings.endpoints.get("WEB_GATEWAY_URL") or DEFAULT_GATEWAY_URL).rstrip("/")
        self.search_url = (search_url or gateway).rstrip("/")
        self.scrape_url = (scrape_url or gateway).rstrip("/")
        self.timeout = timeout
        self.tenant_id = tenant_id
        self._owns_client = shared_client is None
        client = shared_client or httpx.AsyncClient(timeout=timeout)
        super().__init__(
            shared_client=client,
            base_url=self.scrape_url,
            default_timeout=timeout,
            authenticator=InternalAuthenticator(),
        )

    async def aclose(self) -> None:
        if self._owns_client and not self._client.is_closed:
            await self._client.aclose()

    def _caller_headers(self) -> Dict[str, str]:
        return {"X-Caller": _caller()}

    async def search(
        self,
        query: str,
        max_results: int = 8,
        time_range: Optional[str] = None,
        language: str = "en",
        categories: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        if not self.search_url:
            raise RuntimeError("WEB_GATEWAY_URL is not configured (settings.endpoints)")
        body: Dict[str, Any] = {"query": query, "language": language, "results_per_page": max_results, "max_pages": 1}
        if time_range:
            body["time_range"] = time_range
        if categories:
            body["categories"] = categories

        old_base = self._base_url
        self._base_url = self.search_url
        try:
            items = await self._request(
                "POST",
                "/api/v1/search",
                tenant_id=self.tenant_id,
                timeout=self.timeout,
                json=body,
                headers=self._caller_headers(),
            ) or []
        finally:
            self._base_url = old_base

        results = []
        for item in items:
            url = (item or {}).get("url")
            if url:
                results.append({
                    "url": url,
                    "title": item.get("title") or url,
                    "snippet": (item.get("content") or "")[:500],
                })
            if len(results) >= max_results:
                break
        return results

    async def fetch(self, url: str, max_chars: int = 8000) -> Dict[str, Any]:
        if not self.scrape_url:
            raise RuntimeError("WEB_GATEWAY_URL is not configured (settings.endpoints)")
        resp = await self._raw_request(
            "POST",
            "/api/v1/fetch",
            tenant_id=self.tenant_id,
            timeout=self.timeout,
            json={"url": url, "max_chars": max_chars},
            headers=self._caller_headers(),
        )
        if resp.status_code >= 400:
            return {"success": False, "url": url, "error": f"HTTP {resp.status_code}: {_detail(resp)[:300]}"}
        return resp.json()

    async def crawl(
        self,
        source: Any,
        *,
        max_pages: Optional[int] = None,
        timeout: float = 6 * 3600,
    ) -> AsyncIterator[Dict[str, Any]]:
        if not self.scrape_url:
            raise RuntimeError("WEB_GATEWAY_URL is not configured (settings.endpoints)")
        spec = source.model_dump(mode="json") if hasattr(source, "model_dump") else dict(source)
        body = {"source": spec, "max_pages": max_pages}
        t = httpx.Timeout(timeout, connect=30.0, read=max(300.0, self.timeout))
        headers = self._build_headers(tenant_id=self.tenant_id, extra_headers=self._caller_headers())
        if self.authenticator:
            headers.update(await self.authenticator.get_headers(self.tenant_id))

        async with self._client.stream(
            "POST",
            f"{self.scrape_url}/api/v1/crawl",
            json=body,
            headers=headers,
            timeout=t,
        ) as resp:
            if resp.status_code >= 400:
                await resp.aread()
                raise RuntimeError(f"crawl refused: HTTP {resp.status_code}: {_detail(resp)[:300]}")
            async for line in resp.aiter_lines():
                if not line.strip():
                    continue
                item = json.loads(line)
                if item.get("type") == "error":
                    raise RuntimeError(f"crawl stopped after {item.get('pages', 0)} pages: {item.get('error')}")
                yield item

    async def download(self, url: str, *, validator: str = "", respect_robots: bool = True):
        from guardianhub.documents.models import FetchedPage
        if not self.scrape_url:
            raise RuntimeError("WEB_GATEWAY_URL is not configured (settings.endpoints)")
        try:
            resp = await self._raw_request(
                "POST",
                "/api/v1/download",
                tenant_id=self.tenant_id,
                timeout=max(self.timeout, 180.0),
                json={"url": url, "validator": validator, "respect_robots": respect_robots},
                headers=self._caller_headers(),
            )
        except httpx.TimeoutException as e:
            return FetchedPage(url=url, canonical_url=url, status_code=504,
                               error=f"download timeout: {type(e).__name__}: {e}"[:300])
        except (httpx.HTTPError, OSError) as e:
            return FetchedPage(url=url, canonical_url=url, status_code=502,
                               error=f"download failed: {type(e).__name__}: {e}"[:300])

        if resp.status_code == 304:
            return FetchedPage(url=url, canonical_url=url, status_code=304)
        if resp.status_code >= 400:
            return FetchedPage(url=url, canonical_url=url, status_code=resp.status_code, error=_detail(resp)[:300])
        return FetchedPage(
            url=url,
            canonical_url=url,
            status_code=resp.status_code,
            content_type=resp.headers.get("content-type", "application/octet-stream").split(";")[0],
            body_b64=base64.b64encode(resp.content).decode("ascii"),
            etag=resp.headers.get("etag", ""),
            last_modified=resp.headers.get("last-modified", ""),
        )

def _detail(resp: httpx.Response) -> str:
    """The gateway's error message: its JSON `detail`, else the body. (Restored: 298c172 dropped it, so every
    gateway error became NameError and crawls failed with no reason given.)"""
    try:
        body = resp.json()
    except ValueError:
        return resp.text
    return str(body.get("detail", body)) if isinstance(body, dict) else str(body)
