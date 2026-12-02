"""Print a vLLM launch command on CPU with Turbo Attention configured for the KV cache."""

from __future__ import annotations


def main() -> None:
    # Importing `tkv` is *not* strictly required — vLLM's plugin loader
    # picks up the entry point at `vllm serve` startup. But this lets you
    # verify the plugin is wired before launching the server.
    import tkv  # noqa: F401

    cli = (
        "vllm serve Qwen/Qwen3.5-0.8B "
        "--kv-cache-dtype tkv "
        "--attention-backend TURBO_ATTN "
        "--max-model-len 250000 "
        "--trust-remote-code"
    )
    print("tkv registered. Launch vLLM with:\n")
    print(f"    {cli}\n")
    print("Then send a completion:")
    print("    curl http://localhost:8000/v1/completions -d '{...}'")


if __name__ == "__main__":
    main()
