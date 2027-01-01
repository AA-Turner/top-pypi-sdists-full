# @scry.entry
# id: code.dashboard-api-settings~0dad0977
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:settings", "settings", "topic:weblab", "weblab",
#        "topic:react-migration", "react-migration", "scope:reflect-mcp"]
# summary: >
#   GET /api/v1/settings and PUT /api/v1/settings/{id} (React migration
#   unit M1, design 5.6): thin wrappers over the Settings page registry
#   (settings_page.registry) and the weblab module's overrides, so a value
#   set through the API is what the legacy /settings page shows. Each
#   entry carries a select control with options, the user's override
#   (null = box default), the box default and the effective treatment.
#   PUT takes {"value": "T1"} or {"value": null} to clear. GET is
#   conditional on the overrides file and reflect.env. Since TH4 (design
#   7.6) the list starts with a Theme section: theme.style and
#   theme.palette, options from the bundle manifest's `themes` key, saved
#   in the per-user store (user_settings.py); PUT refuses an id the
#   manifest lacks (422) and answers 503 with no bundle. Since MO2
#   (design 7.10) the Theme section ends with motion.level, the Low
#   motion setting: options system ("Follow device", the default), full
#   and low, saved in the same per-user store; PUT refuses any other
#   value (422) and needs no bundle; system or null clears the entry.
#   Since TH5 (design 7.7) a Theme entry theme.custom_palettes has a
#   custom_palettes control (the saved list and the colour token names)
#   and PUT takes the whole list, validated by custom_palettes.validate
#   (hex values on known tokens only, 422 otherwise); theme.palette also
#   accepts the name of one of the user's custom palettes.
#   Also: motion.level api, low motion setting, theme settings api,
#   theme.style, theme.palette, custom palette api, settings api,
#   weblab api, PUT settings, set treatment over api, dash-react toggle
#   api, settings entry model, SettingList.
# rationale: >
#   The React Settings page (M4) and the theme entries (TH4, TH5) read and
#   write through these endpoints; the legacy page and the API must share
#   one store.
# applies: >
#   adding a settings entry kind, changing a weblab override from the
#   React app, debugging why a setting did not save over the API
# seeded_questions:
#   - "How does the React dashboard change a weblab setting?"
#   - "PUT /api/v1/settings/{id} body shape"
#   - "Does the legacy Settings page see API changes?"
# @scry.entry.end
# @scry.bind m1 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, settings rows
"""/api/v1/settings: the Settings registry as JSON."""
from __future__ import annotations

from typing import Annotated, Literal, Union

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from agent.dashboard import custom_palettes
from agent.dashboard import profile_pictures
from agent.dashboard import reflect_speech
from agent.dashboard import reflect_voice
from agent.dashboard import settings_page as _settings
from agent.dashboard import ui_gate
from agent.dashboard import user_settings
from agent.dashboard import voice_audio
from agent.dashboard import voice_catalogue
from agent.dashboard import voice_providers
from agent.dashboard import voice_reply_display
from agent.dashboard import weblab as wl
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint
from agent.dashboard.core.paths import PATHS
from agent.lib import notify_prefs

WEBLAB_PREFIX = "weblab:"


class SettingOption(BaseModel):
    value: str
    label: str
    # One line on what the option does, where the flag gives one.
    description: str | None = None
    # voice.voice only: the voice's sample clip and its length in seconds.
    sample: str | None = None
    seconds: float | None = None


class SettingControl(BaseModel):
    kind: Literal["select"]
    options: list[SettingOption]
    value: str | None
    default: str
    effective: str
    # A line the server writes under the control (voice.voice: which
    # provider uses the choice, and from when).
    note: str | None = None


class CustomPalette(BaseModel):
    """One custom palette, the shape of its YAML export (design 7.7)."""
    name: str
    base: str
    mode: Literal["light", "dark"] | None = None
    variables: dict[str, str] = Field(default_factory=dict)


class PalettesControl(BaseModel):
    """The theme.custom_palettes entry (unit TH5): the saved list, and the
    colour token names a palette may set."""
    kind: Literal["custom_palettes"]
    palettes: list[CustomPalette]
    tokens: list[str]


class Setting(BaseModel):
    id: str
    section: str
    title: str
    description: str
    keywords: list[str]
    control: Annotated[Union[SettingControl, PalettesControl], Field(discriminator="kind")]


class SettingList(BaseModel):
    items: list[Setting]
    next_cursor: str | None = None


class SettingUpdate(BaseModel):
    # A string for select entries; the list for theme.custom_palettes (TH5).
    value: str | list[CustomPalette] | None


def _flag_for(entry_id: str) -> wl.Flag | None:
    if not entry_id.startswith(WEBLAB_PREFIX):
        return None
    return wl.get_flag(entry_id[len(WEBLAB_PREFIX):])


def _to_model(entry: _settings.SettingEntry, email: str) -> Setting | None:
    flag = _flag_for(entry.id)
    if flag is None:
        return None
    root = PATHS.root
    return Setting(
        id=entry.id, section=entry.section, title=entry.title,
        description=entry.description, keywords=list(entry.keywords),
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=t, label=lbl, description=flag.note(t))
                     for t, lbl in flag.treatments],
            value=wl.user_overrides(root, email).get(flag.key),
            default=wl.box_default(root, flag.key),
            effective=wl.treatment(root, email, flag.key)))


# ── theme entries (design 7.6, unit TH4) ────────────────────────────────
#
# theme.style and theme.palette live in the per-user store, not the
# weblab file. Options and validation come from the served bundle's
# manifest (`themes` key); the server never reads the theme CSS.

_THEME_ENTRIES = {
    "theme.style": ("style", "Style",
                    "Font, surface and density, picked as one preset.",
                    ("theme", "style", "font", "density", "look", "appearance")),
    "theme.palette": ("palette", "Palette",
                      "The colours. Any palette works with any style.",
                      ("theme", "palette", "colour", "color", "dark", "light",
                       "appearance")),
}


# ── motion entry (design 7.10, unit MO2) ────────────────────────────────
#
# motion.level lives in the same per-user store. "system" is the default
# and what a user who never chose has, so saving it clears the entry.

MOTION_ID = "motion.level"
MOTION_OPTIONS = (("system", "Follow device"), ("full", "Full"), ("low", "Low"))
MOTION_VALUES = tuple(v for v, _ in MOTION_OPTIONS)


def _motion_model(email: str) -> Setting:
    value = user_settings.get(PATHS.root, email).get(MOTION_ID)
    value = value if value in MOTION_VALUES and value != "system" else None
    return Setting(
        id=MOTION_ID, section="Theme", title="Motion", description="",
        keywords=["motion", "animation", "reduced", "low", "theme", "appearance"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in MOTION_OPTIONS],
            value=value, default="system", effective=value or "system"))


def _update_motion(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in MOTION_VALUES:
        raise ApiError(422, "invalid_value",
                       f"{raw!r} is not one of {', '.join(MOTION_VALUES)}.")
    user_settings.put(PATHS.root, email, {MOTION_ID: raw if raw in ("full", "low") else None})
    return _motion_model(email)


# ── profile picture entry (Luna Start menu, originator 2026-12-24) ───────
#
# profile.picture lives in the same per-user store: the id of one roster
# picture (agent/profile-pictures/), shown in the Luna Start menu's header.
# Nothing chosen is null, shown as a placeholder. The Settings page draws
# the entry only in the Luna style; the Start menu picker saves through the
# same PUT.

PICTURE_ID = profile_pictures.SETTING_ID


def _picture_model(email: str) -> Setting:
    value = profile_pictures.saved_value(email)
    return Setting(
        id=PICTURE_ID, section="Theme", title="Profile picture",
        description="Pick a picture for the Start menu header. It shows in the Luna style only.",
        keywords=["profile", "picture", "avatar", "photo", "luna", "start menu", "account", "image"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=p["id"], label=p["name"]) for p in profile_pictures.roster()],
            value=value, default="", effective=value or ""))


def _update_picture(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and profile_pictures.find(raw) is None:
        raise ApiError(422, "invalid_value", f"{raw!r} is not a picture in the roster.")
    user_settings.put(PATHS.root, email, {PICTURE_ID: raw or None})
    return _picture_model(email)


# ── voice recording entry (clean-track recorder) ──────────────────────────
#
# voice.record_audio lives in the same per-user store. The default is on
# for the originator (inbox role) and off for every other user; saving
# the default clears the entry.

RECORD_ID = voice_audio.SETTING_ID


def _record_model(email: str) -> Setting:
    value = voice_audio.saved_value(email)
    default = voice_audio.default_for(email)
    return Setting(
        id=RECORD_ID, section="Voice", title="Record my voice",
        description=("On /voice calls, keep a recording of your own microphone, "
                     "one audio file per turn. Only signed-in users can play them."),
        keywords=["voice", "record", "recording", "audio", "microphone", "mic",
                  "clean track", "privacy"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in voice_audio.OPTIONS],
            value=value, default=default, effective=value or default))


def _update_record(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in ("on", "off"):
        raise ApiError(422, "invalid_value", f"{raw!r} is not one of on, off.")
    keep = raw if raw and raw != voice_audio.default_for(email) else None
    user_settings.put(PATHS.root, email, {RECORD_ID: keep})
    return _record_model(email)


# ── Reflect's spoken lines (Settings > Voice) ─────────────────────────────
#
# voice.reflect_ack: whether "Acknowledged." plays when a spoken line goes
# to Reflect. On is the default, so saving it clears the entry. The
# replies-aloud switch (voice.reflect_replies_aloud) is its own entry.

REFLECT_ACK_ID = reflect_voice.ACK_ID


def _reflect_ack_model(email: str) -> Setting:
    saved = user_settings.get(PATHS.root, email).get(REFLECT_ACK_ID)
    value = saved if saved == "off" else None
    return Setting(
        id=REFLECT_ACK_ID, section="Voice",
        title="Say \"Acknowledged.\" when a line goes to reflect",
        description=("When you say \"at reflect\" on a call, reflect's voice says "
                     "\"Acknowledged.\" once the line is sent. Off sends the line "
                     "with no sound."),
        keywords=["voice", "reflect", "at reflect", "acknowledged", "clip",
                  "spoken", "mute", "sound"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in (("on", "On"), ("off", "Off"))],
            value=value, default="on", effective=value or "on"))


def _update_reflect_ack(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in ("on", "off"):
        raise ApiError(422, "invalid_value", f"{raw!r} is not one of on, off.")
    user_settings.put(PATHS.root, email, {REFLECT_ACK_ID: "off" if raw == "off" else None})
    return _reflect_ack_model(email)


# ── Reflect's replies read aloud, and the answer chime (Settings > Voice) ───
#
# voice.reflect_replies_aloud: whether Reflect's answer to a spoken line is read aloud (arm T1 its
# short line, T2 the whole answer rewritten for listening). voice.reflect_chime: whether a short
# chime says an answer landed when it is not read aloud. Both are on by default, so saving the
# default clears the entry; each is separate from the "Acknowledged." switch.

REPLIES_ID = reflect_voice.REPLIES_ID
CHIME_ID = reflect_speech.CHIME_ID


def _on_off_model(setting_id: str, email: str, title: str, description: str,
                  keywords: list[str]) -> Setting:
    saved = user_settings.get(PATHS.root, email).get(setting_id)
    value = saved if saved == "off" else None
    return Setting(
        id=setting_id, section="Voice", title=title, description=description, keywords=keywords,
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in (("on", "On"), ("off", "Off"))],
            value=value, default="on", effective=value or "on"))


def _replies_model(email: str) -> Setting:
    return _on_off_model(
        REPLIES_ID, email, "Read reflect's replies aloud",
        ("On a call, reflect's answer to a line you said to it is read aloud in its own voice. "
         "Off keeps the answer as text in the chat."),
        ["voice", "reflect", "replies", "aloud", "read aloud", "spoken", "speak", "mute", "answers"])


def _chime_model(email: str) -> Setting:
    return _on_off_model(
        CHIME_ID, email, "Chime when reflect answers",
        ("On a call, a short chime says reflect's answer has landed when it is not read aloud. "
         "Off makes no sound."),
        ["voice", "reflect", "chime", "sound", "answer landed", "notification", "mute"])


def _update_on_off(setting_id: str, body: SettingUpdate, email: str, model) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in ("on", "off"):
        raise ApiError(422, "invalid_value", f"{raw!r} is not one of on, off.")
    user_settings.put(PATHS.root, email, {setting_id: "off" if raw == "off" else None})
    return model(email)


# ── notifications section (Settings > Notifications) ──────────────────────
#
# notify.email_inbox: whether the inbox notifier emails this user when a
# message lands in the inbox. On is the default; saving it clears the
# entry. notify.push is the iPhone push switch, a second entry in this
# section; each reads and writes only its own value.

NOTIFY_EMAIL_ID = notify_prefs.EMAIL_INBOX_ID


def _notify_email_model(email: str) -> Setting:
    value = notify_prefs.saved_value(PATHS.root, email)
    return Setting(
        id=NOTIFY_EMAIL_ID, section="Notifications",
        title="Email me when something lands in my inbox",
        description=("An email for each new inbox message. Off stops these emails only: "
                     "the inbox still fills, and replies to earlier emails still reach the track."),
        keywords=["notifications", "notify", "email", "mail", "inbox", "alerts",
                  "unsubscribe", "off"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in notify_prefs.OPTIONS],
            value=value, default=notify_prefs.DEFAULT,
            effective=value or notify_prefs.DEFAULT))


def _update_notify_email(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in ("on", "off"):
        raise ApiError(422, "invalid_value", f"{raw!r} is not one of on, off.")
    notify_prefs.set_email_inbox(PATHS.root, email, raw or notify_prefs.DEFAULT)
    return _notify_email_model(email)


NOTIFY_PUSH_ID = notify_prefs.PUSH_ID


def _notify_push_model(email: str) -> Setting:
    value = notify_prefs.push_saved_value(PATHS.root, email)
    return Setting(
        id=NOTIFY_PUSH_ID, section="Notifications",
        title="Push to my iPhone",
        description=("A push notification on the reflect app when a track is waiting on you, "
                     "a report comes back, a voice ask finishes, or a track posts an update on an ask. Off stops these pushes only: "
                     "the email switch above is separate."),
        keywords=["notifications", "notify", "push", "iphone", "ios", "app", "alerts", "off"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in notify_prefs.OPTIONS],
            value=value, default=notify_prefs.DEFAULT,
            effective=value or notify_prefs.DEFAULT))


def _update_notify_push(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in ("on", "off"):
        raise ApiError(422, "invalid_value", f"{raw!r} is not one of on, off.")
    notify_prefs.set_push(PATHS.root, email, raw or notify_prefs.DEFAULT)
    return _notify_push_model(email)


NOTIFY_PUSH_ASKS_ID = notify_prefs.PUSH_ASK_UPDATES_ID

# One On/Off entry per kind per channel (the Notifications sheet). The
# title is the switch's label in the sheet; the description is its line.
_KIND_TEXT = {
    "reports": ("Reports", "Reports and plain notes from tracks."),
    "readbacks": ("Read-backs", "A track's read-back of a request you sent it."),
    "requests": ("Requests", "Requests, decisions and deploy requests that ask you to act."),
    "ask_updates": ("Ask updates", "Progress lines a track posts on a voice ask you made."),
    "ask_completed": ("Ask completed", "A voice ask you made finishing."),
    "standing": ("Standing alerts",
                 "Tracks whose job is to contact you: scouts, validators and auditors."),
    "alarm": ("Alarms",
              "A system failure, such as planning stopping. Time-sensitive, with its own sound."),
    "needs_you": ("Needs you",
                  "Only items where the next step is yours get through."),
    "blocked_only": ("Blocked only",
                     "Only blocked work, whoever it waits on, and requests and decisions get through."),
}
NOTIFY_KIND_IDS = {notify_prefs.pref_id(c, k): (c, k)
                   for c in notify_prefs.CHANNELS for k in notify_prefs.KINDS
                   if not (c == "email" and k in notify_prefs.PUSH_ONLY)}


def _notify_kind_model(setting_id: str, email: str) -> Setting:
    channel, kind = NOTIFY_KIND_IDS[setting_id]
    on = notify_prefs.kind_on(PATHS.root, email, channel, kind)
    default = notify_prefs.pref_default(channel, kind)
    label, line = _KIND_TEXT[kind]
    return Setting(
        id=setting_id, section="Notifications",
        title=f"{'Push' if channel == 'push' else 'Email'}: {label}", description=line,
        keywords=["notifications", "notify", channel, label.lower(), "alerts", "off",
                  *(["filter"] if kind in notify_prefs.FILTERS else [])],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in notify_prefs.OPTIONS],
            value=None if (("on" if on else "off") == default) else ("on" if on else "off"),
            default=default, effective="on" if on else "off"))


def _update_notify_kind(setting_id: str, body: SettingUpdate, email: str) -> Setting:
    channel, kind = NOTIFY_KIND_IDS[setting_id]
    raw = (body.value or "").strip()
    if raw and raw not in ("on", "off"):
        raise ApiError(422, "invalid_value", f"{raw!r} is not one of on, off.")
    notify_prefs.set_kind(PATHS.root, email, channel, kind,
                          raw or notify_prefs.pref_default(channel, kind))
    return _notify_kind_model(setting_id, email)


# ── voice provider entry (Provider dropdown) ──────────────────────────────
#
# voice.provider lives in the same per-user store: which provider the
# user's /voice calls run on (originator decision 041a91fc, question 171
# sw). ElevenLabs is the default; saving it clears the entry.

PROVIDER_ID = voice_providers.SETTING_ID


def _provider_model(email: str) -> Setting:
    value = voice_providers.saved_value(email)
    return Setting(
        id=PROVIDER_ID, section="Voice", title="Voice provider",
        description=("The voice service your /voice calls run on: "
                     "ElevenLabs, the default, or Gemini Live."),
        keywords=["voice", "provider", "elevenlabs", "gemini", "gemini live",
                  "google", "service"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl)
                     for v, lbl in voice_providers.options()],
            value=value, default=voice_providers.DEFAULT,
            effective=value or voice_providers.DEFAULT))


def _update_provider(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in voice_providers.names():
        raise ApiError(422, "invalid_value",
                       f"{raw!r} is not one of {', '.join(voice_providers.names())}.")
    keep = raw if raw and raw != voice_providers.DEFAULT else None
    user_settings.put(PATHS.root, email, {PROVIDER_ID: keep})
    return _provider_model(email)


# ── reply display entry (Settings > Voice) ────────────────────────────────
#
# voice.reply_display: whether the Overseer's reply grows as it is spoken
# to the end (streaming, the default) or only until the page has the whole
# text, which then takes its place (full). A setting, not a weblab (originator request 8c8de293). Saving
# the default clears the entry.

REPLY_DISPLAY_ID = voice_reply_display.SETTING_ID


def _reply_display_model(email: str) -> Setting:
    value = voice_reply_display.saved_value(email)
    return Setting(
        id=REPLY_DISPLAY_ID, section="Voice", title="Overseer reply text",
        description=("How the Overseer's reply shows in the chat. Streaming grows the text as "
                     "the Overseer speaks. Full starts the same way, then puts the whole reply "
                     "in its place as soon as it arrives. Speech is the same either way."),
        keywords=["voice", "overseer", "reply", "text", "streaming", "full", "stream",
                  "whole reply", "at once", "chat", "transcript"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v, label=lbl) for v, lbl in voice_reply_display.OPTIONS],
            value=value, default=voice_reply_display.DEFAULT,
            effective=value or voice_reply_display.DEFAULT))


def _update_reply_display(body: SettingUpdate, email: str) -> Setting:
    raw = (body.value or "").strip()
    if raw and raw not in voice_reply_display.VALUES:
        raise ApiError(422, "invalid_value",
                       f"{raw!r} is not one of {', '.join(voice_reply_display.VALUES)}.")
    keep = raw if raw and raw != voice_reply_display.DEFAULT else None
    user_settings.put(PATHS.root, email, {REPLY_DISPLAY_ID: keep})
    return _reply_display_model(email)


# ── voice entry (Settings voice picker, originator Q246) ──────────────────
#
# voice.voice lists the voices of the user's current provider only (the
# originator, 2026-12-19: "they can only see voices for their currently
# selected provider"). The choice is kept per provider in the per-user
# store as voice.voice.<provider>, so switching provider and back keeps
# it; saving the provider's default clears it.

VOICE_ID = voice_catalogue.SETTING_ID


def _voice_note(provider: str) -> str:
    label = voice_providers.label(provider).split(" (")[0]
    if voice_catalogue.wired(provider):
        return f"Your {label} calls use this voice from your next call."
    today = voice_catalogue.today(provider)
    keep = f"keep {today['name']}" if today else "keep their current voice"
    return (f"Saved for your {label} calls. They {keep} until {label} "
            "is connected to the voice you choose.")


def _voice_model(email: str) -> Setting:
    provider = voice_providers.chosen_name(email)
    default = voice_catalogue.default(provider) or ""
    value = voice_catalogue.saved_value(email, provider)
    effective = value or default
    return Setting(
        id=VOICE_ID, section="Voice", title="Voice",
        description=f"The Overseer's voice on your {voice_providers.label(provider)} calls.",
        keywords=["voice", "overseer", "speaker", "accent", "british", "sample",
                  "preview", "listen", "change voice", "helen", "fola"],
        control=SettingControl(
            kind="select",
            options=[SettingOption(value=v["id"], label=v["name"], description=v["description"],
                                   sample=voice_catalogue.sample_url(v), seconds=v.get("seconds"))
                     for v in voice_catalogue.voices(provider)],
            value=value, default=default, effective=effective,
            note=_voice_note(provider)))


def _update_voice(body: SettingUpdate, email: str) -> Setting:
    provider = voice_providers.chosen_name(email)
    raw = (body.value or "").strip()
    if raw and voice_catalogue.find(provider, raw) is None:
        raise ApiError(422, "invalid_value",
                       f"{raw!r} is not a {voice_providers.label(provider)} voice.")
    voice_catalogue.save(email, provider, raw or None)
    return _voice_model(email)


def _themes() -> dict | None:
    return ui_gate.bundle_themes(ui_gate.GATE.bundle())


def _theme_model(entry_id: str, themes: dict, email: str) -> Setting:
    kind, title, desc, keywords = _THEME_ENTRIES[entry_id]
    key = "styles" if kind == "style" else "palettes"
    saved = user_settings.get(PATHS.root, email)
    choice = ui_gate.resolve_theme(themes, saved)
    options = []
    for e in themes[key]:
        if not isinstance(e, dict) or not isinstance(e.get("id"), str):
            continue
        label = str(e.get("label") or e["id"])
        if kind == "palette" and e.get("mode") in ("light", "dark"):
            label = f"{label} ({e['mode']})"
        options.append(SettingOption(value=e["id"], label=label))
    effective = choice.style if kind == "style" else choice.palette
    if kind == "palette":
        own = custom_palettes.find(saved, saved.get(entry_id))
        if own is not None and own.get("base") in ui_gate.theme_ids(themes, "palette"):
            effective = own["name"]
        options += [SettingOption(value=p["name"], label=f"{p['name']} (custom)")
                    for p in custom_palettes.saved_list(saved)]
    value = saved.get(entry_id)
    return Setting(
        id=entry_id, section="Theme", title=title, description=desc,
        keywords=list(keywords),
        control=SettingControl(
            kind="select", options=options,
            value=value if isinstance(value, str) else None,
            default=str(themes["default"].get(kind)),
            effective=effective))


PALETTES_ENTRY = "theme.custom_palettes"


def _palettes_model(themes: dict, email: str) -> Setting:
    saved = user_settings.get(PATHS.root, email)
    return Setting(
        id=PALETTES_ENTRY, section="Theme", title="Custom palettes",
        description=("Your own colours over a preset palette. Save them by name and pick "
                     "them under Your saved palettes above. Export and import as YAML."),
        keywords=["theme", "palette", "custom", "colour", "color", "yaml", "import",
                  "export", "pin", "advanced", "save", "saved", "rename", "delete"],
        control=PalettesControl(
            kind="custom_palettes",
            palettes=[CustomPalette(**{k: p.get(k) for k in ("name", "base", "mode")},
                                    variables=p.get("variables") or {})
                      for p in custom_palettes.saved_list(saved)
                      if isinstance(p.get("base"), str)],
            tokens=[t for t in themes.get("color_tokens", ()) if isinstance(t, str)]))


def _fingerprint(email: str) -> list[str]:
    root = PATHS.root
    return ["settings", email,
            file_fingerprint([wl.overrides_path(root),
                              user_settings.store_path(root),
                              ui_gate.GATE.dist / ui_gate.MANIFEST_NAME,
                              root / "agent" / "runtime" / "reflect.env"])]


def build_router(require_user) -> APIRouter:
    r = APIRouter()

    @r.get("/settings", response_model=SettingList, operation_id="list_settings",
           responses={304: {"description": "Not modified"}})
    def list_settings(request: Request, email: str = Depends(require_user)):
        def read() -> SettingList:
            themes = _themes()
            items = ([_theme_model(k, themes, email) for k in _THEME_ENTRIES]
                     if themes is not None else [])
            items.append(_motion_model(email))
            # The custom palette editor (TH5) after Motion, which sits
            # directly under the picker (MO2).
            if themes is not None:
                items.append(_palettes_model(themes, email))
            if profile_pictures.roster():
                items.append(_picture_model(email))
            items.append(_record_model(email))
            if reflect_voice.mode(email) in ("T1", "T2"):
                items.append(_reflect_ack_model(email))
                items.append(_replies_model(email))
                items.append(_chime_model(email))
            items.append(_provider_model(email))
            items.append(_voice_model(email))
            items.append(_reply_display_model(email))
            items.append(_notify_email_model(email))
            items.append(_notify_push_model(email))
            items += [_notify_kind_model(i, email) for i in NOTIFY_KIND_IDS]
            items += [m for e in _settings.registry() if (m := _to_model(e, email))]
            return SettingList(items=items)
        return conditional_json(request, _fingerprint(email), read)

    @r.put("/settings/{setting_id}", response_model=Setting, operation_id="update_setting")
    def update_setting(setting_id: str, body: SettingUpdate,
                       email: str = Depends(require_user)):
        if setting_id in _THEME_ENTRIES:
            return _update_theme(setting_id, body, email)
        if setting_id == PALETTES_ENTRY:
            return _update_palettes(body, email)
        if not isinstance(body.value, (str, type(None))):
            raise ApiError(422, "invalid_value", "This setting takes a string or null.")
        if setting_id == MOTION_ID:
            return _update_motion(body, email)
        if setting_id == PICTURE_ID:
            return _update_picture(body, email)
        if setting_id == RECORD_ID:
            return _update_record(body, email)
        if setting_id == REFLECT_ACK_ID:
            return _update_reflect_ack(body, email)
        if setting_id == REPLIES_ID:
            return _update_on_off(REPLIES_ID, body, email, _replies_model)
        if setting_id == CHIME_ID:
            return _update_on_off(CHIME_ID, body, email, _chime_model)
        if setting_id == PROVIDER_ID:
            return _update_provider(body, email)
        if setting_id == VOICE_ID:
            return _update_voice(body, email)
        if setting_id == REPLY_DISPLAY_ID:
            return _update_reply_display(body, email)
        if setting_id == NOTIFY_EMAIL_ID:
            return _update_notify_email(body, email)
        if setting_id == NOTIFY_PUSH_ID:
            return _update_notify_push(body, email)
        if setting_id in NOTIFY_KIND_IDS:
            return _update_notify_kind(setting_id, body, email)
        entry = next((e for e in _settings.registry() if e.id == setting_id), None)
        flag = _flag_for(setting_id) if entry else None
        if entry is None or flag is None:
            raise ApiError(404, "not_found", f"No setting {setting_id!r}.")
        raw = (body.value or "").strip()
        if raw and raw.upper() not in flag.treatment_keys:
            raise ApiError(422, "invalid_value",
                           f"{raw!r} is not one of {', '.join(flag.treatment_keys)}.")
        wl.set_overrides(PATHS.root, email, {flag.key: raw.upper() or None})
        return _to_model(entry, email)

    return r


def _update_theme(setting_id: str, body: SettingUpdate, email: str) -> Setting:
    themes = _themes()
    if themes is None:
        raise ApiError(503, "no_bundle",
                       "The dashboard bundle is not available, so themes cannot be checked.")
    kind = _THEME_ENTRIES[setting_id][0]
    if not isinstance(body.value, (str, type(None))):
        raise ApiError(422, "invalid_value", f"A {kind} is an id string or null.")
    raw = (body.value or "").strip()
    own = (custom_palettes.find(user_settings.get(PATHS.root, email), raw)
           if kind == "palette" else None)
    if raw and raw not in ui_gate.theme_ids(themes, kind) and own is None:
        raise ApiError(422, "invalid_value", f"{raw!r} is not a {kind} in this build.")
    user_settings.put(PATHS.root, email, {setting_id: raw or None})
    return _theme_model(setting_id, themes, email)


def _update_palettes(body: SettingUpdate, email: str) -> Setting:
    """Save the whole list (design 7.7): every key a colour token in the
    manifest, every value a hex colour and nothing else, because the gate
    writes the values into a style attribute. null clears the list."""
    themes = _themes()
    if themes is None:
        raise ApiError(503, "no_bundle",
                       "The dashboard bundle is not available, so palettes cannot be checked.")
    if isinstance(body.value, str):
        raise ApiError(422, "invalid_value", "Custom palettes are a list, not a string.")
    if body.value is None:
        user_settings.put(PATHS.root, email, {PALETTES_ENTRY: None})
        return _palettes_model(themes, email)
    try:
        clean = custom_palettes.validate([p.model_dump() for p in body.value], themes)
    except custom_palettes.PaletteError as exc:
        raise ApiError(422, "invalid_value", str(exc)) from exc
    user_settings.put(PATHS.root, email, {PALETTES_ENTRY: clean or None})
    return _palettes_model(themes, email)
