from __future__ import annotations


def _main() -> None:
    # The commands quiet the framework loggers when they load the SDK, as the `agents` script does.
    from mistralai.vibe_agents.sdk.app.cli import app  # noqa: PLC0415

    app(prog_name="agents")


if __name__ == "__main__":
    _main()
