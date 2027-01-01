"""Exercise Google AI through typed SDK calls to the deployed gateway.

Vision requires real S3 fixtures; local backend stubs cannot affect the gateway.
"""

from __future__ import annotations

import os

try:
    from ._runner import run, sdk_client, should_skip, write_report
except ImportError:
    from _runner import run, sdk_client, should_skip, write_report

if should_skip("google-ai"):
    raise SystemExit(0)

from healthcloud.connectors.google_ai.generated_requests import (
    GoogleAIEmbedRequest,
    GoogleAIGenerateRequest,
    GoogleAIInvokeA1cVisionCaptureRequest,
)
from healthcloud.models.base import to_api_dict


def main() -> int:
    client = sdk_client("google-ai")
    results: list[dict] = []

    def generate():
        response = client.generate(
            GoogleAIGenerateRequest(
                prompt="Reply with exactly the word PONG.",
                model=os.environ.get("GEMINI_LIVE_VISION_MODEL", "gemini-flash-latest"),
            )
        )
        payload = to_api_dict(response.data)
        assert isinstance(payload, dict) and payload.get("candidates"), "Expected generated candidates"
        return payload

    def embed():
        response = client.embed(GoogleAIEmbedRequest(text="hemoglobin a1c"))
        payload = to_api_dict(response.data)
        assert isinstance(payload, dict) and payload.get("values"), "Expected embedding values"
        return payload

    run(results, "generate", generate)
    run(results, "embed", embed)
    for setting, unrelated in [("HC_GEMINI_A1C_IMAGE_URL", False), ("HC_GEMINI_UNRELATED_IMAGE_URL", True)]:
        image_url = os.environ.get(setting)
        name = f"invoke_a1c_vision_capture ({setting})"
        if not image_url:
            results.append(
                {"method": name, "status": "SKIPPED", "args": "", "response": f"Set {setting} to a real S3 fixture URL"}
            )
            continue

        def vision(image_url=image_url, unrelated=unrelated):
            response = client.invoke_a1c_vision_capture(GoogleAIInvokeA1cVisionCaptureRequest(image_url=image_url))
            payload = to_api_dict(response.data)
            value = payload.get("value") if isinstance(payload, dict) else payload
            if unrelated:
                assert value is None or value == 0.0, "Unrelated image returned an A1C value"
            else:
                assert isinstance(value, (int, float)) and value > 0.0, "Expected an A1C value"
            return payload

        run(results, name, vision)

    write_report(results, "google-ai", extras=["Vision uses real S3 fixtures; no local backend stubs are applied."])
    return 1 if any(result["status"] == "EXCEPTION" for result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
