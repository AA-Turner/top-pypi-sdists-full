"""Single-device inference with no tools, proxy, provider chain, telemetry or history."""
from __future__ import annotations

import re
from typing import Any

import httpx

from agntspace.llm.base import LLMError, LLMResponse
from agntspace.llm.ollama_discovery import OLLAMA_BASE


class DeviceOnlyProvider:
    """An isolated leaf. Never pass private messages to the normal failover router."""

    def __init__(self, config: Any):
        self._config = config

    async def answer(self, messages: list[dict], *, max_tokens: int = 1024,
                     temperature: float = 0.1, model: str | None = None) -> LLMResponse:
        if getattr(self._config, "local_provider", None) != "ollama":
            raise LLMError("Select an installed local model for the private reader.")
        name = model or getattr(self._config, "local_model", None)
        if not isinstance(name, str):
            raise LLMError("No local model configured.")
        name = name.removeprefix("ollama/").removeprefix("ollama_chat/")
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+(:[a-zA-Z0-9_.-]+)?", name) or "cloud" in name.lower():
            raise LLMError("The private reader requires a model installed on this computer.")
        try:
            async with httpx.AsyncClient(base_url=OLLAMA_BASE, trust_env=False,
                                         follow_redirects=False, timeout=120) as client:
                # The local daemon can also offer cloud models. A loopback URL
                # is insufficient. Verify weights before sending any text.
                probe = await client.post("/api/show", json={"model": name}, timeout=5)
                probe.raise_for_status()
                meta = probe.json()
                info = meta.get("model_info") or {}
                architecture = info.get("general.architecture")
                count = info.get("general.parameter_count")
                capabilities = meta.get("capabilities")
                if (meta.get("remote_model") or meta.get("remote_host")
                        or not isinstance(architecture, str) or not architecture.strip()
                        or type(count) is not int or count < 1
                        or not isinstance(capabilities, list) or "completion" not in capabilities):
                    raise LLMError("Cannot verify installed local model weights.")
                if any(m.get("images") for m in messages) and "vision" not in capabilities:
                    raise LLMError("Select an installed local vision model for images.")
                response = await client.post("/api/chat", json={
                    "model": name, "messages": messages, "stream": False,
                    "options": {"num_predict": max_tokens, "temperature": temperature},
                })
                response.raise_for_status()
                data = response.json()
                content = data["message"]["content"]
                if not data.get("done") or not isinstance(content, str) or not content.strip():
                    raise LLMError("The local model did not return an answer.")
                return LLMResponse(content=content, model="ollama/" + name,
                                   input_tokens=data.get("prompt_eval_count", 0),
                                   output_tokens=data.get("eval_count", 0))
        except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
            # Neither provider response bodies nor request content enter the error pipeline.
            raise LLMError("Private inference failed. Check this computer’s local model.") from None


class FinanceModel:
    """Recheck the live contract before each receipt or categorization call."""

    def __init__(self, contract: Any, normal: Any, local: DeviceOnlyProvider):
        self.contract, self.normal, self.local = contract, normal, local

    def _restricted(self) -> bool:
        if self.contract.is_strictly_private("finance"):
            raise LLMError("Strictly private Finance data requires the private reader.")
        return bool(self.contract.gated_folder_touching("finance"))

    async def complete(self, messages, **kwargs):
        if not self._restricted():
            return await self.normal.complete(messages=messages, **kwargs)
        body = [{"role": m.role, "content": m.content} for m in messages]
        return await self._local(body, kwargs)

    async def complete_vision(self, prompt, images, **kwargs):
        if not self._restricted():
            return await self.normal.complete_vision(prompt=prompt, images=images, **kwargs)
        return await self._local([{"role": "user", "content": prompt,
                                   "images": [i.base64_data for i in images]}], kwargs)

    async def _local(self, body: list[dict], options: dict):
        if options.get("system"):
            body.insert(0, {"role": "system", "content": options["system"]})
        model = options.get("model") or ""
        return await self.local.answer(
            body, max_tokens=options.get("max_tokens") or 4096,
            temperature=options.get("temperature", 0.1),
            model=model if model.startswith(("ollama/", "ollama_chat/")) else None,
        )
