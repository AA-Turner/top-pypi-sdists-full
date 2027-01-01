"""The session hub from where the app is: `rdp-kit-client hub connect <ID or name>` (a preview).

The work is freerdp-session-hub's, which the kit's client carries beside sdl-freerdp: it joins, asks
the hub which computer an ID or a name means, and keeps the sealed line. Here are only the commands,
the folder with this device's key (hub/ in config_dir()), and the start of helper and app together.
No Tk: this works in a terminal without a window system's Python.

The window (hub_ui.py) uses the same folder and the same program, with --window in front: then it
says what a program must understand in lines that begin with "! ", and takes the answer about a
computer's key through a pipe. Program, Way and what stands around them are for that.
"""

import argparse
import codecs
import json
import os
import re
import signal
import socket
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from rdp_kit_client import transport
from rdp_kit_client.names import config_dir

EXE = ".exe" if sys.platform == "win32" else ""
NAME = "freerdp-session-hub"
CLIENT = Path(__file__).parent / "client"
PORT = 3395  # UDP and TCP, rdp-kit-server's hub.PORT
READY = 15  # seconds the helper has to reach the computer that `find` just called on
ANSWERED = "may now ask about a certificate"  # of the helper's sentence after a yes


def _ours() -> str:
    """How the user starts these commands, for the ones we print: rdp-kit-client when it is a
    `uv tool install`, the README's uvx rdp-kit-client otherwise. On Windows always uvx: a terminal
    waits for uvx, and not for a window program."""
    return ("rdp-kit-client" if "/uv/tools/" in sys.prefix else "uvx rdp-kit-client") + " hub"


OURS = _ours()


class Stop(Exception):
    """Ends the command with one line for the user."""


def folder() -> Path:
    return config_dir() / "hub"


def program(name: str = NAME) -> str:
    """A program of this package; never one from PATH."""
    path = CLIENT / (name + EXE)
    if not path.exists():
        raise Stop("this version of rdp-kit-client has no session hub for this computer.")
    return str(path)


def place(text: str) -> tuple[str, int]:
    """`hub.example`, `192.0.2.7:3391`, `[2001:db8::7]:3395`, `2001:db8::7`: (host, port)."""
    match = re.fullmatch(r"\[([^\]]+)\](?::(\d+))?|([^:\s]+)(?::(\d+))?|([0-9a-fA-F:.%\w]+)", text)
    if not match or text.startswith("-"):
        raise Stop(f"'{text}' is no address of a hub: a name or an address, with :<port> when it isn't {PORT}")
    host, port = match[1] or match[3] or match[5], int(match[2] or match[4] or PORT)
    if not 0 < port < 65536:
        raise Stop(f"'{text}': a port is a number up to 65535")
    return host, port


def joined() -> tuple[str, str] | None:
    """(address, port) of the hub this device has joined."""
    try:
        info = json.loads((folder() / "hub.json").read_text(encoding="utf-8"))
        return info["hub"], str(info["port"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _saved() -> tuple[str, str]:
    if hub := joined():
        return hub
    raise Stop("This device has not joined a hub yet. Ask whoever runs the hub for a code, then run: "
               f"{OURS} join <hub> <code>")


def _command(what: str, *more: str, hub: tuple[str, str] | None = None) -> list[str]:
    host, port = hub or _saved()
    return [program(), "--ours", OURS, what, str(folder()), host, port, *more]


def _folder_ready() -> None:
    folder().mkdir(mode=0o700, parents=True, exist_ok=True)  # on Windows it is this that keeps others out
    folder().chmod(0o700)


def _remember(host: str, port: int) -> None:
    (folder() / "hub.json").write_text(json.dumps({"hub": host, "port": port}) + "\n", encoding="utf-8")


# --- the commands -----------------------------------------------------------------------------


def join(args) -> int:
    program()
    host, port = place(args.hub)
    if (folder() / "hub.json").exists():
        raise Stop(f"this device is in a hub already: {_saved()[0]}. To leave it: {OURS} leave")
    _folder_ready()
    name = ["-"] if args.no_name else [args.name] if args.name else []
    code = subprocess.call(_command("join", "app", *name, args.code, hub=(host, str(port))))
    if code == 0:
        _remember(host, port)
        print(f"To see your computers: {OURS} list\nTo connect: {OURS} connect <ID or name>\n"
              f"To undo this: {OURS} leave")
    return code


def show(args) -> int:
    return subprocess.call(_command("list"))


def name(args) -> int:
    if bool(args.name) == args.none:
        raise Stop(f"{OURS} name <new name>, or {OURS} name --none")
    return subprocess.call(_command("name", "-" if args.none else args.name))


def leave(args) -> int:
    """The key and what is known about the computers stay: this device gets its ID again when it comes
    back, and a computer that shows another key is still noticed."""
    code = subprocess.call(_command("leave"))
    if code != 0:
        print("The hub was not told. Whoever runs it can take this device off the list: "
              "uvx rdp-kit-server hub remove <ID>", file=sys.stderr)
    for file in ("hub", "hub.json"):
        (folder() / file).unlink(missing_ok=True)
    print("This device has left the hub.")
    return 0


def find(what: str, quiet: bool = False) -> tuple[str, str] | None:
    """(ID, name or "") of a computer that can be reached now; None when not, and the program has said
    why. It asks too when a name leads to another computer than last time."""
    done = subprocess.run(_command("find", what), check=False, stdout=subprocess.PIPE, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL if quiet else None)
    match = re.fullmatch(r"(\d{9}) (\S+) on\s*", done.stdout)
    if done.returncode != 0 or not match:
        return None
    return match[1], "" if match[2] == "-" else match[2]


def local_port(number: str) -> int:
    """This computer's end of the way to that ID, always the same one: the app remembers a certificate
    by server name and port. Below the ports the system gives to others."""
    return 10000 + int(number) % 20000


def spaced(number: str) -> str:
    """An ID as people read it: 482 913 007."""
    return f"{number[:3]} {number[3:6]} {number[6:]}"


def label(number: str, called: str) -> str:
    return f"{called} ({spaced(number)})" if called else spaced(number)


def route_args(number: str, called: str, port: int) -> list[str]:
    """Where the app goes: to our helper on this computer. The ID never as nine bare digits: programs
    read those as an address. No /cert: the app asks about a certificate it doesn't know. With /cert:tofu
    it would take the first one silently, and that question is what protects the user from a hub that
    leads to a wrong computer."""
    return ["/v:127.0.0.1", f"/port:{port}", f"/server-name:{spaced(number).replace(' ', '-')}",
            f"/title:{label(number, called)}"]


def app_args(number: str, called: str, port: int, more: list[str]) -> list[str]:
    """The app's own command line."""
    return [*route_args(number, called, port), transport.ARG + transport.DEFAULT, "/size:1600x900", "/dynamic-resolution",
            "+clipboard", "/sound", "+auto-reconnect", *more]


def helper_start(command: list[str], window: bool = False, answers: bool = False) -> tuple[subprocess.Popen, int]:
    """The helper, and our end of a pipe. It runs only while that end is open: it says goodbye when we close
    it, and also when this program was killed and can close nothing itself.
    window: it speaks to the window, whose end of its stdin is for one answer (answers), else closed.
    In a terminal it reads the keyboard itself, and only what it says comes through us."""
    theirs, ours = os.pipe()
    more = {"stderr": subprocess.PIPE}
    number = theirs
    if sys.platform == "win32":
        import msvcrt
        number = msvcrt.get_osfhandle(theirs)
        os.set_handle_inheritable(number, True)
        more["startupinfo"] = subprocess.STARTUPINFO(lpAttributeList={"handle_list": [number]})
    else:
        more["pass_fds"] = (theirs,)
    if window:
        more |= {"stdin": subprocess.PIPE if answers else subprocess.DEVNULL}
        if sys.platform == "win32":
            more["creationflags"] = subprocess.CREATE_NO_WINDOW
    try:
        # its options stand in front of the command
        helper = subprocess.Popen([command[0], "--while", str(number), *(["--window"] if window else []),
                                   *command[1:]], stdout=subprocess.PIPE,
                                  encoding="utf-8", errors="replace", **more)
    except BaseException:
        os.close(ours)
        raise
    finally:
        os.close(theirs)
    return helper, ours


def port_free(port: int) -> bool:
    with socket.socket() as probe:
        if sys.platform != "win32":  # there it would share the port with whoever has it
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def _until_ready(settled: threading.Event, asked: threading.Event, answered: threading.Event) -> None:
    """READY seconds for the helper. Not while a person is asked about a key: that takes the time it takes.
    After the answer they count anew, for the hub may have gone away meanwhile."""
    end, anew = time.monotonic() + READY, False
    while not settled.wait(0.1):
        if answered.is_set() and not anew:
            end, anew = time.monotonic() + READY, True
        if (anew or not asked.is_set()) and time.monotonic() >= end:
            return


def connect(args) -> int:
    words = list(args.computer)
    if {"-h", "--help"} & set(words):
        args.help()
        return 0
    app = program("sdl-freerdp")
    # the ID may come as three words; what begins with / + or - is for the app
    first = next((i for i, w in enumerate(words) if w[:1] in "/+-"), len(words))
    what, more = " ".join(words[:first]), words[first:]
    found = find(what)
    if not found:
        return 1
    number, called = found
    port = local_port(number)
    if not port_free(port):
        raise Stop(f"port {port} of this computer is taken: is a connection to {called or what} open "
                   "already? Close it first.")
    # the helper asks about a key it sees for the first time: here, in the terminal, before anything is sent
    helper, held = helper_start(_command("app", number, str(port)))
    ready, asked, answered, reached = threading.Event(), threading.Event(), threading.Event(), []

    def listen() -> None:
        for line in helper.stdout:
            if "the user is asked" in line:
                asked.set()
                continue
            print(line, end="", flush=True)
            if "the hub says: ready" in line:
                reached.append(True)
                ready.set()
        ready.set()  # it has ended

    def pass_on() -> None:
        """Its words for the person, the question too, which has no line end. It says ANSWERED after a yes."""
        said, decoder = "", codecs.getincrementaldecoder("utf-8")("replace")
        while chunk := helper.stderr.buffer.read1(4096):
            text = decoder.decode(chunk)
            sys.stderr.write(text)
            sys.stderr.flush()
            said = (said + text)[-4096:]
            if ANSWERED in said:
                answered.set()

    threading.Thread(target=listen, daemon=True).start()
    words = threading.Thread(target=pass_on, daemon=True)
    words.start()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        _until_ready(ready, asked, answered)
        if ready.is_set() and not reached:
            return helper.wait() or 1  # it has ended, and said why
        if not reached and answered.is_set():
            raise Stop("The hub doesn't answer. It may be off, or your network doesn't let you through.")
        if not reached:  # then its key was not checked either: the app doesn't start
            raise Stop(f"{called or what} was not reached within {READY} seconds. Try again.")
        code = subprocess.call([app, *app_args(number, called, port, more)])
    except KeyboardInterrupt:
        return 130
    finally:
        os.close(held)
        try:
            helper.wait(5)
        except subprocess.TimeoutExpired:
            helper.kill()
        words.join(1)  # its last words before ours
    if code != 0:  # what the hub knows about it: off, removed, no answer
        time.sleep(0.2)
        if find(number, quiet=True):
            print(f"The app ended with an error ({code}). The hub still reaches {called or what}.", file=sys.stderr)
    return code


# --- for the window ---------------------------------------------------------------------------

_ID, _NAME, _KEY = r"(\d{9})", r"(-|[0-9A-Za-z_][0-9A-Za-z_.-]{0,31})", r"([0-9a-f]{64})"
# the lines of freerdp-session-hub --window; whatever else it says is for the log
MARKS = [re.compile("! " + rest, re.ASCII) for rest in (
    f"(joined) {_ID} {_NAME} {_KEY}", f"(computer) {_ID} {_NAME} (on|off|closed)",
    f"(key) {_ID} {_NAME} {_KEY} (-|[0-9]{{9}})", "(ready) (direct|hub)", "(why) ([a-z]+)")]
CODE = re.compile(r"[0-9a-f]{96}")  # hub_register.h: the secret, and the hub's fingerprint
ASK_TIME = 20  # seconds: the helper itself gives a silent hub 10
NONE_CHOSEN = "?"  # the field hub_id when the way is the hub's and no computer is chosen yet


def read_mark(line: str) -> tuple[str, ...] | None:
    """A line the helper means for us, in its words; None for any other. A "-" is given as ""."""
    for mark in MARKS:
        if m := mark.fullmatch(line.rstrip("\r\n")):
            return tuple("" if word == "-" else word for word in m.groups())
    return None


def available() -> bool:
    """Whether this copy carries the helper and the app's own client for this computer."""
    return (CLIENT / (NAME + EXE)).is_file()


def number_of(text: str) -> str:
    """The nine digits of an ID, "" when text is none."""
    digits = re.sub(r"[ -]", "", str(text))
    return digits if re.fullmatch(r"[0-9]{9}", digits) else ""


def read_invite(text: str) -> tuple[str, str] | None:
    """(hub's address or "", code) from what was pasted: the whole line that `hub invite app` prints, or
    only an address and a code. "" when the line has no address in it. None: that is no such line."""
    words = text.replace("`", " ").replace('"', " ").split()
    if not words or not CODE.fullmatch(words[-1]):
        return None
    *before, code = words
    if "join" in before:
        before = before[before.index("join") + 1:]
    if len(before) > 1:
        return None
    where = before[0] if before else ""
    if where in ("", "<hub>"):
        return "", code
    try:
        place(where)
    except Stop:
        return None
    return where, code


# What decides where the app goes, whom it takes the other side for, and what it does about a
# certificate. Through a hub all of it is ours. Every older spelling too, what brings in a whole other
# command line or connection file, what sets any setting by its name (/tune:FreeRDP_IgnoreCertificate:true),
# and what asks in a terminal instead of a window.
ROUTE = {"v", "port", "server-name", "t", "title", "proxy", "gateway", "g", "gu", "gp", "gd", "gt", "gat",
         "gateway-usage-method", "gum", "args-from", "connect-child-session", "pcb", "pcid", "vmconnect",
         "tune", "from-stdin", "force-console-callbacks"}
FILES = (".rdp", ".rdpw", ".msrcincident")


def split_options(args: list[str]) -> tuple[list[str], list[str]]:
    """The user's own options as (those that count through a hub, the names of those left out). A word that
    begins with neither / nor + nor - is left out too: it is a file, or the value of the option before it, and
    then that one is named: the value may be a password."""
    kept, left, before = [], [], ""
    for arg in args:
        option = re.match(r"([/+-]+)(?:enable-|disable-)*([^:=\s]*)", arg)
        name = option[2].lower() if option else ""
        if not option or name in ROUTE or name.startswith("cert") or arg.lower().endswith(FILES):
            left.append(option[0] if option else before or arg)
        else:
            kept.append(arg)
        before = option[0] if option else before
    return kept, left


class Computer(NamedTuple):
    number: str
    name: str
    state: str  # on, closed (its desktop server doesn't answer) or off


class Question(NamedTuple):
    """The computer's key is new here."""
    number: str
    name: str
    key: str
    before: str  # the ID this name led to before, when that was another one


class Program:
    """freerdp-session-hub for the window. It ends with end(), and by itself when this program is gone."""

    def __init__(self, say: Callable[[str], None], *command: str, hub: tuple[str, str] | None = None,
                 answers: bool = False):
        self.why = ""
        self._lock = threading.Lock()
        self._open: int | None = None
        self.process, self._open = helper_start(_command(*command, hub=hub), window=True, answers=answers)
        # its sentences for people, in English, as in a terminal: for the log. A pipe of their own, so that
        # no part of one ever stands in front of a line for us
        self._said = threading.Thread(target=lambda: [say(line.rstrip()) for line in self.process.stderr if line.strip()],
                                      daemon=True)
        self._said.start()
        self._say = say

    def marks(self):
        """Its lines for us, as they come, until it ends; the others go to the log."""
        for line in self.process.stdout:
            mark = read_mark(line)
            if not mark:
                self._say(line.rstrip())
            elif mark[0] == "why":
                self.why = mark[1]
            else:
                yield mark

    def answer(self, yes: str = "") -> None:
        """Once: yes, the key that was asked about, or nothing at all, which is a no. In bytes: on Windows
        text would get another line end, and that is a no."""
        with self._lock:
            pipe, self.process.stdin = self.process.stdin, None
        if not pipe:
            return
        try:
            if yes:
                pipe.buffer.write(f"yes {yes}\n".encode("ascii"))
            pipe.close()
        except OSError:
            pass  # it has ended

    def end(self) -> None:
        """Without waiting: it says goodbye to the hub, and is gone."""
        with self._lock:
            held, self._open = self._open, None
        if held is not None:
            os.close(held)

    def wait(self) -> int:
        """Until it has ended; for good, whatever happens."""
        self.end()
        self.answer()
        try:
            code = self.process.wait(5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            code = self.process.wait()
        self._said.join(1)
        return code


def _ask(say: Callable[[str], None], *command: str, hub: tuple[str, str] | None = None,
         started: Callable[[Program], None] = lambda _: None) -> tuple[list[tuple[str, ...]], str]:
    """One question to the hub, for a thread of its own: (what came back, "" or the word why it did not work)."""
    try:
        program_ = Program(say, *command, hub=hub)
    except (Stop, OSError) as e:
        say(str(e))
        return [], "failed"
    started(program_)
    late = []
    timer = threading.Timer(ASK_TIME, lambda: (late.append(True), program_.end()))
    timer.daemon = True
    timer.start()
    marks = list(program_.marks())
    timer.cancel()
    code = program_.wait()
    if late:
        return marks, "silent"
    return marks, "" if code == 0 else program_.why or "failed"


def computers(say: Callable[[str], None]) -> tuple[list[Computer], str]:
    """Every computer of the hub, and "" or why there is no answer. It may take ASK_TIME."""
    marks, why = _ask(say, "list")
    return [Computer(*m[1:]) for m in marks if m[0] == "computer"], why


def let_in(say: Callable[[str], None], where: str, code: str) -> str:
    """Join for the window: "" when this device is in, else why not. The code goes to that hub only."""
    try:
        host, port = place(where)
        _folder_ready()
        marks, why = _ask(say, "join", "app", code, hub=(host, str(port)))
        if not why:
            _remember(host, port)
    except (Stop, OSError) as e:
        say(str(e))
        return "failed"
    for mark in marks:
        if mark[0] == "joined":
            say(f"joined as {label(mark[1], mark[2])}")
    return why


class Way:
    """The way to one computer through the hub, for a session of the window: open() on the session's own
    thread, then the app may start, then close(). By the ID only: a name can lead elsewhere tomorrow.

    say: a line for the log; ask: a Question, answered with answer(), whenever that comes; took: how the
    way goes, "direct" or "hub", each time it is decided."""

    def __init__(self, number: str, say: Callable[[str], None], ask: Callable[[Question], None],
                 took: Callable[[str], None]):
        self.number, self.port = number, local_port(number)
        self.name = ""
        self.why = ""  # a word, once it did not work
        self.took = ""
        self._say, self._ask, self._took = say, ask, took
        self._program: Program | None = None
        self._key = ""
        self._answered = threading.Event()
        self._stopped = False
        self._lock = threading.Lock()

    def _started(self, program_: Program) -> None:
        with self._lock:
            self._program = program_
            stopped = self._stopped
        if stopped:
            program_.end()

    def look(self) -> bool:
        """Whether the hub reaches it now; why is set when not."""
        marks, self.why = _ask(self._say, "find", self.number, started=self._started)
        found = [m for m in marks if m[0] == "computer" and m[1] == self.number]
        if not self.why and not found:
            self.why = "failed"
        if found:
            self.name = found[0][2]
        return not self.why

    def open(self) -> bool:
        """True: the computer has the key the user said yes to, and the app may start."""
        if not port_free(self.port):
            self.why = "port"
            return False
        if not self.look() or self._stopped:
            return False
        try:
            program_ = Program(self._say, "app", self.number, str(self.port), answers=True)
        except (Stop, OSError) as e:
            self._say(str(e))
            self.why = "failed"
            return False
        self._started(program_)
        settled, asked, reached = threading.Event(), threading.Event(), []

        def listen() -> None:
            for mark in program_.marks():
                if mark[0] == "ready":
                    self.took = mark[1]
                    self._took(mark[1])
                    reached.append(True)
                    settled.set()
                elif mark[0] == "key" and mark[1] == self.number and not asked.is_set():
                    self.name, self._key = mark[2], mark[3]
                    asked.set()
                    self._ask(Question(*mark[1:]))
            settled.set()  # it has ended

        listener = threading.Thread(target=listen, daemon=True)
        listener.start()
        _until_ready(settled, asked, self._answered)
        if reached and not self._stopped:
            return True
        late = not settled.is_set()
        if late:
            self._say(f"it was not reached within {READY} seconds")
        program_.wait()
        listener.join(1)
        if self._stopped:
            self.why = ""
        elif late and self._answered.is_set():
            self.why = "silent"
        else:
            self.why = program_.why or "failed"
        return False

    def ask_why(self) -> None:
        """The app ended with an error: what the hub knows about it, when that says more than the app did."""
        if self._program:
            self._program.wait()
        self.look()
        if self.why not in ("off", "closed", "removed", "unknown", "silent"):
            self.why = ""

    def answer(self, yes: bool) -> None:
        if self._program:
            self._program.answer(self._key if yes else "")
            self._answered.set()

    def stop(self) -> None:
        """Without waiting, from any thread."""
        with self._lock:
            self._stopped = True
            program_ = self._program
        if program_:
            program_.end()
            program_.answer()  # an open question gets its no

    def close(self) -> None:
        """The session is over: no helper stays."""
        self.stop()
        if self._program:
            self._program.wait()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog=OURS, allow_abbrev=False,
        description="Reach your computers by an ID or a name, through a hub of your own (a preview).")
    sub = p.add_subparsers(dest="command", required=True, metavar="join | list | connect | name | leave")

    def word(what: str, does: str, example: str, **more) -> argparse.ArgumentParser:
        """One word: what it does, its arguments, an example."""
        return sub.add_parser(what, help=does, description=does[0].upper() + does[1:] + ".",
                              epilog=f"Example: {OURS} {what} {example}".rstrip(),
                              formatter_class=argparse.RawDescriptionHelpFormatter, **more)

    j = word("join", "let this device in, with a code from whoever runs the hub", "hub.example.org <code>",
             allow_abbrev=False)
    j.add_argument("hub", help=f"the hub's address, with :<port> when it isn't {PORT}")
    j.add_argument("code", help="from whoever runs the hub (rdp-kit-server hub invite app), good once, for 10 minutes")
    names = j.add_mutually_exclusive_group()
    names.add_argument("--name", help="this device's name in the hub (default: its host name)")
    names.add_argument("--no-name", action="store_true", help="no name, only the ID")
    j.set_defaults(run=join)
    word("list", "show your computers, and which are on", "").set_defaults(run=show)
    # what begins with - is the app's own here, for argparse too: so --help is one of its words (connect)
    c = word("connect", "open a computer's desktop", "office /u:me", prefix_chars="\0", add_help=False,
             usage=f"{OURS} connect [-h] computer [option ...]")
    c.add_argument("computer", nargs="+", help="its ID or its name, as `list` shows them; after it the app's own "
                   "options may follow, as /u:me")
    c.set_defaults(run=connect, help=c.print_help)
    n = word("name", "give this device another name in the hub", "laptop", allow_abbrev=False)
    n.add_argument("name", nargs="?", help="the new name")
    n.add_argument("--none", action="store_true", help="take the name away")
    n.set_defaults(run=name)
    word("leave", "take this device out of the hub", "").set_defaults(run=leave)
    return p


def main(argv: list[str]) -> int:
    os.umask(0o077)
    args = parser().parse_args(argv)
    try:
        return args.run(args)
    except Stop as e:
        print(f"rdp-kit-client: {e}" if str(e)[0].islower() else e, file=sys.stderr)
        return 2
