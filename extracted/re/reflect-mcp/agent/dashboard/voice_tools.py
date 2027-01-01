# @scry.entry
# id: code.voice-tools~9d476336
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:voice-tools"
#   - "voice-tools"
#   - "tool-registry"
#   - "topic:voice-provider"
#   - "voice-provider"
#   - "scope:dashboard"
#   - "dashboard"
# summary: >
#   The one list of the /voice Overseer's tools. Each entry has a name, a
#   description, a JSON schema for its arguments, and runs_on: "page"
#   (the browser runs it) or "server" (the dashboard server runs it).
#   ask_reflect, list_reflect_asks, add_to_reflect_ask, dashboard_help, now,
#   claude_limits, box_status, wake_brief, running_wakes, channel_info, track_config, list_activity, read, mark_read,
#   list_open_questions, show_question, answer_question, withdraw_question
#   and check_already_answered run on the
#   server; music, hold, resume and web_search run in the page. A provider module turns the
#   list into its own format: voice_providers/elevenlabs.py makes page
#   tools into client tools and server tools into webhook tools, and
#   falls back to client tools when the server has no public address or
#   the page did not ask for server tools. Also: voice tool registry,
#   runs_on page server, Overseer tools list, ask_reflect,
#   list_reflect_asks, add_to_reflect_ask, addendum, dashboard_help,
#   list_activity, read, mark_read, play_music, hold, resume, web_search, client
#   tools, webhook tools, server tools, tool translator, read-back,
#   read_back_requested, does that make sense, go word,
#   check_already_answered, already answered.
# rationale: >
#   Phase P0 of design.voice-provider-adapter-layer~0d5ac8c5 asks for one
#   tool list in Python with a runs_on flag, so a second provider gets
#   the same tools from a translator and no tool is defined twice.
# applies: >
#   adding a tool to the /voice Overseer, changing a tool's description
#   or arguments, moving a tool between the page and the server, writing
#   a tool translator for a second voice provider
# seeded_questions:
#   - "Where are the /voice Overseer's tools defined?"
#   - "Which /voice tools run on the server?"
#   - "How do I add a tool to the Overseer?"
#   - "voice tool registry runs_on"
# implements: ["design.voice-provider-adapter-layer~0d5ac8c5#2"]
# @scry.entry.end
"""Tool registry for the /voice Overseer.

One list, provider-neutral. ``runs_on`` says where a tool is meant to
run. A provider's translator decides the wire format; see
``voice_providers.elevenlabs.tools_payload``. The routes that run the
server tools are in ``voice_server_tools``.

Every tool returns a value the Overseer reads, so a translator must ask
the provider to wait for it (ElevenLabs: ``expects_response``). Without
that the agent sees "Tool called successfully." for every call and
never the data.
"""
from __future__ import annotations

import re
from typing import Optional

from agent.dashboard import voice_channel_info as _channel_info
from agent.dashboard import voice_track_config as _track_config
from agent.dashboard import voice_find_doc as _find_doc
from agent.dashboard import voice_look as _look
from agent.dashboard import voice_images as _images
from agent.dashboard import voice_post_link as _post_link
from agent.lib.go_ahead import (  # the go words, shared with the CLI gate
    GO_WORD_RE, ORIGINATOR_LEAD_RE, YES_RE, originator_words)

PAGE, SERVER = "page", "server"

from agent.dashboard.voice_hypermock import TOOL as _HYPERMOCK  # noqa: E402

TOOLS: list[dict] = [
    {
        "name": "ask_reflect",
        "description": (
            "Hand a task or question to reflect (the substrate). "
            "Use this whenever the originator wants something done "
            "or looked up that requires real work. Each call starts "
            "an \"ask\"; refer to it as an ask, never a job. "
            "One call is one request: when the originator asks for "
            "several separate asks, or lists requests that do not "
            "depend on each other, call this once for each request, "
            "and never put several requests in one call (see the "
            "Separate asks rule). "
            "When the request belongs to an ask you already sent, "
            "call add_to_reflect_ask instead (see the Addendum rule). "
            "When the originator ends with a check such as \"does "
            "that make sense?\" or \"do you understand?\" and does "
            "not say to go ahead, keep that question in text: reflect "
            "then reads the request back and changes nothing until "
            "they confirm (see the Read-back rule). "
            "When the originator only asks a question you cannot "
            "answer with confidence, do not guess: call this at once with their question in their "
            "words and say you are asking reflect; never ask them "
            "first (see the Unsure rule). A plain instruction to ask, "
            "check or find out is called at once. "
            "The server may not start a new ask: it can treat the "
            "request as a repeat of an ask already sent, or add it to "
            "an earlier ask as an addendum. The answer's routed field "
            "says which: \"new\" (a new ask was started), \"repeat\" "
            "(nothing new was started) or \"added\" (added to an "
            "earlier ask). For repeat and added it also gives the "
            "earlier ask's ask_id and topic. When routed is repeat or "
            "added, say so to the originator out loud, for example "
            "\"I added that to the ask about X\"; the confirmation "
            "already says it, so speak it as given. "
            "It can instead answer {sent: false, ask_first: true, "
            "question}: reflect would have added the request to an "
            "earlier ask, so nothing was sent. Say the question, wait, "
            "and do what the answer's after field says. "
            "Returns {ask_id, routed, confirmation, read_back}, and "
            "for repeat and added also topic, routed_by and, when one "
            "was made, addendum_id."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": (
                        "The originator's own words for the request, "
                        "word for word where you can (filler left out), "
                        "starting \"The originator says:\" or \"The "
                        "originator asks:\". Keep every detail: each "
                        "thing asked for, hedges such as \"a few\" or "
                        "\"especially\", examples, names, numbers and "
                        "reasons. Not a summary; never narrow or "
                        "shorten the request (see the Ask wording rule). "
                        "The words of this one request only; another "
                        "request goes in its own call."
                    ),
                },
                "new_ask": {
                    "type": "boolean",
                    "description": (
                        "true when the originator says this is a new "
                        "ask, a separate ask or not an addendum, or "
                        "says an earlier answer filed it under the "
                        "wrong ask. A new ask is then started with no "
                        "routing. Leave it out otherwise."
                    ),
                },
                "new_ask_reason": {
                    "type": "string",
                    "description": (
                        "With new_ask true: the originator's words that "
                        "say it is new."
                    ),
                },
            },
            "required": ["text"],
        },
        "runs_on": SERVER,
    },
    {
        "name": "list_reflect_asks",
        "description": (
            "Return the ledger of the asks (each ask_reflect "
            "call) in this conversation: id, request text, status "
            "(pending/done/error/timeout/turn_limit/cancelled), "
            "result, and timestamps. An ask's addenda are listed under "
            "it. A finished ask is marked (unread) or (read) in the summary: "
            "(read) results were already given or opened. "
            "The list is short enough to read: running asks first, then "
            "unread ones, then the newest, each result cut to a few "
            "lines. The summary says how many asks are not shown and "
            "whether a result is cut. For the whole result of one ask "
            "pass ask_id; for the asks not shown pass offset. "
            "Call this BEFORE answering any "
            "question about an ask's status or what reflect returned. "
            "Returns {asks: [...], summary: string}, and total, shown and next_offset when asks are not shown."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ask_id": {
                    "type": "string",
                    "description": (
                        "The id of one ask or addendum, from the list or "
                        "the ask_reflect result. Gives its whole result. "
                        "Leave it out for the list."
                    ),
                },
                "offset": {
                    "type": "integer",
                    "description": (
                        "How many asks to skip, to see the ones the "
                        "last list did not show. Use the next_offset "
                        "the last answer gave. Leave it out for the "
                        "first page."
                    ),
                },
                "result_offset": {
                    "type": "integer",
                    "description": (
                        "With ask_id: the character to start the result "
                        "at, when a result is longer than one answer. "
                        "Use the nextResultOffset the last answer gave."
                    ),
                },
            },
            "required": [],
        },
        "runs_on": SERVER,
    },
    {
        "name": "add_to_reflect_ask",
        "description": (
            "Add an addendum to an ask you already sent with "
            "ask_reflect, so the same piece of work gets it. Use it "
            "when the originator adds to or changes an earlier request "
            "(see the Addendum rule). Works while the ask is running "
            "and after it has finished; a cancelled ask cannot take "
            "one. When the originator did not say to add it, the tool "
            "adds nothing and returns a question for you to say. "
            "Returns {added: true, ask_id, addendum_id, confirmation}, "
            "or {added: false, ask_first: true, question}, or "
            "{added: false, new_topic: true, reason} (send it with "
            "ask_reflect at once), or {added: false, reason}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ask_id": {
                    "type": "string",
                    "description": (
                        "The id of the ask to add to, from the "
                        "ask_reflect result or list_reflect_asks."
                    ),
                },
                "text": {
                    "type": "string",
                    "description": (
                        "What to add: the originator's own words, word "
                        "for word where you can, with every detail "
                        "kept. Not a summary (see the Ask wording rule)."
                    ),
                },
                "originator_asked_to_add": {
                    "type": "boolean",
                    "description": (
                        "true only when the originator said in their "
                        "own words, in this request, to add it to an "
                        "earlier ask (\"add that to the last ask\", "
                        "\"one more thing for that ask\"), or chose to "
                        "add it when you asked about this request. "
                        "An earlier yes does not carry over. false "
                        "when they did not say where it goes and you "
                        "judged that it belongs to this ask. A request "
                        "that could be done and accepted on its own "
                        "is a new ask: use ask_reflect, not this tool."
                    ),
                },
            },
            "required": ["ask_id", "text", "originator_asked_to_add"],
        },
        "runs_on": SERVER,
    },
    # The dashboard how-to guide (originator directive d9464687, Q279
    # hn, Q284 qz): every call returns the whole guide, which is capped
    # at 8,000 characters. The code is in dashboard_help.py.
    {
        "name": "dashboard_help",
        "description": (
            "Returns the full how-to guide for the reflect dashboard and "
            "voice page. Call it when the user asks how to do "
            "something, where something is, or what a page, tab or "
            "control means. Answer in your own words in a sentence or "
            "two; do not read the guide out. Not for live status: use "
            "list_reflect_asks, list_activity or ask_reflect for that. "
            "Returns {guide}."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "runs_on": SERVER,
    },
    # The current date and time (originator voice ask 2d46e050): the
    # connect note states the time once, so it goes stale in a long
    # call. The code is in voice_now.py.
    {
        "name": "now",
        "description": (
            "Returns the current date and time: the originator's local "
            "time (America/Phoenix unless their zone is known), UTC, "
            "the weekday and an ISO time. Call it BEFORE answering "
            "anything that depends on the current date or time, or on "
            "how long ago something happened (what time is it, what "
            "day is it, is that today, how long ago a wake or an ask "
            "started). Do not guess the time from the connect note or "
            "from earlier in the conversation. Returns {text, local, "
            "utc, weekday, iso, zone}."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "runs_on": SERVER,
    },
    # The Claude subscription's limits (page action audit U14): the
    # code is in voice_claude_limits.py.
    {
        "name": "claude_limits",
        "description": (
            "Returns how much of the Claude subscription's limits are "
            "used. Call it BEFORE answering how much of the weekly limit "
            "has been used, how much is left, when the limit resets, "
            "whether the five-hour window or extra usage is in play, or "
            "whether reflect is close to being rate limited. Read only. "
            "Say the figures from text in a sentence or two; if the "
            "reading is stale or missing, say so. Returns {text, state, "
            "weekly_percent, weekly_reset, five_hour_percent, "
            "five_hour_reset, extra_usage, extra_usage_percent, "
            "extra_usage_in_use, last_reading_age, zone}."
        ),
        "parameters": {
            "type": "object",
            "properties": {},
            "required": [],
        },
        "runs_on": SERVER,
    },
    # The health of the box reflect runs on (originator voice ask
    # 1088417b): the code is in voice_box_status.py.
    {
        "name": "box_status",
        "description": (
            "Returns the health of the box reflect runs on: CPU use, load "
            "average and core count, memory and swap, disk space, how many "
            "wakes are running and whether the dispatcher is holding new "
            "wakes because of load. Use THIS tool, never ask_reflect, when "
            "the originator asks about CPU, load, memory or disk, asks is "
            "the box busy, or asks why aren't wakes starting. Set processes "
            "true only when they ask what is using the CPU. Read only: it "
            "cannot stop or restart anything. Answers in a second. Say the "
            "figures from text in a sentence or two. Returns {text, load, "
            "cores, cpu_percent, steal_percent, memory, swap, disks, "
            "load_gate, running_wakes, processes?}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "processes": {
                    "type": "boolean",
                    "description": ("True to name the busiest processes. "
                                    "Only when the originator asks what "
                                    "is using the CPU."),
                },
            },
            "required": [],
        },
        "runs_on": SERVER,
    },
    # A quick mock from one Haiku call (reflect hypermock, question 944):
    # the code is in voice_hypermock.py.
    {**_HYPERMOCK, "runs_on": SERVER},
    # What started a wake and what it sent (page action audit U15): the
    # code is in voice_wake_brief.py.
    {
        "name": "wake_brief",
        "description": (
            "Returns what started a wake, what it sent and what it did: "
            "the subjects of the messages that started it, the messages "
            "it sent, its focus, its summary (the latest progress "
            "summary of a running wake, the sleep summary of a finished "
            "one) and how many followups it filed. Call it BEFORE "
            "answering why a wake ran, what started a wake, what a wake "
            "sent, what a wake is doing, or what a wake did. "
            "Give the wake id, or a track name for that track's "
            "running wake (else its newest). Read only. "
            "Say the facts from text in a sentence or two; if it says "
            "the record is missing or there is no summary, say so. Read "
            "the summary line in text word for word with its lead "
            "(\"Now, 1m ago:\" for a running wake, \"Slept:\" for a "
            "finished one); do not shorten or reword it. Returns {text, "
            "track, wake, running, source, focus, summary: {text, label, "
            "at} or null, started_by, sent, followups_filed, cost_usd, "
            "turns}, or {error}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "wake": {
                    "type": "string",
                    "description": ("A wake id, for example "
                                    "2026-12-22T22-19-39Z_reflect-worker_n006."),
                },
                "track": {
                    "type": "string",
                    "description": ("A track name, for that track's running "
                                    "wake or else its newest. Leave out when "
                                    "a wake id is given."),
                },
            },
            "required": [],
        },
        "runs_on": SERVER,
    },
    # The question registry (originator bug, 2026-12-23): the code is in
    # voice_questions.py and calls agent/lib/questions.py. Minting stays
    # with reflect.
    {
        "name": "list_open_questions",
        "description": (
            "Returns the numbered questions that are open for the "
            "originator, newest first, each with its number, text, every "
            "option with its letters, and the recommended letters. Use "
            "THIS tool, never ask_reflect, whenever the originator asks "
            "what questions are open, what is waiting on them, what "
            "questions there are about a subject, or to go through the "
            "open questions. It returns the newest 3 by default; give "
            "limit (at most 20) for more, and text to keep only the "
            "questions that mention a word. Read only. Read each question "
            "under the Question rule, with every option. Returns {text, "
            "count, shown, total_open, questions}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "How many questions to return, 1 to 20. "
                                   "Default 3.",
                },
                "text": {
                    "type": "string",
                    "description": ("Keep only the questions whose text, "
                                    "context or options contain this."),
                },
            },
            "required": [],
        },
        "runs_on": SERVER,
    },
    {
        "name": "show_question",
        "description": (
            "Returns one numbered question complete: its text, context, "
            "every option with its letters, the recommendation and, when "
            "it was answered or closed, how. Use THIS tool, never "
            "ask_reflect, when the originator asks what question 104 is, "
            "what the options of a question are, or which question the "
            "letters kd belong to. Give question as the number (\"104\", "
            "\"one oh four\") or as the letters (\"kd\", \"Kilo Delta\"). "
            "Read only. Returns {text, found, question, history}. "
            "When the originator says a question was already answered, "
            "call check_already_answered, not this tool."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": ("A question number, or the option "
                                    "letters of an open question."),
                },
            },
            "required": ["question"],
        },
        "runs_on": SERVER,
    },
    {
        "name": "answer_question",
        "description": (
            "Answers a numbered question for the originator in two steps, "
            "like a radio read-back. Call it only after the originator "
            "has said the answer in their own words, never from a guess. "
            "Give answer as the NATO words they said, \"stop\" included "
            "(\"Victor Romeo\" is the one key vr, \"Victor stop "
            "Romeo\" is v and r), or as typed letters (\"kd\", "
            "\"a;d;k\"). Option "
            "letters are unique across all open questions, so when the "
            "originator gives only letters, pass exactly the letters they "
            "said and leave question out: the registry finds the question "
            "that holds them. Never fill question in from the question you "
            "read last, and never change a letter to one that sounds "
            "alike. Give question only when the originator said the "
            "number. For a free-text answer give text and question. STEP "
            "1, confirmed left out: records nothing and returns text, the "
            "read-back, such as \"Question 780, read ta (Tango Alfa). "
            "Confirm?\"; say it exactly, then wait. STEP 2, "
            "only after the originator says confirm: call it again with "
            "the same answer, question and text and confirmed true; it "
            "records the answer, releases the followups that wait on the "
            "question and sends the track that asked its decision. If "
            "the originator corrects or changes the answer, call step 1 "
            "again with the new answer; silence records nothing. If text "
            "says no open question holds a letter, say so and do not "
            "guess. A run of NATO words is one key: never ask whether it "
            "is one key or two answers. Returns {ok, recorded, awaiting_confirmation, text, "
            "picked, answered, unresolved, rejected, waiting}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "answer": {
                    "type": "string",
                    "description": ("The option letters chosen, separated "
                                    "by semicolons when there are several "
                                    "answers, or the NATO words as "
                                    "said, \"stop\" between keys."),
                },
                "question": {
                    "type": "string",
                    "description": "The question number, when known.",
                },
                "text": {
                    "type": "string",
                    "description": ("A free-text answer, in the "
                                    "originator's words. Needs question."),
                },
                "confirmed": {
                    "type": "boolean",
                    "description": ("True only on the second call, after "
                                    "the originator said confirm to the "
                                    "read-back of these same arguments."),
                },
            },
            "required": [],
        },
        "runs_on": SERVER,
    },
    {
        "name": "withdraw_question",
        "description": (
            "Closes an open numbered question the originator drops, with "
            "no answer, and frees its letters for new questions. Call it "
            "only when the originator says to drop, withdraw or close a "
            "question, naming it. Give question as the number. reason is "
            "withdrawn (default), pruned, superseded or moot; why is "
            "their reason in a few words. Returns {ok, text, n, "
            "freed_keys}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "The question number.",
                },
                "reason": {
                    "type": "string",
                    "enum": ["withdrawn", "pruned", "superseded", "moot"],
                    "description": "Why it closes; withdrawn when unsure.",
                },
                "why": {
                    "type": "string",
                    "description": "The originator's reason, in a few words.",
                },
            },
            "required": ["question"],
        },
        "runs_on": SERVER,
    },
    # The already-answered check (design.check-already-answered~e96be37c,
    # U1): the code is in voice_answer_check.py.
    {
        "name": "check_already_answered",
        "description": (
            "Call this when the originator says something was already "
            "answered, decided, said or done (\"I think we already "
            "answered that\", \"didn't we decide that?\", \"I already "
            "said Kilo Whiskey\") and you cannot quote the line or the "
            "tool answer in this conversation that shows it. Call it at "
            "once; do not ask whether to check, do not agree from "
            "memory, and do not answer from show_question alone. Give "
            "claim as their words, and question as the number or letters "
            "when they named one or you had just read one out. If an "
            "answer is on record, this returns it: say it. If not, "
            "reflect checks what was said and the result comes back "
            "like any ask: say the sentence in say. This tool records "
            "nothing. Returns {state, say, ask_id, answer}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "claim": {
                    "type": "string",
                    "description": ("The originator's words, word for "
                                    "word."),
                },
                "question": {
                    "type": "string",
                    "description": ("The number or letters of the "
                                    "question they mean, when known."),
                },
            },
            "required": ["claim"],
        },
        "runs_on": SERVER,
    },
    # Which wakes are live and what each is doing: the code is in
    # voice_running_wakes.py (originator request 66484965).
    {
        "name": "running_wakes",
        "description": (
            "Returns every wake running right now, one line each: the "
            "track, its instance number, how long it has run, its focus "
            "and its latest progress line. Use THIS tool, never "
            "ask_reflect, whenever the originator asks what is running, "
            "what's running right now, what the instances are doing, "
            "what's the status of running instances, the status of the "
            "instances, what are the instances doing, which wakes or "
            "tracks are awake, or what a track is working on (for "
            "example what is reflect-worker doing). Answers in a second "
            "or two. Read only. Say the lines from text aloud, short; "
            "if nothing is running, say so. Give track to narrow it to "
            "one track. Returns {text, count, track, wakes}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "track": {
                    "type": "string",
                    "description": ("A track name, to list only that "
                                    "track's running wakes. Leave out for "
                                    "every running wake."),
                },
            },
            "required": [],
        },
        "runs_on": SERVER,
    },
    # What reflect did over a time span, read from the inbox, followup
    # and reports folders (originator request e2bc58f5): the code is
    # in voice_activity.py and voice_read.py.
    {
        "name": "list_activity",
        "description": (
            "Return what reflect's tracks did over a time span, read "
            "from the folders now: inbox messages the originator has "
            "not marked read, followups, and wake reports. Call this "
            "BEFORE answering \"catch me up\", \"what needs me\", "
            "\"what shipped\", or any question about reports, what "
            "landed or what is waiting; its result is authoritative "
            "over the [SUBSTRATE REPORTS] notes. The span is the last "
            "3 hours unless since or since_minutes is given. Returns "
            "{window, from, time_zone, count, more, note?, tracks: "
            "[{track, counts, more, rows: [{kind, instance, at, "
            "minutes_ago, subject, summary, id, waiting_on?, "
            "needs_user?}]}]}. Tracks and rows are newest first. Each "
            "track lists its newest rows; counts covers all of its "
            "rows in the span and more says how many were left out "
            "(pass track to see them). needs_user marks a followup "
            "blocked on the originator; those are listed whatever "
            "their age. note, when present, must be said. Each id "
            "can be passed to read or mark_read."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "kinds": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "description": (
                            "One of inbox/report, inbox/request, "
                            "inbox/decision, inbox/deploy-request, "
                            "followup/open, "
                            "followup/blocked-on-trigger, reports."
                        ),
                    },
                    "description": (
                        "Which kinds to list. Leave it out for all "
                        "seven. For \"what shipped\": reports and "
                        "inbox/report. For \"what needs me\": "
                        "inbox/request, inbox/decision, "
                        "inbox/deploy-request and "
                        "followup/blocked-on-trigger."
                    ),
                },
                "since_minutes": {
                    "type": "integer",
                    "description": (
                        "How many minutes back the span starts, e.g. "
                        "60 for \"in the last hour\". Leave it out "
                        "for the last 3 hours."
                    ),
                },
                "since": {
                    "type": "string",
                    "description": (
                        "A named start, used instead of "
                        "since_minutes: \"overnight\" (6 pm the "
                        "previous evening in the originator's time "
                        "zone), \"last_call\" (the end of their "
                        "previous call) or \"last_read\" (when they "
                        "last marked an inbox message read)."
                    ),
                },
                "track": {
                    "type": "string",
                    "description": (
                        "Only this track's rows, e.g. "
                        "\"reflect-worker\". Leave it out for all "
                        "tracks."
                    ),
                },
            },
            "required": [],
        },
        "runs_on": SERVER,
    },
    {
        "name": "read",
        "description": (
            "Return the text of up to 10 files at once. Each id is an "
            "id from list_activity, a scry ID, or a file path the "
            "originator gave. Use this instead of ask_reflect to "
            "answer from a report, an inbox message or a followup. "
            "Returns {files: [{id, path, changed, text, truncated?, "
            "length?} or {id, error} or {id, note, matches}]}: one "
            "entry for each id. An error on one id does not affect "
            "the others. truncated: true means the file is longer "
            "than the 8,000 characters returned."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "description": "A scry ID or a file path.",
                    },
                    "description": "The ids of the files to read.",
                },
            },
            "required": ["ids"],
        },
        "runs_on": SERVER,
    },
    {
        "name": "mark_read",
        "description": (
            "Mark inbox messages read: each is moved out of the "
            "originator's inbox to its consumed folder, and who "
            "marked it and when is recorded. Call ONLY after you have "
            "said the titles of the messages and the originator has "
            "said yes. Followups cannot be marked read. Returns "
            "{marked, results: [{id, marked: true, subject} or {id, "
            "marked: false, reason}]}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "ids": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "description": (
                            "The id of an inbox message, from "
                            "list_activity."
                        ),
                    },
                    "description": "The ids of the messages to mark.",
                },
            },
            "required": ["ids"],
        },
        "runs_on": SERVER,
    },
    {
        "name": "play_music",
        "description": (
            "Find a free (open-licence) recording of the piece the "
            "originator named and play it in their browser. Call only "
            "when the originator asks for music. The query is a title "
            "or composer to search, never filler: for a vague request "
            "(\"play some music\", \"one more\", \"another one\", "
            "\"something like that\") pass \"some music\", or after "
            "music has played, the composer from now_playing. Returns "
            "{status: "
            "starting, title, performer, licence, source, duration_s, "
            "tracks} or {status: not_found, tried, near_misses} or "
            "{status: error, message}."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "The piece as the originator said it, e.g. "
                        "\"Rachmaninoff Piano Concerto Number 2\", "
                        "or \"some music\" for a vague request. Never "
                        "the words \"one more\", \"another one\" or "
                        "\"something like that\"."
                    ),
                }
            },
            "required": ["query"],
        },
        "runs_on": PAGE,
    },
    {
        "name": "pause_music",
        "description": (
            "Pause the music when the originator asks. It stays paused "
            "until resume_music or a new play_music. Returns {status: "
            "paused, title, position_s} or {status: not_playing}."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    {
        "name": "resume_music",
        "description": (
            "Resume music the originator paused, from the same spot. "
            "Returns {status: playing, title, position_s} or {status: "
            "not_playing}."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    {
        "name": "stop_music",
        "description": (
            "Stop and unload the music. Call when the originator asks "
            "to stop or turn off the music. Returns {status: stopped} "
            "or {status: not_playing}."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    {
        "name": "now_playing",
        "description": (
            "What music is loaded and where it is. Call before saying "
            "what is playing. Returns {state: playing | paused | "
            "starting | stopped, title, performer, track, track_n, "
            "tracks, position_s, duration_s, volume_percent}. "
            "volume_percent is the level as a percent of the maximum."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    {
        "name": "set_music_volume",
        "description": (
            "Set the music volume when the originator asks to turn it "
            "up or down, or names a level (\"turn the music down\", "
            "\"set the music to half\", \"a bit louder\", \"max\"). "
            "Pass change \"up\" or \"down\" for a relative request, "
            "or level for an exact one. It works with no music "
            "playing: the level is kept for the next piece. The level "
            "is a percent of the loudest safe volume, which it never "
            "goes above. Returns {status: set, percent, clamped, "
            "playing} or {status: error, message}. Say the new percent "
            "from the result, and say it is already at the maximum "
            "when clamped is true."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "change": {
                    "type": "string",
                    "enum": ["up", "down"],
                    "description": "One step louder or quieter, for requests like \"turn it down\".",
                },
                "level": {
                    "type": "string",
                    "description": (
                        "An exact level: half, quiet, max, off, or a "
                        "number from 0 to 100 (a percent of the maximum)."
                    ),
                },
            },
            "required": [],
        },
        "runs_on": PAGE,
    },
    # Overseer hold, unit H2 of design.voice-overseer-hold: the page
    # mutes the Overseer, keeps results queued and pauses music until
    # the wake word (Overseer) or a resume() right after one.
    {
        "name": "hold",
        "description": (
            "Start a hold: call when the originator asks you to be "
            "quiet, wait or hold on because they are talking to "
            "someone else. The page mutes you and keeps reflect "
            "results back until they come back. Never call it on your "
            "own. Returns {status: holding | already_holding, said}; "
            "say only the said text."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "reason": {
                    "type": "string",
                    "description": (
                        "Why, in a few words, e.g. \"talking to the "
                        "dog\" or \"ordering food\"."
                    ),
                }
            },
            "required": ["reason"],
        },
        "runs_on": PAGE,
    },
    {
        "name": "resume",
        "description": (
            "Ask the page to end a hold. The page ends a hold by itself "
            "when the originator says Overseer, and refuses "
            "this call on any other words. Do not call it during a "
            "hold. Returns {status: resumed | refused | not_holding}."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    # Weblab voice-go-to: open a dashboard page. Under C the page answers
    # {status: unavailable}; the prompt rule that offers the tool is added
    # only under T1 (voice_goto.py).
    {
        "name": "go_to_page",
        "description": (
            "Open a dashboard page, the way tapping it in the nav bar "
            "does; the call goes on. Use it only when your instructions "
            "have the Go-to rule, for a request in looser words than "
            "\"go to <page>\" (\"take me to my inbox\", \"show me "
            "the reports\"). Returns {status: opened, page, say}, "
            "{status: unknown_page, pages}, {status: failed} or "
            "{status: unavailable}. Say only the say text when it "
            "opened."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "page": {
                    "type": "string",
                    "description": (
                        "The page as the originator named it, e.g. "
                        "\"threads\", \"inbox\", \"action items\"."
                    ),
                },
                "request": {
                    "type": "string",
                    "description": (
                        "The rest of what the originator asked for on "
                        "that page, in their words, e.g. \"only the "
                        "blocked ones\". Empty when they asked only to "
                        "open the page."
                    ),
                },
            },
            "required": ["page"],
        },
        "runs_on": PAGE,
    },
    # Threads MVP T4 (weblab voice-page-actions): change the page in view.
    # Under C the page answers {status: unavailable}; the prompt rule that
    # offers the tool is added only under T1 (voice_goto.py).
    {
        "name": "page_do",
        "description": (
            "Change what the dashboard page in view shows, the way the "
            "originator's spoken go commands do; the call goes on. Use "
            "it only when your instructions have the Page-actions rule. "
            "verb is one of to, show, filter, clear, open, close, next, "
            "previous, retry, reload. It never opens a web address: for "
            "a page on the web call post_link. retry asks a failed read on the page "
            "again (\"try again\"); reload is refused in a call. rest is the originator's words after the verb "
            "(\"waiting on me\", \"e4be\", \"architect\"). For verb to, "
            "page names the page. No verb pins or edits data; the one "
            "thing it can set is a panel kept open or closed in this "
            "browser (verb open or close, rest \"the file tree\", on "
            "Files). On a file, open or close also works the scry marker "
            "card and its sections (rest \"the metadata\", \"tags\", "
            "\"rationale\", \"applies\", \"related\"); content is the "
            "text of what opened, to read from if asked. Returns {status: ok | none | many | loading | "
            "unsupported | not_a_verb | unknown_verb | unknown_page | "
            "unavailable, say}. Say only the say text; when it is empty "
            "say nothing. For status many it lists candidates."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "verb": {
                    "type": "string",
                    "enum": ["to", "show", "filter", "clear", "open",
                             "select", "close", "next", "previous", "retry",
                             "reload"],
                    "description": "What to do to the page in view.",
                },
                "rest": {
                    "type": "string",
                    "description": (
                        "The originator's words after the verb, e.g. "
                        "\"waiting on me\", \"blocked on track "
                        "architect\", \"e four b e\", \"the first one\". "
                        "Empty for close, next, previous."
                    ),
                },
                "page": {
                    "type": "string",
                    "description": (
                        "The page as the originator named it, only for "
                        "verb to, e.g. \"threads\"."
                    ),
                },
            },
            "required": ["verb"],
        },
        "runs_on": PAGE,
    },
    # Threads MVP T3: read what the page in view shows. The page keeps the
    # record in its own memory; this tool pulls it, labels cut to 60
    # characters and 30 items at most. Nothing is pushed into the context.
    {
        "name": "page_state",
        "description": (
            "Read what the dashboard page in view shows right now: the "
            "filters that are set and the items drawn. Call it only when "
            "the originator asks what is on screen or refers to an item "
            "on the page. Returns {status: ok, page, view, list, items, "
            "truncated}, where view is the page's filters, list says "
            "which page of how many and how many rows, and each item has "
            "id, ref, keys, short (the short ID to say), label and "
            "facets. Returns {status: none} when the page has no state "
            "and {status: unavailable} when it cannot be read."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    # Weblab voice-look-at-page: the page paints itself and the server
    # describes it (voice_look.py). The prompt rule that offers it is
    # added only under T1; the route refuses anyone else.
    _look.TOOL,
    # Same weblab: the whole page's text, no model call (question 1125 vk).
    _look.READ_TOOL,
    # Same weblab: one image of a drop and a question (voice_images.py).
    _images.TOOL,
    # U16: a channel's description and members, read only (code in
    # voice_channel_info.py).
    _channel_info.TOOL,
    # A track's configuration, read only (voice_track_config.py).
    _track_config.TOOL,
    # U21: find a document by the words it is about (weblab
    # voice-page-actions T1 only; the route refuses anyone else).
    _find_doc.TOOL,
    # Links under the Overseer's turn, never said aloud (voice_post_link.py).
    _post_link.TOOL,
    # Weblab voice-go-to: step back one page. Under C the page answers
    # {status: unavailable}; the prompt rule that offers it is added only
    # under T1 (voice_goto.py).
    {
        "name": "go_back",
        "description": (
            "Go back to the page the originator was on before this one, "
            "the same as the browser's back; the call goes on. Use it "
            "only when your instructions have the Go-to rule, when the "
            "originator asks to go back (\"go back\", \"back\", "
            "\"previous page\", \"the last page\"). It steps once per "
            "line the originator speaks, so call it again only for a new "
            "line. Returns {status: went_back, page, say}, "
            "{status: no_previous_page, say} or {status: unavailable}. "
            "Say only the say text."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    # Weblab voice-go-to: step forward one page, undoing a go back. Same
    # gating as go_back.
    {
        "name": "go_forward",
        "description": (
            "Go forward to the page the originator went back from, the "
            "same as the browser's forward; the call goes on. Use it only "
            "when your instructions have the Go-to rule, when the "
            "originator asks to go forward (\"go forward\", \"forward\", "
            "\"next page\"). It steps once per line the originator "
            "speaks, so call it again only for a new line. Returns "
            "{status: went_forward, page, say}, {status: no_later_page, "
            "say} or {status: unavailable}. Say only the say text."
        ),
        "parameters": {"type": "object", "properties": {}, "required": []},
        "runs_on": PAGE,
    },
    # Weblab voice-go-to: open or fold the Overseer's own chat, and scroll
    # the page in view. Same gating as go_back.
    {
        "name": "chat_panel",
        "description": (
            "Open or fold the Overseer chat panel on the dashboard; the "
            "call goes on. Use it only when your instructions have the "
            "Go-to rule, when the originator asks to open or close the "
            "chat or the Overseer (\"open chat\", \"show the chat\", "
            "\"close Overseer\", \"hide the chat\"). Returns {status: "
            "opened|closed|already_open|already_closed, say} or {status: "
            "unavailable}. Say only the say text."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["open", "close"],
                           "description": "Open the chat, or fold it away."},
            },
            "required": ["action"],
        },
        "runs_on": PAGE,
    },
    {
        "name": "scroll_page",
        "description": (
            "Scroll the dashboard page the originator is looking at (not "
            "the chat), or its list, content or outline; the call goes "
            "on. Use it only when your instructions have the Go-to rule, "
            "for every line that starts with \"scroll\" (\"scroll "
            "down\", \"scroll list\", \"scroll content up\"); such a "
            "line never turns a list's page. Returns {status: "
            "scrolled|at_top|at_bottom|no_area, say} or {status: "
            "unavailable}. Say only the say text."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "to": {"type": "string", "enum": ["down", "up", "top", "bottom"],
                       "description": "One screen down or up, or all the way to an end. Down when they name none."},
                "area": {"type": "string", "enum": ["page", "list", "content", "outline"],
                         "description": "The scroll area they named; page when they named none."},
            },
            "required": ["to"],
        },
        "runs_on": PAGE,
    },
    {
        "name": "web_search",
        "description": (
            "Search the public web for a quick fact (weather, opening "
            "hours, a date, a score, a definition, a recent headline). "
            "Answers in a second or two. Returns {status: ok, query, "
            "results: [{title, source, snippet, url}]} with up to five "
            "results, or {status: no_results}, {status: capped, "
            "message} or {status: error, message}. You see only the "
            "snippets, never the pages."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": (
                        "Search words, e.g. \"Phoenix weather today\"."
                    ),
                }
            },
            "required": ["query"],
        },
        "runs_on": PAGE,
    },
]


# Control tokens: the model's own markup, which must never reach an ask.
# In V3 (report.gemini-live-interactions-v1-v3~19108ac6, step 35)
# gemini-live-1 sent ask_reflect a text that began
# "Write<ctrl94>thought" followed by its reasoning.
CONTROL_TOKEN_RE = re.compile(
    r"<\s*/?\s*(?:ctrl\d+|start_of_turn|end_of_turn|start_of_image|"
    r"end_of_image|eos|bos|pad|mask|unused\d+|thought)\s*>",
    re.IGNORECASE)

CONTROL_TOKEN_REFUSAL = (
    "Not sent: the request text held model markup (a control token such "
    "as <ctrl94>). Say the request again in plain words and call the "
    "tool once more with only the originator's request.")


def control_token_problem(text: str) -> Optional[str]:
    """CONTROL_TOKEN_REFUSAL when ``text`` holds a control token, else
    None. The ask routes refuse such text before any ask starts, for
    every provider: cutting at the token would keep a fragment
    ("Write") and could still pass the model's reasoning along."""
    if text and CONTROL_TOKEN_RE.search(text):
        return CONTROL_TOKEN_REFUSAL
    return None


# Read-back requests (originator bug 7c2e9a41, 2026-12-18): the
# originator described a design, asked "Does that all make sense?",
# and the fork sent it on as a directive. A request that ends with a
# check like this and gives no go word is answered with a read-back
# and changes nothing. The check must be in the last few sentences;
# the Ask wording rule lets the Overseer add one sentence of context
# after the originator's words.
READ_BACK_CHECK_RE = re.compile(
    r"\b(?:"
    r"(?:does|do|did|would) (?:that|this|it|all of (?:that|this))"
    r"(?: all)? (?:make|makes) (?:any )?sense"
    r"|makes? sense\s*\?"
    r"|am i making (?:any )?sense"
    r"|(?:do|did) you (?:understand|follow|get (?:it|that|what i))"
    r"|(?:is|was|does) (?:that|this|it) (?:all )?(?:clear|"
    r"sound (?:right|good|ok|okay|reasonable))"
    r"|(?:does|did) (?:that|this|it) (?:all )?sound "
    r"(?:right|good|ok|okay|reasonable)"
    r"|what do you think"
    r"|(?:do you )?see what i mean"
    r")",
    re.IGNORECASE)


_SENTENCE_END_RE = re.compile(r"(?<=[.?!])[\"'”’]?\s+")
# How many closing sentences the check may sit in when the ask does not
# quote the originator: their last sentence, plus the one sentence of
# context the Ask wording rule allows after it.
READ_BACK_TAIL_SENTENCES = 2

# Bug 7ac04add (2026-12-19): "I guess we can confirm the does that make
# sense bug isn't fixed." holds the words of a check but is a statement.
# A sentence counts as a check only when the check opens it (after
# filler such as "so" or "okay") or closes it (before tag words such as
# "right" or "to you").
_LEAD_FILLER = (r"(?:(?:so|and|but|okay|ok|well|um|uh|now|anyway|then|"
                r"like|i mean|right|yeah)[\s,]+)*")
_TAG_WORDS = (r"(?:[\s,]+(?:right|then|so far|to you|yet|or not|at all|"
              r"now|okay|ok|guys|reflect|overseer))*")
_CHECK_OPENS_RE = re.compile(
    r"^[\s\"'“‘(]*" + _LEAD_FILLER + r"(?:" + READ_BACK_CHECK_RE.pattern
    + r")", re.IGNORECASE)
_CHECK_CLOSES_RE = re.compile(
    r"(?:" + READ_BACK_CHECK_RE.pattern + r")" + _TAG_WORDS
    + r"[\s?.!\"'”’)]*$", re.IGNORECASE)

# A short sentence after the check ("Right?", "You know?") still leaves
# the check closing the turn.
_TAG_SENTENCE_MAX_WORDS = 3


def is_closing_check(sentence: str) -> bool:
    """True when ``sentence`` is a check such as "So does that make
    sense?" or "It's blue, is that clear?", not a statement that only
    mentions the words of one."""
    s = sentence.strip()
    if not READ_BACK_CHECK_RE.search(s):
        return False
    s = ORIGINATOR_LEAD_RE.sub("", s, count=1)
    return bool(_CHECK_OPENS_RE.search(s) or _CHECK_CLOSES_RE.search(s))


def read_back_requested(text: str) -> bool:
    """True when ``text`` asks for a read-back: the originator's turn
    closes with a check such as "does that make sense?" or "do you
    understand?", and their words hold no go word such as "send it" or
    "go ahead". When the Overseer quoted the originator, only the quoted
    words count, and the check must be their last sentence (a short tag
    such as "Right?" may follow). Otherwise the check may be the last
    sentence or the one before it. A check earlier in the turn, or the
    words of a check quoted inside a statement, does not count."""
    words, quoted = originator_words(text)
    if not words or GO_WORD_RE.search(words):
        return False
    sentences = [s for s in _SENTENCE_END_RE.split(words) if s.strip()]
    if quoted:
        while (len(sentences) > 1 and not is_closing_check(sentences[-1])
               and len(sentences[-1].split()) <= _TAG_SENTENCE_MAX_WORDS):
            sentences.pop()
        tail = sentences[-1:]
    else:
        tail = sentences[-READ_BACK_TAIL_SENTENCES:]
    return any(is_closing_check(s) for s in tail)


def confirms_read_back(text: str) -> bool:
    """True when an addendum confirms a read-back: the originator's own
    words hold a go word ("send it", "do it", "go ahead") or open with
    "yes". The Overseer's words around a quote never count (bug
    7ac04add: its context said "go ahead" for a turn that did not)."""
    words, _quoted = originator_words(text)
    return bool(words and (GO_WORD_RE.search(words) or YES_RE.search(words)))


def tools_for(scry=False) -> tuple:
    """The tools of one call under weblab voice-scry-sql: TOOLS, plus
    scry_sql under T1 (voice_scry_sql.py) or query under T2
    (voice_query.py); never both. ``scry`` is the treatment, or the old
    bool (True is T1). Under C the list is TOOLS exactly."""
    from agent.dashboard import voice_scry_sql  # noqa: PLC0415
    mode = voice_scry_sql.norm_mode(scry)
    if mode == "T1":
        return tuple(TOOLS) + (voice_scry_sql.TOOL,)
    if mode == "T2":
        from agent.dashboard import voice_query  # noqa: PLC0415
        return tuple(TOOLS) + (voice_query.TOOL,)
    return tuple(TOOLS)


def by_name(name: str) -> Optional[dict]:
    """The registry entry for a tool name, or None. scry_sql and query
    are found too, though only a T1 or T2 call is offered one."""
    for tool in tools_for("T1") + tools_for("T2")[len(TOOLS):]:
        if tool["name"] == name:
            return tool
    return None


def server_tool_names() -> list[str]:
    """Names of the tools meant to run on the server, in list order."""
    return [t["name"] for t in TOOLS if t["runs_on"] == SERVER]
