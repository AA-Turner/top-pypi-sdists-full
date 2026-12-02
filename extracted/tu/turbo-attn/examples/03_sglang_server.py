"""Register Turbo Attention with SGLang on a GPU and print a server launch command."""

from __future__ import annotations

from tkv.errors import TkvUnsupportedError


def main() -> None:
    import tkv.integrations.sglang as tkv_sglang

    try:
        tkv_sglang.register()
    except TkvUnsupportedError as exc:
        raise SystemExit(f"cannot register with SGLang: {exc}") from exc

    cli = (
        "python -m sglang.launch_server "
        "--model-path Qwen/Qwen3.5-0.8B "
        "--kv-cache-dtype tkv "
        "--attention-backend turbo-attn "
        "--max-total-tokens 250000 "
        "--trust-remote-code"
    )
    print("turbo_attn registered with SGLang. Launch with:\n")
    print(f"    {cli}\n")
    print("Then send a completion to http://localhost:30000/v1/completions")


if __name__ == "__main__":
    main()
