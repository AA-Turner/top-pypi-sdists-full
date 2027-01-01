# @scry.entry
# id: code.cli-tour~55ed1e7a
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour", "tour", "scope:cli", "cli", "topic:twitch", "twitch", "reflect-tour"]
# summary: >
#   `reflect tour on|off|status`: the box's switch for the feed to the
#   Twitch render server. off stops the publisher and puts the holding
#   card up at once; what was waiting out its 10 minutes never leaves. on
#   sends events logged from then on. Also: reflect tour off, kill switch,
#   stream feed, render server, Twitch.
# rationale: >
#   The originator needs one command that takes the content off a public
#   stream.
# applies: >
#   taking the tour off the Twitch stream, starting the feed, checking
#   whether the box is sending
# seeded_questions:
#   - "How do I turn the tour stream off?"
#   - "reflect tour off"
#   - "Is the box sending the tour feed?"
# depends_on:
#   - "code.tour-render-push~d0c1dd64"
# @scry.entry.end
"""`reflect tour`: switch the feed to the Twitch render server."""
from __future__ import annotations

import typer

from agent.lib.root import resolve_project_root
from agent.lib.tour_render import push

tour_app = typer.Typer(
    help="The Twitch tour: switch the feed from this box to the render server.",
    no_args_is_help=True,
    context_settings={"help_option_names": ["-h", "--help"]},
)


@tour_app.command("on")
def tour_on() -> None:
    """Send the air feed, 10 minutes late, to the render server."""
    root = resolve_project_root()
    push.write_state(root, on=True, error=None, ip=None)
    push.launch(root)
    print("the feed to the render server is on; events leave 10 minutes after they are logged")


@tour_app.command("off")
def tour_off() -> None:
    """Stop sending at once; the stream shows the holding card."""
    why_not = push.turn_off(resolve_project_root())
    if why_not is None:
        print("the feed is off; the server was told and shows the holding card")
    else:
        print("the feed is off. The server could not be told, so it shows the holding "
              f"card when the last feed is 45 s old: {why_not}")


@tour_app.command("status")
def tour_status() -> None:
    """Whether the box is sending, and the last push."""
    state = push.read_state(resolve_project_root())
    print(f"feed: {'on' if state.get('on') is True else 'off'}")
    print(f"last push: {state.get('pushed_at') or 'never'}, {state.get('items', 0)} events")
    if state.get("off_at"):
        print(f"last turned off: {state['off_at']}")
    if state.get("error"):
        print(f"last error: {state['error']}")
