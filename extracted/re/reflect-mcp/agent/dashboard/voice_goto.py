# @scry.entry
# id: code.voice-go-to~40f76549
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:voice", "voice", "topic:overseer", "overseer",
#        "topic:navigation", "navigation", "topic:weblab", "weblab",
#        "voice-go-to", "go-to", "go_to_page", "scope:dashboard",
#        "dashboard"]
# summary: >
#   The server side of weblab voice-go-to: "go to <page>" said during an
#   Overseer call opens that dashboard page and the call goes on
#   (originator request 9f43565e, 2026-12-21). mode() reads the user's
#   treatment (C or T1), PROMPT is the one Go-to rule section that goes
#   into the Overseer's prompt under T1 (stay silent when the page opens
#   by itself; call go_to_page for looser wording), and with_rule()
#   appends it. The go_to_page tool is in voice_tools.TOOLS and runs in
#   the page; under C it answers unavailable and the rule is not in the
#   prompt. The exact-phrase listener is voice-goto.js in the page.
#   Also: go to threads by voice, voice navigation, open a page by
#   voice, Go-to rule, go_to_page tool, voice_go_to in the session
#   answer, trigger phrase go to, page name list.
# rationale: >
#   Keeps the weblab lookup and the prompt rule for voice navigation in
#   one place that every provider path (ElevenLabs prompt override,
#   Gemini Live spec) uses, so a user on C gets the prompt as before.
# applies: >
#   changing the Go-to rule, adding a dashboard page the Overseer may
#   open, changing who gets voice navigation, building page actions on
#   top of go_to_page
# seeded_questions:
#   - "Where is the weblab voice-go-to read?"
#   - "What does the Overseer do when I say go to threads?"
#   - "Which pages does the Go-to rule list?"
#   - "voice go to prompt rule skip_turn"
# @scry.entry.end
"""Voice navigation for the Overseer: weblab voice-go-to."""

from __future__ import annotations

from typing import Optional

FLAG = "voice-go-to"
ACTIONS_FLAG = "voice-page-actions"
TRACKS_FLAG = "dash-tracks-view"

# The pages the rule names, as the dashboard's Go sheet labels them
# (dashboard-ui/src/shell/sections.ts, minus Voice). A test checks the
# list against that file.
PAGES = ("Threads", "Tracks", "Directives", "Wakes", "Commitments", "Action Items",
         "Asks", "Plans", "Questions", "Reports", "Channels", "Inbox", "Explorer", "Drops",
         "Drop secret", "Analytics", "Insights", "Benchmarks", "Settings")

PROMPT = """\
Go-to rule: the dashboard opens a page by itself when the originator's \
words start with "go to" and a page name, such as "go to threads" or \
"go to the inbox page". When that happens, call skip_turn and say \
nothing: the page has already changed and the call goes on. When words \
follow the page name ("go to threads and filter for done only"), do not \
stay silent: call go_to_page with the page and those words in request, \
and say only the say text it returns, which tells the originator what \
could not be done. For looser \
wording that asks to open or show a page ("take me to my inbox", "open \
the reports", "show me the wakes"), call go_to_page with the page and, \
in request, any other words the originator said about it ("only the \
blocked ones"), then say only the say text it returns. The pages are: \
%s. Files is the Explorer page. If the originator names a page that is \
not in the list, say so and do not call the tool. When the originator \
asks to go back ("go back", "back", "previous page", "the last page"), \
call go_back and say only the say text it returns: the dashboard has usually stepped back already, and \
the tool does not step twice for one line. If it says there is no \
earlier page, say so. When the originator asks to go forward ("go \
forward", "forward", "next page"), call go_forward and say only the \
say text it returns; it undoes a go back, and the dashboard has \
usually stepped already. If it says there is no later page, say so. \
When the originator asks to open or close the chat or the Overseer, call \
chat_panel; when a line starts with "scroll", call scroll_page (with the \
area list, content or outline when they name one). A scroll line never \
turns a page: never call page_do with next or previous for it. A list's \
page turns only on "next page", "previous page", "older", "newer", "go \
next" or "go previous". Say only the say text each returns. The dashboard has usually done it already, neither \
tool does it twice for one line, and neither line is ever an ask for \
reflect. "Go to" followed by \
anything else ("go to the store", "go to sleep") is ordinary talk: \
answer it as you would any other line.\
""" % ", ".join(PAGES)


# The page action rule (weblab voice-page-actions, Threads MVP T4). The
# dashboard runs "go <verb> ..." itself; the Overseer learns what to say
# from page_do, and the one sentence for looser wording says when to call
# it. The Threads filters are listed so it can name them. No go verb
# writes data: pinning stays on the card's Pin button (rule R3).
ACTIONS_PROMPT = """\
Page-actions rule: the dashboard also runs these spoken commands itself \
when the originator's words start with "go" and then open, select (or preview, which is the verb select), show, filter, \
clear, close, next, previous, try again or reload, such as "go show \
threads waiting on me", "go open e4be", "go next", "go close" or "go try \
again" (the verb is retry; it asks a failed read again). When that \
happens, call page_do with the verb and the words after it in rest, and say only the \
say text it returns; when the say text is empty, call skip_turn and say \
nothing. A reload ends the call, so voice never reloads: say the say text \
that page_do returns for it. "Go ahead" and "go on" are ordinary talk. For looser wording \
that asks to change what a page shows or to open something on it ("take \
me to the blocked ones", "show me only what is waiting on me", "open \
the first one"), call page_do with the closest verb and the originator's \
words in rest, then say only the say text it returns. Threads can be \
filtered by state (open, waiting on you, working, blocked, done), by \
from me, and by track (a track's name, or the start of it, three letters \
or more), and Reports by track in the same way, by its Other tab, by search words (search for ...) and by date (last 7 days, this month, from one day to another), and Commitments by state (blocked, done, all), by what a blocked one waits on (originator, external, none), by track, by search words and by date in the same way. and Wakes by track, by status (running, finished, stopped early, no record), by search words and date, as a timeline with its range, and paged with go next. Directives by tab (draft, sent, picked up, done, all), by track and by search words, paged with go next, and go open a directive by its position or a word of its title. On a wake page, show log, queue or report picks that tab. Files goes to a folder or file by its path (go to files agent slash docs), to a line (show line 40), shows raw Markdown, and finds in the tree (filter find notes); go open opens an entry of the folder, or a drop on Drops. On a thread page, show message, commitment, wakes or report picks that step. On Tracks, show paused or never switches the group, open a track's name goes to that track's page, and select a track's name opens its side panel (on a phone it goes to the page); on a track's page, show inbox, threads, followups or the other tabs switch the tab, and stuck, from me and timeline set its chips and view. Analytics by range (last hour to last month, all time, or two days), view, track and measure. The Inbox can be filtered by sender (a track), by type (report, request, readback, decision, deploy request), blocked only, and blocked on you (the blocked ones that need the user: "go filter blocked on you", "blocked on me"), and a message opened by a word of its subject. Channels by channel or post (go open beta, go open post 1), by track and by search words. On any page, "go show notifications" opens the notifications sheet and "go close" shuts it while it is open. Benchmarks by model (opus), category, version, track and mixed, sorted by a column. Settings by search words only (go filter search for ...); voice never changes a setting. To open a document by what it is about ("open the document about the page actions audit"), call find_document with those words, then call page_do with verb open and the path of the best candidate as rest; the Files page opens it from any page. A line that starts with open, go open, pull up or show me and names a document is always this, never ask_reflect, even after "no" and even when an ask on the same topic is running. When two candidates could both be right, say their titles and ask which. Never say a scry ID or a path aloud; say the title. A web address (https://...) is never opened with page_do: call post_link with it. Pinning is done with the Pin button on the card: say so, and \
never try to pin by voice.\
"""


# The selection lines of the merged Tracks view (tracks-view U28, design
# 7.3). The page reads them from page_do; this tells the Overseer to pass
# them on. It rides on the Page-actions rule, under weblab dash-tracks-view.
TRACKS_PROMPT = """\
Tracks-selection rule: on the Tracks page, five kinds of line change which \
tracks show: "add architect", "remove architect", "only architect", \
"compare main and architect" and "all tracks". For such a line, with or \
without "go" in front, call page_do with verb filter and the whole line, \
first word included, in rest (rest "add architect"), then say only the say \
text it returns.\
"""


def mode(root, user: Optional[str]) -> str:
    """This user's treatment of weblab voice-go-to: C or T1."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(root, user, FLAG)
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def actions_mode(root, user: Optional[str]) -> str:
    """This user's treatment of weblab voice-page-actions: C or T1."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(root, user, ACTIONS_FLAG)
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return "T1" if t == "T1" else "C"


def tracks_mode(root, user: Optional[str]) -> str:
    """This user's treatment of weblab dash-tracks-view: C, T1 or T2."""
    from agent.dashboard import weblab  # noqa: PLC0415
    try:
        t = weblab.treatment(root, user, TRACKS_FLAG)
    except Exception:  # noqa: BLE001 — a broken overrides file means off
        return "C"
    return t if t in ("T1", "T2") else "C"


def with_rule(prompt: str, goto: str, actions: str = "C",
              tracks: str = "C") -> str:
    """The Overseer prompt for a call under these treatments of the
    weblabs. Page actions ride on go-to: they need its navigator. The
    Tracks selection lines ride on page actions: they go through page_do."""
    if goto != "T1":
        return prompt
    out = prompt.rstrip() + "\n\n" + PROMPT
    if actions == "T1":
        out += "\n\n" + ACTIONS_PROMPT
        if tracks in ("T1", "T2"):
            out += "\n\n" + TRACKS_PROMPT
    return out
