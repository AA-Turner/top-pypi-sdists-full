from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import fastapi
import flyte
import rich.repr
from flyte import Image
from flyte.app.extras import FastAPIAppEnvironment

from flyteplugins.union.guardrails._router import GuardrailCheck, guardrail_router

DEFAULT_GUARDRAIL_IMAGE = flyte.Image.from_debian_base(name="guardrail-app-image").with_pip_packages(
    "flyteplugins-union[guardrails]"
)


@rich.repr.auto
@dataclass(kw_only=True, repr=True)
class GuardrailAppEnvironment(FastAPIAppEnvironment):
    """An app the Union LLM gateway calls to check requests before, and answers after, the model.

    Write a `pre` and/or `post` function that takes a `GuardrailRequest` and returns a `Verdict`,
    deploy the environment, then register it under Settings > LLM Gateway > Guardrails.

    ```python
    from flyteplugins.union.guardrails import GuardrailAppEnvironment, GuardrailRequest, Verdict

    def no_secrets(request: GuardrailRequest) -> Verdict:
        if "BEGIN PRIVATE KEY" in request.text():
            return Verdict.block("Requests may not contain private keys.", reason="private_key")
        return Verdict.allow()

    env = GuardrailAppEnvironment(name="no-secrets", pre=no_secrets)
    ```

    The gateway reaches the app over cluster-local DNS, so it must run on the same cluster as the
    gateway, and `requires_auth` can stay at its default.

    Args:
        pre: Called before the model. May return `Verdict.allow()`, `block()` or `cached()`.
        post: Called after the model. May return `Verdict.allow()` or `block()`.
        app: An existing FastAPI app to add the guardrail routes to. One is created if omitted.
    """

    app: fastapi.FastAPI | None = None  # type: ignore[assignment]
    pre: GuardrailCheck | None = None
    post: GuardrailCheck | None = None
    type: str = "Guardrail"
    image: str | Image | Literal["auto"] = DEFAULT_GUARDRAIL_IMAGE

    def __post_init__(self):
        if self.pre is None and self.post is None:
            raise ValueError("GuardrailAppEnvironment needs a pre check, a post check, or both")
        if self.image is None or self.image == "auto":
            self.image = DEFAULT_GUARDRAIL_IMAGE
        if self.app is None:
            self.app = fastapi.FastAPI(title=self.name)
        self.app.include_router(guardrail_router(pre=self.pre, post=self.post))
        super().__post_init__()
