"""Starts rdp-kit-client, first making sure this Python has Tk.

The window is Tk, and a Python without Tk cannot import it. Many Linux
desktops have such a Python (Tk is a package of its own, python3-tk), and
uv takes it when it is there: plain uvx rdp-kit-client would end in "No module
named 'tkinter'". Started by uv (it sets $UV), rdp-kit-client then starts again
with uv's own Python, which has Tk, as uvx --managed-python does (through
UV_PYTHON_PREFERENCE, which overrides one the user set; the flag would
clash with it); otherwise it says what to install.
"""

import os
import subprocess
import sys

AGAIN = "RDP_KIT_CLIENT_MANAGED_PYTHON"  # set on the second start: never a third


def has_tk() -> bool:
    try:
        import tkinter  # noqa: F401
    except ImportError:
        return False
    return True


def again_with_uv(version: str) -> list[str] | None:
    """The command that starts this rdp-kit-client with uv's own Python, or None:
    not started by uv, already tried, or a version that uv cannot fetch by
    number (a source checkout, a build between releases)."""
    uv = os.environ.get("UV")
    numbered = version.replace(".", "").isdigit() and version != "0.0.0"
    if not uv or os.environ.get(AGAIN) or not numbered:
        return None
    return [uv, "tool", "run", "--from", f"rdp-kit-client=={version}", "rdp-kit-client", *sys.argv[1:]]


def no_tk_message() -> str:
    return (f"RDP Kit Client needs Tk, and this Python has none: {sys.executable}\n"
            "Run it with uv's own Python, which has Tk:\n"
            "    uvx --managed-python rdp-kit-client\n"
            "or install Tk for this Python: sudo apt install python3-tk (Debian, Ubuntu),\n"
            "sudo dnf install python3-tkinter (Fedora), brew install python-tk (Homebrew).")


def no_window_message(tk_says: str) -> str:
    """Tk is there and can't start: why, and what to do. tk_says: its TclError, which for a missing font is
    twenty lines about a tk.tcl that it "can't find"."""
    if tk_says.startswith(("no display", "couldn't connect to display")):
        return ("RDP Kit Client can't open its window: there is no screen here. Start it from your desktop.\n"
                f"(Tk says: {tk_says})")
    if "failed to allocate font" in tk_says:
        return ("RDP Kit Client can't open its window: this system has no font, or no fontconfig to find one. Install both:\n"
                "sudo apt install fontconfig fonts-dejavu-core (Debian, Ubuntu),\n"
                "sudo dnf install fontconfig dejavu-sans-fonts (Fedora).")
    return f"RDP Kit Client can't open its window. Tk says: {tk_says}"


USAGE = ("usage: rdp-kit-client [--version | --help]\n"
         "       rdp-kit-client update [--check]\n"
         "       rdp-kit-client hub ...\n"
         "Without options it opens its window: connections are made there.\n"
         "update --check: is there a newer version? One question to GitHub, nothing is changed.\n"
         "update: get it, check it and put it in place, never while a connection is open.\n"
         "hub: reach your computers by an ID or a name, through a hub of your own (a preview).")


def command_line(argv: list[str]) -> tuple[int, str] | None:
    """What a command-line option asks, as (exit code, text), or None for no option: the window.
    An option is answered here and never opens the window (2026-12-07: `rdp-kit-client --version`
    opened the window on a Mac, from an ssh session)."""
    if not argv:
        return None
    from rdp_kit_client import __version__, about
    if argv[0] in ("--version", "-V"):
        # the kit's number first: the app carries it (one number, 2026-12-13)
        return 0, f"{about.kit_line(__version__)}\nrdp-kit-client {__version__}"
    if argv[0] in ("--help", "-h"):
        return 0, f"rdp-kit-client {__version__}\n{USAGE}"
    if argv == ["update", "--check"]:
        from rdp_kit_client import updates
        return updates.check(__version__)
    if argv[0] == "update":
        return 2, USAGE
    return 2, f"rdp-kit-client: unknown option {argv[0]}\n{USAGE}"


def say(code: int, text: str) -> None:
    """The answer on the terminal; with none (the Windows launcher of a window program has no
    console), in a small message box, so it is still seen."""
    stream = sys.stdout if code == 0 else sys.stderr
    if stream is not None:
        print(text, file=stream)
        return
    box(code, text)


def box(code: int, text: str, above: bool = False) -> None:
    """The text in a small message box; above the other windows when no press of the person opened it."""
    try:
        import tkinter
        from tkinter import messagebox
    except ImportError:  # no Tk and no console: nothing can show it; the exit code still says it
        return
    try:
        root = tkinter.Tk()
        root.withdraw()
        if above:
            root.attributes("-topmost", True)
        (messagebox.showinfo if code == 0 else messagebox.showerror)("RDP Kit Client", text)
        root.destroy()
    except tkinter.TclError:  # no display either
        return


def main():
    if sys.argv[1:2] == ["hub"]:  # in the terminal, without Tk
        from rdp_kit_client import hub, terminal
        if not terminal.attach():
            box(2, "Start this in a terminal (Windows Terminal or PowerShell):\n" + hub.OURS)
            sys.exit(2)
        sys.exit(hub.main(sys.argv[2:]))
    if sys.argv[1:] in (["update"], ["_finish-update"]):
        from rdp_kit_client import update
        sys.exit(update.main() if sys.argv[1] == "update" else update.finish())
    answer = command_line(sys.argv[1:])
    if answer is not None:
        say(*answer)
        sys.exit(answer[0])
    if not has_tk():
        from rdp_kit_client import __version__
        command = again_with_uv(__version__)
        if command is None:
            sys.exit(no_tk_message())
        print("rdp-kit-client: this Python has no Tk; starting again with uv's own Python",
              file=sys.stderr)
        os.environ[AGAIN] = "1"
        os.environ["UV_PYTHON_PREFERENCE"] = "only-managed"
        if os.name == "posix":
            os.execv(command[0], command)
        sys.exit(subprocess.call(command))
    from rdp_kit_client.app import main as start_window
    start_window()
