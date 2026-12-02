"""Lazy entrypoint for the volume explore TUI.

Importing ``textual`` is gated behind the ``[tui]`` extra so headless
installs don't pay the cost. The launcher below catches the
:class:`ImportError` and re-raises with a clear install hint, matching the
ergonomic of :mod:`flyte.cli._tui` upstream.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flyteplugins.union.cli._volume_session import ExploreSession


async def launch_volume_explore(*, session: "ExploreSession", title: str, subtitle: str = "") -> None:
    """Run the volume explore TUI over an :class:`ExploreSession`.

    The session arrives with version 0 already open (reader + summary); the
    app discovers ancestors in the background and opens their indexes on
    demand, all without leaving the TUI. The caller owns the session's
    lifecycle — close it (``session.aclose()``) after this returns.

    Raises a helpful :class:`ImportError` when ``textual`` is not installed.
    """
    try:
        from flyteplugins.union.cli._tui._volume_explore import VolumeExploreApp
    except ImportError as exc:
        raise ImportError(
            "The volume explore TUI requires the 'textual' package. "
            "Install it with:  pip install 'flyteplugins-union[tui]'"
        ) from exc

    app = VolumeExploreApp(session=session, title=title, subtitle=subtitle)
    await app.run_async()
