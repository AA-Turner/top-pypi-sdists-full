# @scry.entry
# id: code.dashboard-weblab~3b149c2c
# kind: code
# status: active
# weight: 0.75
# tags: ["topic:weblab", "weblab", "topic:dashboard", "dashboard",
#        "topic:feature-flags", "feature-flags", "scope:reflect-mcp",
#        "reflect-mcp", "dash-react"]
# summary: >
#   Weblab flags for the reflect dashboard (agent/dashboard/). Flags are
#   declared in code (FLAGS: key, treatments, description). treatment()
#   answers "which treatment does this user get for flag X" with the
#   precedence user override, then the box default REFLECT_WL_<KEY> (the
#   process environment, then agent/runtime/reflect.env), then C. Per-user
#   overrides live in agent/runtime/state/dashboard-weblabs.json keyed by
#   the logged-in email, so they follow the user across devices.
#   parse_wl() reads ?wl=flag:T1,other:T2 and WlQueryMiddleware applies it
#   on any GET route, saves the overrides and redirects to the URL without
#   wl. No ramps, no bucketing, no database. First flag: dash-react (C =
#   current dashboard, T1 = React dashboard). Also: dashboard weblab,
#   ?wl= query param, wl override, REFLECT_WL_DASH_REACT, per-user
#   override, box default, dash-react flag, feature flag dashboard,
#   treatment lookup, weblab precedence, dashboard-weblabs.json.
# rationale: >
#   The dashboard is moving to React page by page; a flag chooses which UI
#   each user gets. Users run on their own box, so they get full control
#   of their own treatments (originator, 2026-12-16).
# applies: >
#   gating a dashboard route on a weblab, adding a dashboard weblab flag,
#   changing a box default treatment, debugging which UI a user is served,
#   reading or resetting a user's weblab override
# seeded_questions:
#   - "How do I add a weblab flag to the reflect dashboard?"
#   - "Which treatment does a dashboard user get for dash-react?"
#   - "Where are dashboard weblab overrides stored?"
#   - "dashboard ?wl= override parser"
#   - "REFLECT_WL_DASH_REACT box default"
# @scry.entry.end
"""Dashboard weblabs: flags in code, box defaults, per-user overrides.

Precedence for :func:`treatment`::

    user override  ->  box default  ->  the flag's code default

The box default is ``REFLECT_WL_<KEY>``: the process environment, then
agent/runtime/reflect.env (agent/lib/reflect_env.py).

A flag's code default is C unless the flag names another
(``dash-react`` is T1 since the cutover, design 11.1).

Every server-side gate calls :func:`treatment` (or the request helper
in app.py that wraps it); nothing reads the override file directly.
"""
from __future__ import annotations

import json
import re
import threading
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

from agent.dashboard.user_settings import write_json_atomic
from agent.lib import reflect_env

CONTROL = "C"


@dataclass(frozen=True)
class Flag:
    key: str
    title: str
    description: str
    # (treatment, label) pairs; the first is always C.
    treatments: tuple[tuple[str, str], ...]
    # The treatment of a box that sets nothing in reflect.env.
    default: str = CONTROL
    # (treatment, one line) pairs: what each treatment does, shown under
    # its name on Settings. A flag may leave this empty.
    notes: tuple[tuple[str, str], ...] = ()
    # A box-wide switch read by a runtime process, not by a page. It has
    # no per-user override, so Settings does not list it; set its
    # REFLECT_WL_ line in agent/runtime/reflect.env.
    box_only: bool = False

    @property
    def treatment_keys(self) -> tuple[str, ...]:
        return tuple(t for t, _ in self.treatments)

    @property
    def env_var(self) -> str:
        return "REFLECT_WL_" + re.sub(r"[^A-Z0-9]", "_", self.key.upper())

    def label(self, treatment: str) -> str:
        return dict(self.treatments).get(treatment, treatment)

    def note(self, treatment: str) -> str | None:
        return dict(self.notes).get(treatment)


FLAGS: tuple[Flag, ...] = (
    Flag(
        key="dash-react",
        title="React dashboard",
        description="Serve the React dashboard (T1, the default) or the "
                    "legacy one (C).",
        treatments=(("C", "Current dashboard"), ("T1", "React dashboard")),
        # Cutover (design 11.1, unit X1): a box that sets nothing gets React.
        default="T1",
    ),
    # Question 1004 (originator, 2026-12-26): the Asks button on the
    # Overseer drawer and the call bar opens the Asks page. The gate writes
    # the treatment on the SPA document (ui_gate.apply_asks_link).
    # Questions 1078 and 1089 (originator, 2026-12-26/27): the Wakes step of
    # a Threads card shows turns so far against similar past threads, as a
    # range. The threads list endpoint sends the figure only under T1.
    Flag(
        key="threads-remaining-ring",
        title="Thread progress ring",
        description="Whether the Wakes step on a Threads card shows a ring of "
                    "turns used against the range that similar past threads took.",
        treatments=(("C", "No ring"), ("T1", "Progress ring")),
    ),
    Flag(
        key="dash-asks-link",
        title="Asks button",
        description="What the Asks button on the Overseer drawer and the call "
                    "bar does. List: it opens Your Asks over the page. Link: "
                    "it goes to the Asks page, and Your Asks and Your ask are "
                    "gone.",
        treatments=(("C", "Your Asks list"), ("T1", "Link to the Asks page")),
    ),
    # Design 7.11.6.1 (unit OT1, and the four treatments of 2026-12-17).
    # The box default is C: no REFLECT_WL_DASH_OPEN_TRAIL line is written.
    # Nothing on the server answers differently by it; the gate writes the
    # user's treatment on the SPA document (ui_gate.apply_open_trail) and
    # the app reads it there. The key is the one OT1 gave it, though the
    # flag now also says where a page places its content: a renamed key
    # would drop every stored override and every ?wl= link.
    Flag(
        key="dash-open-trail",
        title="Page layout",
        description="Where a desktop page places its content. One centred box: "
                    "title, tabs and content share one centred box, and a "
                    "chart, a board or a split fills the width. Open trail: "
                    "the centred box, and a link inside an open item opens "
                    "beside it instead of leaving the page. Left edge: "
                    "content starts under the title, as wide as its kind "
                    "(form, reading, list). Lanes: content runs in lanes "
                    "560px wide from the left.",
        treatments=(("C", "One centred box"), ("T1", "Open trail"),
                    ("T2", "Left edge, width by kind"), ("T3", "Lanes")),
        # One line each for the Settings control (originator request
        # 2a66932c, 2026-12-17: pick the layout from Settings).
        notes=(("C", "Title, tabs and content share one centred box; a "
                     "chart, a board or a split fills the width."),
               ("T1", "The centred box, and a link inside an open item "
                      "opens beside it instead of leaving the page."),
               ("T2", "Content starts under the title at the left, as wide "
                      "as its kind: form, reading or list."),
               ("T3", "Content runs in lanes 560px wide from the left.")),
    ),
    # Originator request f581e555 (2026-12-21): "make the timer bar fixed
    # to the very bottom of the toast and fill from the full left border to
    # the right". The gate writes the treatment on the SPA document
    # (ui_gate.apply_toast_bar); the toast reads it there. On for the
    # originator's account only, by a per-user override.
    Flag(
        key="dash-toast-bar",
        title="Toast timer bar",
        description="Draw a toast's timer bar flush on the toast's bottom "
                    "edge, border to border, draining right to left as the "
                    "toast runs out (T1), or the inset bar that drains "
                    "right to left (C).",
        treatments=(("C", "Inset bar, drains"), ("T1", "Flush bar, drains")),
        notes=(("C", "A thin bar sits a little above the bottom, inset "
                     "from both sides, full at the start and shrinking "
                     "toward the left."),
               ("T1", "The bar is the toast's bottom edge, from the left "
                      "border to the right border with square ends, full "
                      "at the start and empty when the toast closes, "
                      "draining toward the left.")),
    ),
    # Originator request 4964bcda (2026-12-19): the voice Overseer's
    # read-only scry_sql tool, tried behind a weblab. Under C the tool is
    # not offered and the prompt does not name it (voice_scry_sql.py).
    Flag(
        key="voice-scry-sql",
        title="Overseer scry search",
        description="Give the voice Overseer a way to find docs, mocks, "
                    "designs and reports in scry on its own: a read-only "
                    "SQL tool (T1), a query tool that searches five ways "
                    "at once with Haiku (T2), or neither (C).",
        # Originator request ecfb89fa (2026-12-20): T2 is the query tool
        # (voice_query.py). The treatments are exclusive: a call never
        # has both scry_sql and query.
        treatments=(("C", "Off"), ("T1", "SQL tool"), ("T2", "Query tool")),
        notes=(("C", "The Overseer has no scry tool; it asks reflect to "
                     "find things."),
               ("T1", "The Overseer can search scry itself with a capped, "
                      "read-only SQL query."),
               ("T2", "The Overseer passes your question to a query tool: "
                      "Haiku searches scry five ways at once.")),
    ),
    # Originator request c9817fe4 (2026-12-20): the Overseer goes quiet
    # when the originator talks to someone else and wakes on "Overseer".
    # Under C the hold is the one from 2026-12-15 (only when asked, the
    # provider still hears the mic). T1 adds the automatic hold and the
    # on-hold indicator. In both the mic stays on during a hold: held
    # speech is heard and logged, and the Overseer does not reply.
    Flag(
        key="voice-hold",
        title="Overseer hold mode",
        description="Let the voice Overseer go quiet by itself when you "
                    "talk to someone else, and wake only when you say "
                    "\"Overseer\" (T1), or hold only when you ask (C).",
        treatments=(("C", "Hold when asked"), ("T1", "Automatic hold")),
        notes=(("C", "The Overseer holds only when you ask it to."),
               ("T1", "The Overseer holds when you turn to someone else, "
                      "keeps listening without replying, and shows On "
                      "hold until you say Overseer or tap.")),
    ),
    # Originator, voice call 2026-12-23 (question 95 and its answer): an
    # update the originator talks over stays unread instead of being
    # dropped (0.10.814), and four ways of reminding them it is waiting
    # are compared. The page reads this flag (voice_page session start,
    # voice-unread-reminder.js), not the server's queue.
    Flag(
        key="voice-unread-reminder",
        title="Unread reminders on calls",
        description="Remind you on a call that reports and asks are still "
                    "unread, in one short count line: at the end of a "
                    "reply when the count changed (T1), at the end of "
                    "every reply (T2), at a topic break (T3), or after 2 "
                    "seconds of silence only (T4). C drops an update you "
                    "talk over and says nothing more.",
        treatments=(("C", "Drop (today)"),
                    ("T1", "Count when changed"),
                    ("T2", "Count every reply"),
                    ("T3", "Topic break"),
                    ("T4", "2-second silence only")),
        notes=(("C", "An update you talk over is dropped and not read "
                     "again; it stays unread in the inbox and on /voice."),
               ("T1", "A line such as \"Three reports, three asks still "
                      "unread\" ends a reply, only when the count has "
                      "changed since it was last said."),
               ("T2", "The same line ends every reply while anything is "
                      "unread."),
               ("T3", "The line is said once when an answer ends and you "
                      "reply \"ok\" or say nothing for a few seconds."),
               ("T4", "The line is said only after 2 seconds with no "
                      "speech from either side, never at the end of a "
                      "reply.")),
    ),
    # Originator addendum on ask 0e368c43 (2026-12-20): when the Overseer
    # files an ask, Haiku checks it against the call's recent asks. The
    # exact-text duplicate check is not behind this flag. The router
    # reads this flag (agent/dashboard/voice_ask_router.py), not the page.
    Flag(
        key="voice-ask-router",
        title="Ask routing",
        description="Have a model check each new ask against the call's "
                    "recent asks and fold a repeat or a follow-up into "
                    "the earlier ask (T1), or start every ask as given "
                    "(C).",
        treatments=(("C", "Every ask is new"), ("T1", "A model routes asks")),
        notes=(("C", "Each ask the Overseer files starts its own job."),
               ("T1", "A repeat of an ask in the same call returns that "
                      "ask, and a follow-up such as \"send it\" is added "
                      "to the ask it belongs to. If the model is slow or "
                      "fails, the ask starts as given. Say \"separate "
                      "ask\", \"combine those asks\" or \"override\" "
                      "to fix a wrong decision.")),
    ),
    # Originator request d241b4f4 (2026-12-20): the Overseer reads an
    # answer key such as "oq" with the NATO alphabet ("Oscar Quebec")
    # instead of as a word ("ock"), and takes NATO words said back as
    # letters. A prompt rule appended on every provider path under T1
    # (voice_nato.py); under C the keys are read as they were.
    Flag(
        key="voice-nato-keys",
        title="Overseer reads keys in NATO words",
        description="Let the voice Overseer spell answer keys with the "
                    "NATO alphabet, so \"oq\" is said \"Oscar Quebec\" "
                    "and you can answer the same way (T1), or read keys as "
                    "it does today (C).",
        treatments=(("C", "Keys as spoken today"), ("T1", "NATO words")),
        notes=(("C", "The Overseer says a key such as oq as it reads."),
               ("T1", "The Overseer says each letter of a key as a NATO "
                      "word, Oscar Quebec, and reads NATO words you say "
                      "back as the key.")),
    ),
    # Originator, voice call 2026-12-20 (design voice-precompacted-page,
    # question 409): every ask fork starts from the page built from the
    # ask ledger, not from a fork of the whole control session. The ask
    # path reads this flag (voice_page._run_job), not the page. Stage 1
    # keeps the old path under C; U6 removes the flag.
    Flag(
        key="voice-ask-page",
        title="Ask forks start from the page",
        description="Start each voice ask from a small page built from the "
                    "ask ledger (T1), from the lean start: the call, Pinned "
                    "and a ledger search (T2), or from a fork of the whole "
                    "control session (C).",
        treatments=(("C", "Fork of the control session"),
                    ("T1", "Start from the page"),
                    ("T2", "Start from the call")),
        notes=(("C", "Each ask starts with the control session's whole "
                     "history, about 330,000 tokens."),
               ("T1", "Each ask starts with the page: pinned items, one "
                      "line for each older ask and the last 20 asks word "
                      "for word, about 79,000 tokens."),
               ("T2", "Each ask starts with the current call, the pinned "
                      "items and one line for each recent ask, about "
                      "22,000 tokens.")),
    ),
    # Unit A1 (design.ask-fork-load-out~e8179119). ask_loadout builds T1.
    Flag(
        key="voice-ask-loadout",
        title="Ask forks load no settings files",
        description="Build each voice ask with only what code gives it "
                    "(T1), or let it load the Claude settings files as "
                    "today (C).",
        treatments=(("C", "Load the settings files"),
                    ("T1", "Load only what it is given")),
        notes=(("C", "Each ask also gets the instruction files and every "
                     "skill on the box."),
               ("T1", "Each ask gets the same instructions once, the skills "
                      "granted to asks and the named MCP servers, about "
                      "26 percent cheaper.")),
    ),
    # Originator request e7284d9a (2026-12-20), answer to question 440
    # ("Bring music to the new dashboard", "ia as a web lab"): the React
    # voice page plugs voice-music.js into the engine under T1; under C
    # the five music tools answer "not available in this view".
    Flag(
        key="voice-music-react",
        title="Voice music on the new dashboard",
        description="Let the Overseer play named pieces of music on calls "
                    "made from the new dashboard (T1), or answer that music "
                    "is not available there (C).",
        treatments=(("C", "No music"), ("T1", "Music on")),
        notes=(("C", "The music tools answer that music is not available "
                     "in this view."),
               ("T1", "The Overseer can play, pause, resume and stop a named "
                      "piece. It pauses while anyone talks. A Stop music "
                      "control shows while a piece is loaded.")),
    ),
    # Originator request 3f756e2d (2026-12-21, voice ask 8f0a9397): in the
    # iPhone app, music from another app keeps playing in stereo during an
    # Overseer call. Read by the React voice page (store.ts), which tells
    # the app's ReflectAudio plugin; a browser and an older app ignore it.
    Flag(
        key="voice-keep-music",
        title="Keep your music playing on calls",
        description="In the iPhone app, keep music from another app "
                    "playing in stereo during an Overseer call, quieter "
                    "while the Overseer talks (T1) or at full volume "
                    "(T2), or let the call take the phone's audio (C).",
        treatments=(("C", "Call takes the audio"),
                    ("T1", "Music ducks while the Overseer talks"),
                    ("T2", "Music plays at full volume")),
        notes=(("C", "Music from another app stops while the call runs "
                     "and resumes when it ends."),
               ("T1", "Music from another app keeps playing, in stereo "
                      "over Bluetooth and CarPlay, and is turned down "
                      "while the Overseer talks. Uses the phone's own "
                      "microphone, not the car's or the headset's."),
               ("T2", "Music from another app keeps playing at full "
                      "volume under the Overseer. Uses the phone's own "
                      "microphone, not the car's or the headset's.")),
    ),
    # Originator, voice call 2026-12-21 (ask 16717cbd) and 2026-12-22:
    # every open Overseer pane shows the same conversation and call state
    # as the pane that runs the call (design.overseer-multi-pane-call-sync).
    # Read by GET /voice/live, GET /voice/context and POST /voice/text.
    Flag(
        key="voice-multi-pane",
        title="Every Overseer pane follows the call",
        description="Let every open Overseer pane (another tab, another "
                    "device) show the same conversation as the pane that "
                    "runs the call (T1), or let each pane show only its own "
                    "(C).",
        treatments=(("C", "Each pane shows its own call"),
                    ("T1", "Every pane follows the call")),
        notes=(("C", "A second tab shows ask results but not the spoken or "
                     "typed conversation."),
               ("T1", "Every open pane reads the conversation from the "
                      "server about every second and a half, so a line "
                      "typed or spoken in one pane shows in the others.")),
    ),
    # Originator, voice call 2026-12-21 (ask b0b23033, answer to question
    # 447): "never stop the music and just decrease the volume when you
    # or I are talking". Under T1 voice-music.js ducks its gain while
    # either speaker talks; under C it pauses, as it did before.
    Flag(
        key="voice-music-duck",
        title="Music ducks while anyone talks",
        description="Keep the music playing at a lower volume while you or "
                    "the Overseer talk (T1), or pause it while anyone talks "
                    "as before (C).",
        treatments=(("C", "Pause while talking"), ("T1", "Lower the volume")),
        notes=(("C", "The music fades out while either of you talks and "
                     "comes back when you are both quiet."),
               ("T1", "The music never pauses for talk: it drops to about "
                      "40 percent of its level while either of you talks "
                      "and rises again when you are both quiet.")),
    ),
    # Originator request 9f43565e (2026-12-21, voice call): "let's say I
    # wanna make 'go to' a keyword, so that I could just be talking to you
    # and I could say, 'Go to threads.'" Under T1 a spoken line that starts
    # "go to <page>" opens that dashboard page at once and the call goes
    # on, and the Overseer has a go_to_page tool for looser wording
    # (voice_goto.py, voice-goto.js). Under C neither does anything. On
    # for the originator's account only, by a per-user override.
    Flag(
        key="voice-go-to",
        title="Go to a page by voice",
        description="Say \"go to threads\" during an Overseer call and the "
                    "dashboard opens that page while the call keeps going "
                    "(T1), or leave pages to taps as they are (C).",
        treatments=(("C", "Pages open by tap"), ("T1", "Go to <page> by voice")),
        notes=(("C", "Saying go to a page does nothing special; the "
                     "Overseer answers as it would any other line."),
               ("T1", "A line that starts with go to and a page name opens "
                      "that page at once, with no reply from the "
                      "Overseer. Looser wording such as take me to my "
                      "inbox works through the Overseer, who says "
                      "Opening and the page. The call, mic, music and "
                      "transcript carry on.")),
    ),
    # Threads MVP T4 (originator, voice, 2026-12-21): "I approve the
    # action language spec, so let's build the Threads MVP." Under T1 the
    # words after "go to <page>" and the verbs show, filter, clear, open,
    # close, next and previous change the page in view with no model
    # turn, and the Overseer has the page_do tool and its prompt rule
    # (voice_goto.py, dashboard-ui/src/shell/go-resolve.ts). Under C
    # nothing new reaches the prompt and page_do answers unavailable. It
    # needs voice-go-to T1. On for the originator's account only.
    Flag(
        key="voice-page-actions",
        title="Change a page by voice",
        description="Say \"go show threads waiting on me\" or \"go open "
                    "e4be\" during an Overseer call and the page changes "
                    "while the call keeps going (T1), or leave the "
                    "words after a page name unread (C).",
        treatments=(("C", "Pages change by tap"), ("T1", "Go show, filter, open")),
        notes=(("C", "Saying go show or go open does nothing special; "
                     "the Overseer answers as it would any other line."),
               ("T1", "A line that starts with go and show, filter, "
                      "clear, open, close, next or previous changes the "
                      "page in view at once. Needs the go-to flag on T1. "
                      "Nothing is written by voice: pinning stays on "
                      "the card.")),
    ),
    # Originator request 0aa66032 (2026-12-21, voice): say "at reflect" on
    # an Overseer call and the page, not the Overseer's model, sends the
    # line to Reflect chat, mutes the Overseer for that turn and plays the
    # "Acknowledged." clip in Reflect's voice
    # (design.spoken-reflect-on-calls~396ae004). Under T1 Reflect's
    # replies to a spoken line are also read aloud (request 3e05ca5b). The
    # page reads the treatment from the /voice/session answer. On for the
    # originator's account only, by a per-user override.
    Flag(
        key="voice-spoken-reflect",
        title="Say at reflect on a call",
        description="Say \"at reflect\" and a line during an Overseer call "
                    "and it goes to reflect, not the Overseer. The arm sets "
                    "what reflect says back: nothing (C), an Acknowledged "
                    "clip and one or two spoken lines (T1), the clip and "
                    "the whole answer read aloud (T2), or the clip alone "
                    "(T3).",
        treatments=(("C", "Routed, nothing spoken"),
                    ("T1", "Acknowledged and a brief reply"),
                    ("T2", "Acknowledged and the full reply"),
                    ("T3", "Acknowledged only")),
        notes=(("C", "A line that starts with at reflect goes to reflect "
                     "chat and the Overseer is muted for that turn. "
                     "Nothing is spoken, not even the Acknowledged clip."),
               ("T1", "As C, then an Acknowledged clip in reflect's voice "
                      "and, when the answer lands, up to two spoken lines "
                      "that sum it up."),
               ("T2", "As T1, but reflect's whole answer is rewritten for "
                      "listening and read aloud; talking over it stops "
                      "it."),
               ("T3", "As C, then the Acknowledged clip in reflect's "
                      "voice and nothing more: no spoken reply, brief or "
                      "full, and no chime. The answer shows in reflect "
                      "chat.")),
    ),
    # Originator request 39f5ec86 (2026-12-21, voice): the Overseer sees the
    # reflect chat during a call. Under T1 each exchange with reflect (the
    # originator's line and reflect's reply text, cut at 4,000 characters)
    # goes to the Overseer's model as a background note that starts no turn,
    # and a call starts with the exchanges from the last six hours it has
    # not seen (reflect_feed.py, voice-reflect-feed.js). On for the
    # originator's account only, by a per-user override.
    Flag(
        key="voice-reflect-to-overseer",
        title="Overseer sees the reflect chat",
        description="On a call, the Overseer sees what you say to reflect "
                    "and what reflect answers, as background it does not "
                    "speak, so it can tell you what reflect said when you "
                    "ask.",
        treatments=(("C", "Overseer sees only that a line went to reflect"),
                    ("T1", "Overseer sees the reflect chat"),
                    ("T2", "Overseer is told each reflect reply, like an ask update")),
        notes=(("C", "A line to reflect reaches the Overseer only as a "
                     "note that it went to reflect."),
               ("T1", "Each exchange with reflect reaches the Overseer as "
                      "a silent note: your line and reflect's reply, cut "
                      "at 4,000 characters. A call starts with the "
                      "exchanges of the last six hours it has not seen."),
               ("T2", "As T1 for the catch-up at a call's start. Then "
                      "each reflect reply waits for a pause in the call, "
                      "like an ask update, and goes to the Overseer as a "
                      "turn. When reflect's own spoken line already "
                      "played, the Overseer says nothing or one short "
                      "line of what is new; when it did not (a typed "
                      "line, or only the Acknowledged clip), it tells "
                      "you the reply. Lines reflect answered together "
                      "make one message.")),
    ),
    # Originator request 761aa85a and its addendum (2026-12-20): Haiku
    # writes the push body; the title stays the one code chooses. Under C
    # a push is today's text. The push path reads this flag
    # (agent/lib/push_summary.py), not the page.
    Flag(
        key="push-haiku-summary",
        title="Push summaries",
        description="Have Haiku write a short push body from the whole "
                    "report, ask result or track update (T1), or send "
                    "the text itself, as long as a push allows (C).",
        treatments=(("C", "Full text"), ("T1", "Haiku summary")),
        notes=(("C", "A push shows the text itself, up to the push limit."),
               ("T1", "The title is the usual one. The body is a short "
                      "summary of the main point written by Haiku. If "
                      "Haiku is slow or fails, the text itself is sent.")),
    ),
    # Originator request 42eb3207 (2026-12-20): the planner chooses a
    # wake's model from the track's ladder. Shipped OFF. A box-wide
    # switch read by the wake at start (agent/lib/wake_model_pick.py),
    # not a per-user page setting: set REFLECT_WL_PLANNER_WAKE_MODEL=T1
    # in agent/runtime/reflect.env to turn it on. Under C every pick is
    # logged and the track's configured model is kept.
    # Page size of the reflect chat (design running-context-page-final,
    # "The page-size weblab"). Box-wide: the chat is one session for the
    # box. Set REFLECT_WL_REFLECT_CHAT_PAGE_SIZE in agent/runtime/reflect.env.
    # The page budget P moves the restart threshold with it (R = P + 150,000)
    # and scales the windows (voice_ask_page.settings_for). Voice-ask forks
    # always build the control page.
    Flag(
        key="reflect-chat-page-size",
        title="reflect chat page size",
        description="How large a page the reflect chat starts each session "
                    "from: the control size, 50,000 tokens (C), or 200,000 "
                    "(T1), 500,000 (T2) or 800,000 (T3). The chat restarts "
                    "at the page size plus 150,000 tokens. Voice-ask forks "
                    "are not affected. A size the model refuses falls back "
                    "to C.",
        box_only=True,
        treatments=(("C", "50k page (control)"),
                    ("T1", "200k page"),
                    ("T2", "500k page"),
                    ("T3", "800k page")),
        notes=(("C", "Page 50,000 tokens; restart at 200,000; 20 recent "
                     "asks and 20 chat exchanges whole; running context "
                     "12,000; results cut at 4,000 characters. Needs a "
                     "window of 200,000 (today)."),
               ("T1", "Page 200,000; restart at 350,000; 91 asks and 91 "
                      "chat exchanges whole; running context 48,000; "
                      "results cut at 8,000. Start context about 320,000, "
                      "so it needs a window above 200,000."),
               ("T2", "Page 500,000; restart at 650,000; 234 asks and 234 "
                      "chat exchanges whole; running context 120,000; "
                      "results cut at 8,000. Start context about 620,000, "
                      "so it needs a window above 200,000."),
               ("T3", "Page 800,000; restart at 950,000; 377 asks and 377 "
                      "chat exchanges whole; running context 192,000; "
                      "results cut at 8,000. Start context about 920,000, "
                      "so it needs a window of 1,000,000.")),
    ),
    Flag(
        key="planner-wake-model",
        title="Planner-chosen wake models",
        description="Let the planner pick each wake's model from the "
                    "track's ladder, Haiku 4.5, Sonnet 5.5 or Opus 5.5, "
                    "one rung from the last wake (T1), or keep each "
                    "track's configured model and only log what the "
                    "planner would have picked (C).",
        box_only=True,
        treatments=(("C", "Configured model, picks logged"),
                    ("T1", "Planner picks the model")),
        notes=(("C", "Wakes run on the model in the track's config. The "
                     "planner's pick is written to the event log and "
                     "nothing more."),
               ("T1", "The pick becomes the wake's model, one rung from "
                      "the previous pick, inside the track's floor and "
                      "ceiling. Every pick is still logged.")),
    ),
    # Originator answer 758 rb (voice, 2026-12-24): "a look_at_page tool
    # renders the visible tab to an image in the browser, the server sends
    # it with your spoken question to a vision model, and the Overseer
    # speaks the description" (voice_look.py). On for the originator's
    # account only, by a per-user override.
    Flag(
        key="voice-look-at-page",
        title="Look at the page",
        description="Ask the Overseer \"what's on the page\" or \"read "
                    "the page\" and it looks at a picture of the screen and "
                    "says what is there (T1), or it only knows the rows a "
                    "page lists (C).",
        treatments=(("C", "The Overseer sees row labels"),
                    ("T1", "The Overseer can look at the page")),
        notes=(("C", "No picture of the screen is made or sent."),
               ("T1", "When you ask about what you see, the dashboard tab "
                      "you used last draws itself and one model call "
                      "describes it, up to 1 US dollar a day. The picture "
                      "is not stored.")),
    ),
    # Originator directive 2581fb83 (2026-12-28): "a weblab that has a
    # transcript mount so I can read the transcript while my phone is
    # locked". A lock screen trial, on for the originator's account only.
    Flag(
        key="voice-transcript-live-activity",
        title="Transcript on the lock screen",
        description="Whether the iPhone call's Live Activity on the lock "
                    "screen shows the latest lines of the call, yours and "
                    "the Overseer's (T1), or only the call's buttons (C).",
        treatments=(("C", "Buttons and timer only"),
                    ("T1", "Latest transcript lines too")),
        notes=(("C", "The card is unchanged."),
               ("T1", "The last lines of the call show under the buttons on "
                      "the lock screen. Needs an iPhone app build that "
                      "draws them; reopen the app after changing this.")),
    ),
    # Question 1026 (originator answer xg, 2026-12-27): the track pane
    # gets its own collapsible weblab, default off
    # (design.collapsible-track-pane~97b5cca8). The gate writes the
    # treatment on the SPA document (ui_gate.apply_collapsible_pane);
    # the app reads it there and keeps the choice in the browser's
    # localStorage (reflect.trackPane.collapsed). No server write.
    Flag(
        key="collapsible-track-pane",
        title="Collapsible track pane",
        description="Whether the track pane beside the page can be "
                    "collapsed to a small expand button (T1) or always "
                    "stands where the window is wide enough (C).",
        treatments=(("C", "The pane always stands"), ("T1", "The pane can collapse")),
        notes=(("C", "No collapse control is drawn."),
               ("T1", "A button at the pane's top hides it; a button at "
                      "the page's left edge brings it back. The choice "
                      "is kept in this browser and holds across every page "
                      "that draws a track pane: Tracks, Threads, Asks, "
                      "Questions, Plans and Action Items.")),
    ),
    # Tracks view, merged, behind a weblab (design.tracks-unified-view~9c2567fa
    # 11.1, unit U20). The gate writes the user's treatment on the SPA
    # document (ui_gate.apply_tracks_view); the app reads it through
    # shell/tracks-view.ts (tracksViewArm, tracksViewOn). No box default
    # and no override are written by U20; U15 pins T1 to the originator's
    # account when its walk passes. Until U26 lands, T2 draws what T1 draws.
    # Question 979 (originator answer hp, 2026-12-28): a Directives page as
    # the first row under Tracks. "Restart waits for your OK", so it ships
    # behind this flag. The gate writes data-directives="T1" on the SPA
    # document (ui_gate.apply_directives); shell/directives-flag.ts reads it.
    # Dashboard update path U6 (design.dashboard-update-path~52dd6bad). The
    # gate writes data-live-events="T1" on the SPA document
    # (ui_gate.apply_live_events); lib/live-events.ts reads it.
    Flag(
        key="dash-live-events",
        title="Live list updates",
        description="Whether list pages learn of a change from the server "
                    "over one socket and refetch at once (T1), or poll "
                    "every 10 seconds (C).",
        treatments=(("C", "Poll every 10 seconds"), ("T1", "Refetch on a change notice")),
        notes=(("C", "No socket is opened."),
               ("T1", "Lists refetch within seconds of a change and poll "
                      "every 60 seconds; with the socket closed they poll "
                      "every 10 seconds again.")),
    ),
    Flag(
        key="dash-directives",
        title="Directives page",
        description="A Directives page under Tracks that lists unsent "
                    "drafts and the directives sent, picked up and done, "
                    "with the drafts also counted on the Inbox badge (T1). "
                    "C shows neither.",
        treatments=(("C", "No Directives page"), ("T1", "Directives page")),
        notes=(("C", "The sidebar, Go and the Inbox badge are unchanged."),
               ("T1", "Directives is the first row under Tracks and a page "
                      "of Go. The Inbox badge adds the unsent drafts.")),
    ),
    Flag(
        key="dash-tracks-view",
        title="Tracks view",
        description="One merged Tracks view for any selection of tracks, "
                    "with the same 14 tabs on every selection (T1 with "
                    "the track pane, T2 without it), or today's track "
                    "pages and filtered lists (C).",
        treatments=(("C", "Track pages and filtered lists"),
                    ("T1", "One merged view, with the track pane"),
                    ("T2", "One merged view, without the track pane")),
        notes=(("C", "One track is its own page; several tracks are the "
                     "six filtered lists: Tracks, Wakes, Commitments, "
                     "Inbox, Reports, Channels."),
               ("T1", "One Tracks view carries every selection, with the "
                      "track pane beside it and the same 14 tabs on "
                      "every selection."),
               ("T2", "The same merged view without the track pane; the "
                      "selection changes through the head's picker.")),
    ),
    Flag(
        key="tour",
        title="Tour mode page",
        description="A /tour page that follows one running wake, with a "
                    "control room and a view of its code and commands "
                    "(T1), for this instance's owner only. C has no page.",
        treatments=(("C", "No tour page"), ("T1", "Tour page at /tour")),
        notes=(("C", "/tour says Not found."),
               ("T1", "/tour follows running wakes. It has no sidebar "
                      "row.")),
    ),
)

_BY_KEY = {f.key: f for f in FLAGS}


def get_flag(key: str) -> Flag | None:
    return _BY_KEY.get(_norm_key(key))


def _norm_key(key: str) -> str:
    return key.strip().lower().replace("_", "-")


def _norm_treatment(flag: Flag, value: str) -> str | None:
    v = value.strip().upper()
    return v if v in flag.treatment_keys else None


# ── ?wl= parser ──────────────────────────────────────────────────────────

# Values that clear the user's override (fall back to the box default).
CLEAR_WORDS = frozenset({"default", "clear", "reset"})


def parse_wl(raw: str) -> dict[str, str | None]:
    """Parse ``flag:T1,other:T2`` into {flag: treatment}.

    ``flag=T1`` works too. Flag keys are case-insensitive and ``_`` reads
    as ``-``. Treatments are case-insensitive. A value of ``default``
    maps to None (clear the override). Unknown flags and unknown
    treatments are dropped; a later pair for the same flag wins.
    """
    out: dict[str, str | None] = {}
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^([^:=]+)[:=](.+)$", part)
        if not m:
            continue
        flag = get_flag(m.group(1))
        if flag is None:
            continue
        val = m.group(2).strip()
        if val.lower() in CLEAR_WORDS:
            out[flag.key] = None
            continue
        t = _norm_treatment(flag, val)
        if t is not None:
            out[flag.key] = t
    return out


def strip_wl(query_string: str) -> str:
    """Return the query string with every ``wl`` parameter removed."""
    pairs = [(k, v) for k, v in parse_qsl(query_string, keep_blank_values=True) if k != "wl"]
    return urlencode(pairs)


# ── box defaults (reflect.env) ───────────────────────────────────────────

def box_default(root: Path, key: str) -> str:
    """The box's default treatment for a flag.

    REFLECT_WL_<KEY> in the one precedence order (agent/lib/reflect_env.py):
    the process environment, then agent/runtime/reflect.env. The file is
    read on every call (cached by mtime), so an edit there applies without
    a dashboard restart. An unset or invalid value gives the flag's code
    default (``Flag.default``: C, or T1 for dash-react).
    """
    flag = get_flag(key)
    if flag is None:
        return CONTROL
    raw = reflect_env.get(flag.env_var, global_path=reflect_env.global_file(root))
    return _norm_treatment(flag, raw or "") or flag.default


# ── per-user overrides ───────────────────────────────────────────────────

_lock = threading.Lock()


def overrides_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "dashboard-weblabs.json"


def _user_key(email: str) -> str:
    return email.strip().lower()


def _load(root: Path) -> dict:
    try:
        data = json.loads(overrides_path(root).read_text())
    except (OSError, ValueError):
        return {"users": {}}
    if not isinstance(data, dict) or not isinstance(data.get("users"), dict):
        return {"users": {}}
    return data


def _save(root: Path, data: dict) -> None:
    write_json_atomic(overrides_path(root), data)


def user_overrides(root: Path, email: str | None) -> dict[str, str]:
    """This user's valid overrides, {flag: treatment}."""
    if not email:
        return {}
    raw = _load(root)["users"].get(_user_key(email), {})
    out: dict[str, str] = {}
    if isinstance(raw, dict):
        for k, v in raw.items():
            flag = get_flag(k)
            if flag and isinstance(v, str) and _norm_treatment(flag, v):
                out[flag.key] = _norm_treatment(flag, v)  # type: ignore[assignment]
    return out


def set_overrides(root: Path, email: str, changes: dict[str, str | None]) -> dict[str, str]:
    """Apply {flag: treatment or None}; None removes the override.

    Unknown flags and treatments are ignored. Returns the user's
    overrides after the change.
    """
    if not email:
        return {}
    uk = _user_key(email)
    with _lock:
        data = _load(root)
        cur = data["users"].get(uk)
        cur = dict(cur) if isinstance(cur, dict) else {}
        for k, v in changes.items():
            flag = get_flag(k)
            if flag is None:
                continue
            if v is None:
                cur.pop(flag.key, None)
                continue
            t = _norm_treatment(flag, v)
            if t is not None:
                cur[flag.key] = t
        if cur:
            data["users"][uk] = cur
        else:
            data["users"].pop(uk, None)
        _save(root, data)
    return user_overrides(root, email)


def clear_user(root: Path, email: str) -> bool:
    """Remove every override stored for this user. True if any was stored."""
    if not email:
        return False
    uk = _user_key(email)
    with _lock:
        data = _load(root)
        if uk not in data["users"]:
            return False
        del data["users"][uk]
        _save(root, data)
    return True


# ── the one lookup ───────────────────────────────────────────────────────

def treatment(root: Path, email: str | None, key: str) -> str:
    """Which treatment this user gets for a flag.

    User override, then the reflect.env box default, then the flag's
    code default. Unknown flags are C.
    """
    flag = get_flag(key)
    if flag is None:
        return CONTROL
    ov = user_overrides(root, email).get(flag.key)
    if ov:
        return ov
    return box_default(root, flag.key)


# ── ?wl= middleware ──────────────────────────────────────────────────────

class WlQueryMiddleware:
    """Apply ``?wl=`` on any GET/HEAD route, then redirect without it.

    ``email_fn(request)`` returns the logged-in email or None. When no
    one is logged in the request passes through untouched; the login
    redirect keeps the query in ``next`` so it applies after login.
    """

    def __init__(self, app, root_fn, email_fn):
        self.app = app
        self.root_fn = root_fn
        self.email_fn = email_fn

    async def __call__(self, scope, receive, send):
        if (scope.get("type") != "http"
                or scope.get("method") not in ("GET", "HEAD")
                or b"wl=" not in scope.get("query_string", b"")
                # /api/v1 never redirects (React migration design 5.1).
                or scope.get("path", "").startswith("/api/v1")):
            await self.app(scope, receive, send)
            return
        from starlette.requests import Request
        from starlette.responses import RedirectResponse

        req = Request(scope)
        raw_values = req.query_params.getlist("wl")
        if not raw_values:
            await self.app(scope, receive, send)
            return
        email = self.email_fn(req)
        if not email:
            await self.app(scope, receive, send)
            return
        changes: dict[str, str | None] = {}
        for raw in raw_values:
            changes.update(parse_wl(raw))
        if changes:
            set_overrides(self.root_fn(), email, changes)
        rest = strip_wl(scope.get("query_string", b"").decode("latin-1"))
        raw_path = scope.get("raw_path")
        path = raw_path.decode("latin-1") if raw_path else scope.get("path", "/")
        # One leading slash only: "//host/x" would redirect off-site.
        target = "/" + path.lstrip("/\\")
        if rest:
            target += "?" + rest
        resp = RedirectResponse(target, status_code=303,
                                headers={"Cache-Control": "no-store"})
        await resp(scope, receive, send)
