"""The session hub in the window: joining, the list "Your hub", the question about a computer's key.

What reaches the hub is hub.py's; here is only what the person sees and decides. Two things stay two:
the way (a saved connection's hub_id: empty, it goes by its address) and every other setting.
The hub's list is not the saved list either: nothing here takes a computer out of the hub.
"""

import time
import tkinter as tk
from tkinter import font, messagebox, ttk
from typing import NamedTuple

from rdp_kit_client import hub
from rdp_kit_client.i18n import tr
from rdp_kit_client.names import NAME

LIST_GIVES = 7  # rows of the saved list that "Your hub" takes the place of
LOOK_AGAIN = 30.0  # seconds: coming to the front asks the hub at most so often
NOT_A_LINE = "This is not a hub's line. It looks like this: uvx rdp-kit-client hub join <hub> <code>"
LEFT_OUT = "Left out, because the way goes through the hub: {options}"
CHOOSE = "Choose a computer of your hub."
# hub.py's word why it did not work -> what the person reads (hub.py and the log have the details)
WHY = {
    "off": "{name} is off.",
    "closed": "{name} is on, but its desktop server doesn't answer.",
    "silent": "The hub doesn't answer. It may be off, or your network doesn't let you through.",
    "removed": "This app was taken off the hub.",
    "unknown": "This hub doesn't know {name}.",
    "no": "Not connected. Nothing was sent to it.",
    "key": "The key of {name} is not the one you confirmed. Nothing was sent.",
    "used": "This code has been used already. Ask for a new one.",
    "old": "This code is too old: it was good for 10 minutes. Ask for a new one.",
    "code": "The hub doesn't know this code. Ask for a new one.",
    "kind": "This code is for a computer to be reached. Ask for one made with \"hub invite app\".",
    "full": "Four desktops are open through this hub, and that is the most. Close one first.",
    "port": "A connection to {name} seems to be open already. Close it first.",
}
NO_PROGRAM = "This app came without the program for hubs (freerdp-session-hub)."
FAILED = "It didn't work. The log says why."
TOOK = {"direct": "{name}: connected directly", "hub": "{name}: connected through the hub"}


class Took(NamedTuple):
    """How a session's way goes now: a key of TOOK."""
    how: str


def on_off(on: bool) -> str:
    """The brackets only tell this "off" from the codec list's, which has other words elsewhere."""
    return (tr("(on)") if on else tr("(off)")).strip("()")


def why_text(why: str, name: str = "") -> str:
    text = WHY.get(why)
    return tr(text, name=name) if text and "{name}" in text else tr(text or FAILED)


def _window(root: tk.Misc) -> tuple[tk.Toplevel, ttk.Frame]:
    top = tk.Toplevel(root)
    top.title(NAME)
    top.transient(root)
    top.resizable(False, False)
    frame = ttk.Frame(top, padding=12)
    frame.pack(fill="both", expand=True)
    return top, frame


def _text(frame, text: str, **options) -> ttk.Label:
    line = ttk.Label(frame, text=text, wraplength=500, justify="left", **options)
    line.pack(anchor="w", pady=(0, 8))
    return line


class JoinWindow:
    """"Join a hub": the line that `hub invite app` printed, pasted. Nothing goes out before Join."""

    def __init__(self, app: "HubPart"):
        self.app = app
        self.top, frame = _window(app.root)
        self.line, self.address = tk.StringVar(self.top), tk.StringVar(self.top)
        _text(frame, tr("Paste the line that \"hub invite app\" printed on the hub's computer."))
        self.entry = ttk.Entry(frame, textvariable=self.line, width=64)
        self.entry.pack(fill="x", pady=(0, 8))
        # only for a line without an address in it
        self.where = ttk.Frame(frame)
        ttk.Label(self.where, text=tr("The hub's address")).pack(side="left", padx=(0, 8))
        self.address_entry = ttk.Entry(self.where, textvariable=self.address)
        self.address_entry.pack(side="left", fill="x", expand=True)
        self.note = ttk.Label(frame, foreground="red", wraplength=500, justify="left")
        self.small = _text(frame, tr("This app will then see all the computers of this hub. Join only a hub of "
                                     "somebody you trust."), foreground="gray")
        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Button(row, text=tr("Cancel"), command=self.top.destroy).pack(side="right")
        self.button = ttk.Button(row, text=tr("Join"), command=self.join)
        self.button.pack(side="right", padx=4)
        self.line.trace_add("write", lambda *_: self._read())
        self.top.bind("<Return>", lambda _: self.join())
        self.top.bind("<Escape>", lambda _: self.top.destroy())
        self.entry.focus_set()

    def _read(self):
        """The second field is there as soon as a whole line has no address."""
        invite = hub.read_invite(self.line.get())
        if invite and not invite[0]:
            self.where.pack(fill="x", pady=(0, 8), after=self.entry)
        else:
            self.where.pack_forget()
        self.say("")

    def say(self, text: str):
        self.note.configure(text=text)
        if text:
            self.note.pack(anchor="w", pady=(0, 8), before=self.small)
        else:
            self.note.pack_forget()

    def join(self):
        if self.button.instate(["disabled"]):
            return  # it is being asked
        invite = hub.read_invite(self.line.get())
        if not invite:
            self.say(tr(NOT_A_LINE))
            return
        where, code = invite
        if not where:
            where = self.address.get().strip()
            try:
                hub.place(where)
            except hub.Stop:
                self.address_entry.focus_set()
                self.say(tr("Enter the hub's address."))
                return
        self.say("")
        self.button.state(["disabled"])
        self.app._hub_ask(lambda say: hub.let_in(say, where, code), self._answered)

    def _answered(self, why: str):
        if not why:  # also when this window was closed meanwhile: the device is in
            self.app._hub_joined()
        if not self.top.winfo_exists():
            return
        if why:
            self.button.state(["!disabled"])
            self.say(why_text(why))
        else:
            self.top.destroy()


class KeyWindow:
    """"First connection": is this the computer's key? No is the default: for Return, for Escape and for a
    window that is closed. It answers once."""

    def __init__(self, root: tk.Misc, question: hub.Question, answer):
        self._answer = answer
        self.top, frame = _window(root)
        # no line ends inside an ID here: two of them are to be compared
        number, before = (hub.spaced(n).replace(" ", "\u00a0") for n in (question.number, question.before))
        name = f"{question.name} ({number})" if question.name else number
        _text(frame, tr("First connection to {name}. Is this its key?", name=name))
        big = font.Font(root=root, font="TkFixedFont")
        big.configure(size=max(14, abs(big.actual("size")) + 4), weight="bold")
        self.font = big  # Tk drops it along with this object
        half = len(question.key) // 2
        self.key = ttk.Label(frame, text=f"{question.key[:half]}\n{question.key[half:]}", font=big)
        self.key.pack(anchor="w", pady=(0, 8))
        _text(frame, tr("Compare it with the key that \"hub join\" showed on that computer. If they differ, "
                        "somebody stands between you and it."))
        if question.before:
            self.moved = _text(frame, tr(
                "{name} is another computer than last time: {before} before, {now} now. If you didn't set it up "
                "again, ask whoever runs the hub.", name=question.name, before=before, now=number), foreground="red")
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(4, 0))
        self.no = ttk.Button(row, text=tr("No"), command=lambda: self.answer(False))
        self.no.pack(side="right")
        self.yes = ttk.Button(row, text=tr("Yes, connect"), command=lambda: self.answer(True))
        self.yes.pack(side="right", padx=4)
        self.top.bind("<Return>", lambda _: self.answer(False))
        self.top.bind("<Escape>", lambda _: self.answer(False))
        self.top.protocol("WM_DELETE_WINDOW", lambda: self.answer(False))
        self.top.lift()
        self.no.focus_set()

    def answer(self, yes: bool):
        give, self._answer = self._answer, None
        if give:
            give(yes)
        self.close()

    def close(self):
        """The session is over, or this was answered."""
        self._answer = None
        if self.top.winfo_exists():
            self.top.destroy()


class HubPart:
    """What the window (app.App) has of the hub; its fields and methods begin with hub_ or _hub_."""

    def _hub_init(self):
        self.hub_list: list[hub.Computer] = []  # as the hub told it last
        self.hub_why = ""  # why it did not, the last time
        self.hub_said: tuple[str, str] = ("", "")  # what stands in the note about one computer: (ID, text)
        self.hub_asked: float | None = None  # when it was asked last
        self.hub_asking = False
        self.hub_last = hub.NONE_CHOSEN  # the computer the form had before "by its address"
        self.hub_questions: dict[object, KeyWindow] = {}  # session -> its open question
        self.hub_session = None  # whose way the live view shows
        self.hub_join_window: JoinWindow | None = None

    def _hub_ask(self, work, then):
        """work(say) on another thread, its lines for the log and then(result) on this one: a silent hub
        never holds the window."""
        said: list[str] = []

        def done(result):
            for line in said:
                self._log(f"hub: {line}")
            then(result if result is not None else "failed")

        self._off_thread(lambda: work(said.append), done, busy=False)

    # ---- the list ----------------------------------------------------------

    def _hub_side(self, side):
        """"Your hub", under the saved connections; packed only while this app has joined one."""
        self.hub_box = ttk.Frame(side)
        head = ttk.Frame(self.hub_box)
        head.pack(fill="x", pady=(6, 2))
        ttk.Label(head, text=tr("Your hub")).pack(side="left")
        self.hub_again = ttk.Button(head, text=tr("Look again"), command=self._hub_look_again)
        self.hub_again.pack(side="right")
        # three columns, so that a long name doesn't push the state out of sight
        self.hub_tree = ttk.Treeview(self.hub_box, columns=("name", "id", "state"), show="", height=4,
                                     selectmode="browse")
        text = font.nametofont("TkDefaultFont", root=self.root)
        for column, sample in (("name", "office-desktop"), ("id", "482 913 007 "),
                               ("state", max(on_off(True), on_off(False), key=text.measure) + "  ")):
            self.hub_tree.column(column, width=text.measure(sample) + 8, stretch=column == "name")
        self.hub_tree.tag_configure("away", foreground="gray")
        self.hub_tree.pack(fill="both", expand=True)
        self.hub_tree.bind("<<TreeviewSelect>>", lambda _: self._hub_clicked())
        self.hub_tree.bind("<Double-Button-1>",
                           lambda e: self.hub_tree.identify_row(e.y) in self.hub_tree.selection() and self._hub_open())
        self.hub_tree.bind("<Return>", lambda _: self._hub_open() or "break")  # not the window's own Connect
        self.hub_note = ttk.Label(self.hub_box, wraplength=230, justify="left")
        self.hub_note.pack(anchor="w", fill="x")

    def _hub_menu(self, menu: tk.Menu, dots: str):
        """New > "Join a hub…", where there is a program for it. One hub at a time: again only once this app
        was taken off its hub."""
        if not hub.available():
            return
        label = tr("Join a hub{dots}", dots=dots)
        menu.add_command(label=label, command=self._hub_join)
        menu.configure(postcommand=lambda: menu.entryconfigure(
            label, state="normal" if self._hub_may_join() else "disabled"))

    def _hub_may_join(self) -> bool:
        return not hub.joined() or self.hub_why == "removed"

    def _hub_join(self):
        if self.hub_join_window and self.hub_join_window.top.winfo_exists():
            self.hub_join_window.top.lift()
            return
        self.hub_join_window = JoinWindow(self)

    def _hub_joined(self):
        self.hub_list, self.hub_why = [], ""
        self._hub_look(now=True)

    def _hub_look_again(self):
        self._hub_say("")
        self._hub_look(now=True)

    def _hub_look(self, now: bool = False):
        """Ask the hub for its computers, in the background. Not now: only when that is LOOK_AGAIN ago."""
        joined = bool(hub.joined()) and hub.available()
        if not joined:
            self._hub_show()
            return
        if self.hub_asking or (not now and self.hub_asked is not None
                               and time.monotonic() - self.hub_asked < LOOK_AGAIN):
            return
        self.hub_asking, self.hub_asked = True, time.monotonic()
        self.hub_again.state(["disabled"])
        self._hub_show()
        self._hub_ask(hub.computers, self._hub_told)

    def _hub_told(self, answer):
        self.hub_asking = False
        self.hub_again.state(["!disabled"])
        computers, self.hub_why = answer if isinstance(answer, tuple) else ([], "failed")
        if not self.hub_why:
            self.hub_list = computers
        elif self.hub_why == "removed":
            self.hub_list = []
        else:  # what was there stays, but nobody knows whether it is on
            self.hub_list = [c._replace(state="") for c in self.hub_list]
        number, _ = self.hub_said
        if any(c.number == number and c.state == "on" for c in self.hub_list):
            self.hub_said = ("", "")  # it was off, say, and is on now
        self._hub_note()
        self._hub_show()

    def _hub_say(self, text: str, number: str = ""):
        """The note beside the list. What it says about one computer, with its number, stays until that
        computer is on, or the person does the next thing."""
        self.hub_said = (number, text)
        self._hub_note()

    def _hub_note(self):
        text = self.hub_said[1]
        if not text and self.hub_why:
            text = why_text(self.hub_why)
        elif not text and self.hub_asked is not None and not self.hub_asking and not self.hub_list:
            text = tr("No computer has joined this hub yet.")
        self.hub_note.configure(text=text)

    def _hub_show(self):
        """The list as the filter over the saved connections leaves it, and the form's Computer field."""
        there, shown = bool(hub.joined()) and hub.available(), bool(self.hub_box.winfo_manager())
        if there != shown:  # the list gives it the rows it needs, so the window asks for little more
            rows = int(self.saved_list["height"]) + (-LIST_GIVES if there else LIST_GIVES)
            self.saved_list.configure(height=max(2, rows))
            if there:
                self.hub_box.pack(fill="x", before=self.saved_buttons)
            else:
                self.hub_box.pack_forget()
        self.hub_tree.delete(*self.hub_tree.get_children())
        needle = self.filter.get().strip().lower()
        for c in sorted(self.hub_list, key=lambda c: (c.name.lower() or "~", c.number)):
            if needle not in c.name.lower() and needle.replace(" ", "") not in c.number:
                continue
            state = on_off(c.state != "off") if c.state else ""
            self.hub_tree.insert("", "end", iid=c.number, values=(c.name, hub.spaced(c.number), state),
                                 tags=("away",) if c.state in ("", "off") else ())
        self._hub_form()

    def _hub_name(self, number: str) -> str:
        return next((c.name for c in self.hub_list if c.number == number), "")

    def _hub_label(self, number: str) -> str:
        """"office (482 913 007)", or the ID alone."""
        return hub.label(number, self._hub_name(number))

    def _hub_clicked(self):
        """One click, or the arrow keys: the form shows this computer, as in the saved list. The selection
        follows the form too (_hub_form), and then there is nothing to do."""
        number = next(iter(self.hub_tree.selection()), "")
        if not number or number == self.vars["hub_id"].get():
            return
        if self._hub_fill(number):
            self._hub_say(why_text("off", self._hub_label(number)) if self._hub_off(number) else "", number)
        else:
            self._hub_form()  # the one that stayed, after Cancel

    def _hub_off(self, number: str) -> bool:
        return any(c.number == number and c.state == "off" for c in self.hub_list)

    def _hub_saved(self, number: str) -> list[str]:
        """The saved connections of this computer, the one in the form first."""
        return sorted((n for n, v in self.saved.items() if v.get("hub_id") == number),
                      key=lambda n: (n != self.current, n))

    def _hub_fill(self, number: str) -> bool:
        """The form for this computer: its saved connection, else a new one with the way filled in. False when
        the form stays as it is, for what was changed there."""
        if not self._may_leave():
            return False
        if names := self._hub_saved(number):
            self.current = names[0]
            self._fill(names[0], self.saved[names[0]], self.passwords.get(names[0], ""))
        else:
            self.current = None
            name = self._hub_name(number)
            # never the name of another saved connection: Save would write over it
            self._fill(name if name and name not in self.saved else self._hub_label(number),
                       {"hub_id": number}, "")
        self._select_current()
        return True

    def _hub_open(self):
        """Double-click, or Return: a saved connection starts, and a new one that has its user and password.
        Else the form asks for them."""
        number = next(iter(self.hub_tree.selection()), "")
        if not number:
            return
        shown = self.vars["hub_id"].get() == number
        saved = self._hub_saved(number)
        if not (shown and (self.current in saved or not saved)) and not self._hub_fill(number):
            self._hub_form()
            return
        if self._hub_off(number):
            self._hub_say(why_text("off", self._hub_label(number)), number)
            self._hub_look(now=True)  # it may be on by now
            return
        self._hub_say("")
        if self.current in self._hub_saved(number) or (self.vars["user"].get().strip() and self.password.get()):
            self._connect()
        else:
            self.tabs.select(0)
            self.user_entry.focus_set()

    # ---- the form ----------------------------------------------------------

    def _hub_rows(self, f, row: int, address_rows: list[tk.Widget]):
        """"Reach it" and, in the place of the address, "Computer". For who has a hub, or a connection through
        one; for everybody else the form is as it was."""
        self.hub_address_rows = address_rows
        self.hub_reach = tk.StringVar(f, "address")
        reach = ttk.Frame(f)
        for value, text in (("address", tr("by its address")), ("hub", tr("through your hub"))):
            ttk.Radiobutton(reach, text=text, value=value, variable=self.hub_reach,
                            command=self._hub_reached).pack(side="left", padx=(0, 12))
        self._row(f, row, tr("Reach it"), reach, "hub_id")
        self.hub_reach_row = [self.marks[-1][0], reach]
        self.hub_shown = tk.StringVar(f)
        self.hub_computer = ttk.Combobox(f, textvariable=self.hub_shown, state="readonly")
        self._row(f, row + 1, tr("Computer"), self.hub_computer, "hub_id")
        self.hub_computer_row = [self.marks[-1][0], self.hub_computer]
        self.hub_computer.bind("<<ComboboxSelected>>", lambda _: self._hub_picked())
        self.vars["hub_id"].trace_add("write", lambda *_: self._hub_form())

    def _hub_reached(self):
        if self.hub_reach.get() == "hub":
            self.vars["hub_id"].set(self.hub_last)
        else:
            self.hub_last = self.vars["hub_id"].get() or hub.NONE_CHOSEN
            self.vars["hub_id"].set("")

    def _hub_picked(self):
        self.vars["hub_id"].set(self.hub_choices[self.hub_computer.current()])

    def _hub_form(self):
        """The fields follow hub_id: the way decides which of them count."""
        chosen = self.vars["hub_id"].get()
        self.hub_reach.set("hub" if chosen else "address")
        self.hub_choices = [c.number for c in self.hub_list]
        number = hub.number_of(chosen)
        if number and number not in self.hub_choices:
            self.hub_choices.append(number)
        self.hub_computer.configure(values=[self._hub_label(n) for n in self.hub_choices])
        self.hub_shown.set(self._hub_label(number) if number else "")
        for widgets, there in ((self.hub_reach_row, bool(chosen or (hub.joined() and hub.available()))),
                               (self.hub_computer_row, bool(chosen)), (self.hub_address_rows, not chosen)):
            for widget in widgets:
                widget.grid() if there else widget.grid_remove()
        self.gateway_entry.state(["disabled" if chosen else "!disabled"])
        # its command works only while a session's helper runs
        self.copy_button.state(["disabled" if chosen else "!disabled"])
        row = (number,) if number and self.hub_tree.exists(number) else ()
        if self.hub_tree.selection() != row:
            self.hub_tree.selection_set(row)
        if chosen:
            self.cert_box.grid_remove()
            self.hub_cert.grid()
        else:
            self.hub_cert.grid_remove()
            self.cert_box.grid()

    def _hub_left_show(self):
        """Over the command: which settings don't count on this way. Never left out silently."""
        try:
            left = self._hub_left(self._form())
        except ValueError:  # unbalanced quotes: the command says so
            left = []
        if left:
            self.hub_left_note.configure(text=tr(LEFT_OUT, options=", ".join(left)))
            self.hub_left_note.pack(anchor="w", after=self.preview)
        else:
            self.hub_left_note.pack_forget()

    def _form_name(self) -> str:
        """What the form's connection is called: its name, else where it goes."""
        name = self.name.get().strip()
        if not name and (number := hub.number_of(self.vars["hub_id"].get())):
            return self._hub_label(number)
        return name or ("" if self.vars["hub_id"].get() else self.vars["host"].get().strip())

    def _hub_ready(self, v: dict) -> bool:
        """Before a Save: a way through the hub needs a computer; the address is never taken in its place."""
        if not v.get("hub_id") or hub.number_of(v["hub_id"]):
            return True
        messagebox.showerror(NAME, tr(CHOOSE))
        return False

    def _hub_can(self, v: dict) -> bool:
        """Before a session: also the program for it, and a hub this app is in."""
        if not v.get("hub_id"):
            return True
        if not self._hub_ready(v):
            return False
        if not hub.available():
            messagebox.showerror(NAME, tr(NO_PROGRAM))
            return False
        if not hub.joined():  # a connection of another computer, say, or of before "hub leave"
            self._hub_join()
            return False
        self._hub_say("")  # what the last try left there
        return True

    # ---- a session ----------------------------------------------------------

    def _hub_question(self, session, question: hub.Question):
        if session in self.sessions and not session.stopping:
            self.hub_questions[session] = KeyWindow(self.root, question, session.way.answer)

    def _hub_took(self, session, how: str):
        self.hub_session = session
        self.hub_took_note.configure(text=tr(TOOK[how], name=hub.label(session.way.number, session.way.name)))

    def _hub_over(self, session):
        """The session has ended: its question goes, and why it did not work is said."""
        if asked := self.hub_questions.pop(session, None):
            asked.close()
        if self.hub_session is session:
            self.hub_session = None
            self.hub_took_note.configure(text="")
        if not session.way or not session.way.why or session.stopping:
            return
        name = session.way.name or self._hub_name(session.way.number)
        text = why_text(session.way.why, hub.label(session.way.number, name))
        if session.way.why in ("off", "closed", "removed", "unknown"):
            self._hub_say(text, session.way.number)
            self._hub_look(now=True)  # the list follows what was just learnt
        else:
            self._hub_say(text)
        self._log(f"{session.name}: {session.way.why}: not connected through the hub")
        if session.way.why == "key":  # no yes is offered here
            self.hub_changed = ChangedKey(self.root, text)


class ChangedKey:
    """Another key than the one the person confirmed: said, and only Close."""

    def __init__(self, root: tk.Misc, text: str):
        self.top, frame = _window(root)
        _text(frame, text)
        button = ttk.Button(frame, text=tr("Close"), command=self.top.destroy)
        button.pack(anchor="e")
        for key in ("<Return>", "<Escape>"):
            self.top.bind(key, lambda _: self.top.destroy())
        self.top.lift()
        button.focus_set()
