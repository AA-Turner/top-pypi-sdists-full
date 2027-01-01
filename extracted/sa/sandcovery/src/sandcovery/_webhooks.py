from __future__ import annotations

import hashlib
import hmac

from . import _models as models
from ._errors import _swept
from ._models import WEBHOOK_SIGNATURE_HEADER, WEBHOOK_SIGNATURE_PREFIX


class WebhookVerificationError(Exception):
    pass


@_swept
def verify_webhook(
    *, body: bytes | str, signature: str | None, secret: str | None
) -> models.WebhookEvent:
    if not secret:
        raise WebhookVerificationError(
            'The webhook secret is missing. Pass the secret credentials.set_webhook returned, such as os.environ.get("SANDCOVERY_WEBHOOK_SECRET")'
        )
    raw = body.encode() if isinstance(body, str) else body
    expected = f"{WEBHOOK_SIGNATURE_PREFIX}{hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()}".encode()
    if signature is None or not hmac.compare_digest(signature.encode(), expected):
        raise WebhookVerificationError(
            f"The {WEBHOOK_SIGNATURE_HEADER} header is not {WEBHOOK_SIGNATURE_PREFIX} followed by the HMAC-SHA256 of this body keyed with this secret"
        )
    return models.WebhookEvent.model_validate_json(raw)
