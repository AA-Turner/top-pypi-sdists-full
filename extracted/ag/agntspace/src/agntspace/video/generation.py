"""Generated media (VID1-07): images (and, through the same interface, clips)
generated for a video, off until the person sets it up (D4, 2026-12-02).

* **Provider-neutral.** Providers are listed in the ``generation`` YAML block
  (id, kind, model, price per item). A provider is *available* only when its
  key is in the encrypted credential store (Rule 7); with no key nothing can
  be generated and nothing is sent anywhere. Each provider is a small adapter
  (:data:`_ADAPTERS`); the shipped one generates images through the OpenAI
  images API. A provider in YAML with no adapter is listed as not supported,
  never silently skipped.
* **Ask first.** Generating is the ``generate_media`` contract action at the
  confirm tier: the route answers 428 until the person confirms, and the UI
  and CLI show the provider, model and estimated cost before they do.
* **Budget.** The cost budget is checked before the call, and the estimated
  cost is recorded after it.
* **Labelled.** The result is a project asset whose origin names the
  provider, model and prompt, so the rights list and ``CREDITS.txt`` say it
  was generated (Rule 16: generated media is never presented as footage).
"""

from __future__ import annotations

import base64
import logging
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["GenerationError", "GenerationService"]


class GenerationError(ValueError):
    def __init__(self, reason: str, detail: str, status: int = 400) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail
        self.status = status


async def _openai_image(*, key: str, model: str, prompt: str, size: str, timeout: float) -> bytes:
    import httpx

    async with httpx.AsyncClient(timeout=timeout) as client:
        res = await client.post("https://api.openai.com/v1/images/generations",
                                headers={"Authorization": f"Bearer {key}"},
                                json={"model": model, "prompt": prompt, "size": size, "n": 1})
    if res.status_code >= 400:
        raise GenerationError("video_generate_provider_failed",
                              f"The provider refused the request ({res.status_code}): {res.text[:300]}", 502)
    data = (res.json().get("data") or [{}])[0]
    if data.get("b64_json"):
        return base64.b64decode(data["b64_json"])
    if data.get("url"):
        async with httpx.AsyncClient(timeout=timeout) as client:
            img = await client.get(data["url"])
        img.raise_for_status()
        return img.content
    raise GenerationError("video_generate_provider_failed", "The provider returned no image.", 502)


_ADAPTERS = {"openai-images": _openai_image}  # arch:deterministic — the provider adapters that exist in code


class GenerationService:
    def __init__(self, svc: Any, *, credentials: Any, cost_tracker: Any) -> None:
        self.svc = svc
        self.credentials = credentials
        self.cost_tracker = cost_tracker

    def cfg(self) -> dict[str, Any]:
        block = self.svc.edit_list.config().get("generation")
        return block if isinstance(block, dict) else {}

    def _key(self, service: str) -> str:
        if self.credentials is None or not service:
            return ""
        try:
            creds = self.credentials.get(service)
        except Exception:  # noqa: BLE001 — an unreadable store is no key, reported as not set up
            log.debug("credential lookup for %s failed", service, exc_info=True)
            return ""
        return str((creds or {}).get("api_key") or "").strip() if isinstance(creds, dict) else ""

    def providers(self) -> list[dict[str, Any]]:
        """Every configured provider, whether it can be used, and why not."""
        out = []
        for p in self.cfg().get("providers") or []:
            if not isinstance(p, dict) or not p.get("id"):
                continue
            entry = {k: p.get(k) for k in ("id", "title", "kind", "model", "cost_per_item_usd", "credential", "terms")}
            if p.get("adapter") not in _ADAPTERS:
                entry.update(available=False, why="not_supported")
            elif not self._key(str(p.get("credential") or "")):
                entry.update(available=False, why="no_key")
            else:
                entry.update(available=True, why="")
            out.append(entry)
        return out

    async def generate(self, pid: str, *, provider: str, prompt: str, kind: str = "image") -> dict[str, Any]:
        from agntspace.video.assets import AssetService

        prompt = (prompt or "").strip()
        if not prompt:
            raise GenerationError("video_generate_no_prompt", "Describe what to generate.")
        if len(prompt) > int(self.cfg().get("max_prompt_chars") or 1000):
            raise GenerationError("video_generate_no_prompt", "The description is too long.")
        spec = next((p for p in self.cfg().get("providers") or [] if isinstance(p, dict) and p.get("id") == provider), None)
        if spec is None:
            raise GenerationError("video_generate_unknown_provider", f"There is no generation provider {provider!r}.", 404)
        if spec.get("kind") != kind:
            raise GenerationError("video_generate_unknown_provider", f"{provider} makes {spec.get('kind')}, not {kind}.")
        adapter = _ADAPTERS.get(str(spec.get("adapter")))
        if adapter is None:
            raise GenerationError("video_generate_not_supported", f"{provider} has no adapter in this version.", 409)
        key = self._key(str(spec.get("credential") or ""))
        if not key:
            raise GenerationError("video_generate_not_set_up",
                                  f"Add a key for {spec.get('title') or provider} in Settings first; nothing is generated "
                                  "until you do.", 409)
        if self.cost_tracker is not None:
            try:
                await self.cost_tracker.check_budget_or_raise()
            except Exception as exc:
                if "Budget" in type(exc).__name__:
                    raise GenerationError("video_generate_budget", str(exc), 402) from exc
                log.debug("budget gate errored before generation; continuing", exc_info=True)
        data = await adapter(key=key, model=str(spec.get("model")), prompt=prompt, size=str(spec.get("size") or "1024x1024"),
                             timeout=float(self.cfg().get("timeout_s") or 120))
        cost = float(spec.get("cost_per_item_usd") or 0)
        await self._record_cost(provider, str(spec.get("model")), cost)
        origin = f"generated by {spec.get('title') or provider} ({spec.get('model')}): {prompt[:300]}"
        asset = await AssetService(self.svc).upload(
            pid, filename=f"generated-{provider}.png", data=data, kind="image", origin=origin,
            terms=str(spec.get("terms") or "generated; see the provider's terms"), attribution="")
        return {**asset, "generated": True, "provider": provider, "estimated_cost_usd": cost}

    async def _record_cost(self, provider: str, model: str, cost: float) -> None:
        tracker = self.cost_tracker
        if tracker is None or not hasattr(tracker, "record"):
            return
        try:
            await tracker.record(model=f"{provider}/{model}", input_tokens=0, output_tokens=0, provider_cost=cost,
                                 action="video_generate", caller="video-generation")
        except Exception:  # noqa: BLE001 — the asset exists; a missed cost row is logged, never a failure
            log.warning("recording the generation cost failed", exc_info=True)
