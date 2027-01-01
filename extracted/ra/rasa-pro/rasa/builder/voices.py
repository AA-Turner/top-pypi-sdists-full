"""The voices an agent can speak with, and how a chosen voice is written.

This table is the single source of the voice menu: Studio renders its picker
from `GET /voices` and `PATCH /behavior` accepts only a voice listed here.
Adding a voice is one row in `_VOICES`; adding a provider is its rows plus one
entry in `_VOICE_KEY`.

A chosen voice is written as `voice.tts` in `agent.yml`, naming a speech model
group in `integrations.yml` that Studio owns. The speech recognition group that
`voice.asr` names stays as it is while it listens in the agent's language; else
the builder's own group gets an entry in that language (see
`rasa.builder._voice_asr`). A new agent gets a random voice in its
language: a Deepgram Flux voice, else an Aura voice. When no listed voice speaks
its language, it gets an English Flux voice.
"""

import io
import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.error import YAMLError

from rasa.builder._voice_asr import AsrWrite, decide_asr_write, find_group
from rasa.builder._yaml_comments import pop_trailing_comment, put_trailing_comment
from rasa.builder.agent_id import round_trip_yaml
from rasa.builder.models import VoiceInfo
from rasa.mantle.config.agent_spec import DEFAULT_AGENT_LANGUAGE
from rasa.shared.constants import CONFIG_ADDITIONAL_LANGUAGES_KEY
from rasa.shared.project_structure import MANTLE_AGENT_FILE, MANTLE_INTEGRATIONS_FILE

# Id of the speech synthesis group the builder writes and may rewrite.
TTS_GROUP_ID = "voice_tts"

# The voice the Inspector speaks with when `voice.tts` is unset
# (`DeepgramTTS.get_default_config`).
INSPECTOR_VOICE = {"provider": "deepgram", "voice": "aura-2-thalia-en"}

# Speech providers of the listed voices.
AURA_PROVIDER = "deepgram"
FLUX_PROVIDER = "deepgram_flux"

# Top-level keys of a TTS model that the engine refuses next to `language_map`.
_TTS_DEPRECATED_KEYS: Tuple[str, ...] = ("language", "voice", "model")

# Providers a random voice is drawn from, the first that speaks the language.
RANDOM_VOICE_PROVIDERS: Tuple[str, ...] = (FLUX_PROVIDER, AURA_PROVIDER)

# Key in a `language_map` entry that names the voice, per provider.
_VOICE_KEY: Dict[str, str] = {AURA_PROVIDER: "model", FLUX_PROVIDER: "model"}


@dataclass(frozen=True)
class Voice:
    """One voice the agent may speak with."""

    provider: str
    voice: str
    name: str
    language: str
    gender: str
    accent: str
    traits: str


def _aura(name: str, gender: str, accent: str, traits: str, lang: str = "en") -> Voice:
    return Voice(
        provider=AURA_PROVIDER,
        voice=f"aura-2-{name}-{lang}",
        name=name.capitalize(),
        language=lang,
        gender=gender,
        accent=accent,
        traits=traits,
    )


def _flux(name: str, gender: str, accent: str, traits: str, lang: str = "en") -> Voice:
    return Voice(
        provider=FLUX_PROVIDER,
        voice=f"flux-{name}-{lang}",
        name=name.capitalize(),
        language=lang,
        gender=gender,
        accent=accent,
        traits=traits,
    )


def _flux_french(name: str, gender: str) -> Voice:
    # Deepgram lists only the gender of its French Flux voices.
    return _flux(name, gender, "French", "", lang="fr")


_F, _M = "female", "male"

# Deepgram Aura-2, from https://developers.deepgram.com/docs/tts-models.
_VOICES: List[Voice] = [
    _aura("thalia", _F, "American", "Clear, Confident, Energetic, Enthusiastic"),
    _aura("amalthea", _F, "Filipino", "Engaging, Natural, Cheerful"),
    _aura("andromeda", _F, "American", "Casual, Expressive, Comfortable"),
    _aura("apollo", _M, "American", "Confident, Comfortable, Casual"),
    _aura("arcas", _M, "American", "Natural, Smooth, Clear, Comfortable"),
    _aura("aries", _M, "American", "Warm, Energetic, Caring"),
    _aura("asteria", _F, "American", "Clear, Confident, Knowledgeable, Energetic"),
    _aura("athena", _F, "American", "Calm, Smooth, Professional"),
    _aura("atlas", _M, "American", "Enthusiastic, Confident, Approachable, Friendly"),
    _aura("aurora", _F, "American", "Cheerful, Expressive, Energetic"),
    _aura("callista", _F, "American", "Clear, Energetic, Professional, Smooth"),
    _aura("cora", _F, "American", "Smooth, Melodic, Caring"),
    _aura("cordelia", _F, "American", "Approachable, Warm, Polite"),
    _aura("delia", _F, "American", "Casual, Friendly, Cheerful, Breathy"),
    _aura("draco", _M, "British", "Warm, Approachable, Trustworthy, Baritone"),
    _aura("electra", _F, "American", "Professional, Engaging, Knowledgeable"),
    _aura("harmonia", _F, "American", "Empathetic, Clear, Calm, Confident"),
    _aura("helena", _F, "American", "Caring, Natural, Positive, Friendly, Raspy"),
    _aura("hera", _F, "American", "Smooth, Warm, Professional"),
    _aura("hermes", _M, "American", "Expressive, Engaging, Professional"),
    _aura("hyperion", _M, "Australian", "Caring, Warm, Empathetic"),
    _aura("iris", _F, "American", "Cheerful, Positive, Approachable"),
    _aura("janus", _F, "American", "Southern, Smooth, Trustworthy"),
    _aura("juno", _F, "American", "Natural, Engaging, Melodic, Breathy"),
    _aura("jupiter", _M, "American", "Expressive, Knowledgeable, Baritone"),
    _aura("luna", _F, "American", "Friendly, Natural, Engaging"),
    _aura("mars", _M, "American", "Smooth, Patient, Trustworthy, Baritone"),
    _aura("minerva", _F, "American", "Positive, Friendly, Natural"),
    _aura("neptune", _M, "American", "Professional, Patient, Polite"),
    _aura("odysseus", _M, "American", "Calm, Smooth, Comfortable, Professional"),
    _aura("ophelia", _F, "American", "Expressive, Enthusiastic, Cheerful"),
    _aura("orion", _M, "American", "Approachable, Comfortable, Calm, Polite"),
    _aura("orpheus", _M, "American", "Professional, Clear, Confident, Trustworthy"),
    _aura("pandora", _F, "British", "Smooth, Calm, Melodic, Breathy"),
    _aura("phoebe", _F, "American", "Energetic, Warm, Casual"),
    _aura("pluto", _M, "American", "Smooth, Calm, Empathetic, Baritone"),
    _aura("saturn", _M, "American", "Knowledgeable, Confident, Baritone"),
    _aura("selene", _F, "American", "Expressive, Engaging, Energetic"),
    _aura("theia", _F, "Australian", "Expressive, Polite, Sincere"),
    _aura("vesta", _F, "American", "Natural, Expressive, Patient, Empathetic"),
    _aura("zeus", _M, "American", "Deep, Trustworthy, Smooth"),
    _aura(
        "agathe",
        _F,
        "French",
        "Charismatic, Cheerful, Enthusiastic, Friendly, Natural",
        lang="fr",
    ),
    _aura(
        "hector",
        _M,
        "French",
        "Confident, Empathetic, Expressive, Friendly, Patient",
        lang="fr",
    ),
    # Deepgram Flux, from https://developers.deepgram.com/docs/flux-tts/voices.
    _flux("hannah", _F, "American", "Clear, Confident, Thoughtful, Pleasant, Nice"),
    _flux("kit", _M, "British", "Friendly, Energetic, Thoughtful, Calm, Helpful"),
    _flux("alexis", _F, "American", "Clear, Professional, Calm, Caring, Empathetic"),
    _flux("cliff", _M, "American", "Deep, Confident, Calm, Raspy, Clear"),
    _flux("sienna", _F, "American", "Clear, Professional, Calm, Warm, Caring"),
    _flux("cole", _M, "American", "Friendly, Clear, Interesting, Energetic, Engaging"),
    _flux(
        "brooke", _F, "American", "Friendly, Intelligent, Fast, Confident, Energetic"
    ),
    _flux(
        "colin", _M, "British", "Warm, Friendly, Trustworthy, Confident, Authoritative"
    ),
    _flux("gemma", _F, "British", "Friendly, Kind, Approachable, Caring, Happy"),
    _flux("haley", _F, "American", "Clear, Professional, Caring, Calm, Empathetic"),
    _flux(
        "heather", _F, "American", "Clear, Engaging, Energetic, Friendly, Thoughtful"
    ),
    _flux("miles", _M, "American", "Clear, Calm, Professional, Confident, Sincere"),
    _flux("sean", _M, "British", "Friendly, Kind, Caring, Calming"),
    _flux("bree", _F, "American", "Friendly, Sweet, Kind"),
    _flux("brittany", _F, "American", "Confident, Kind, Soft"),
    _flux("bruce", _M, "American", "Friendly, Kind, Natural, Believable, Engaged"),
    _flux("conor", _M, "British", "Confident, Deep, Friendly, Relaxed"),
    _flux("donovan", _M, "American", "Professional, Calm, Thoughtful"),
    _flux("drew", _M, "American", "Confident, Relaxed, Soft, Young, Calm"),
    _flux("elise", _F, "American", "Clear, Professional, Calm, Caring, Empathetic"),
    _flux(
        "jack", _M, "British", "Confident, Thoughtful, Friendly, Professional, Clear"
    ),
    _flux("kai", _M, "Singaporean", "Clear, Calm, Professional, Knowledgeable, Caring"),
    _flux("kelsey", _F, "American", "Clear, Professional, Caring, Calm, Empathetic"),
    _flux("maeve", _F, "Irish", "Friendly, Energetic, Confident, Gentle, Calm"),
    _flux(
        "marcelo", _M, "Filipino", "Clear, Calm, Professional, Knowledgeable, Caring"
    ),
    _flux("marcus", _M, "American", "Friendly, Helpful, Smooth, Professional, Kind"),
    _flux(
        "meena", _F, "Indian", "Empathetic, Professional, Calm, Reassuring, Satisfying"
    ),
    _flux("meghan", _F, "American", "Friendly, Nice, Energetic, Kind, Confident"),
    _flux("naveen", _M, "Indian", "Clear, Professional, Knowledgeable, Calm, Caring"),
    _flux("paige", _F, "American", "Clear, Professional, Calm, Comfortable, Caring"),
    _flux(
        "priya", _F, "Indian", "Confident, Empathetic, Professional, Calm, Reassuring"
    ),
    _flux(
        "rufus", _M, "British", "Friendly, Confident, Intelligent, Gentle, Enthusiastic"
    ),
    _flux("sharon", _F, "Australian", "Formal, Calm, Relaxed, Confident"),
    _flux("tanner", _M, "British", "Professional, Calm, Confident"),
    _flux("wade", _M, "American", "Warm, Confident, Clear, Enthusiastic, Friendly"),
    _flux("wes", _M, "American", "Thoughtful, Friendly, Warm, Interesting"),
    _flux_french("arnaud", _M),
    _flux_french("benoit", _M),
    _flux_french("brigitte", _F),
    _flux_french("camille", _F),
    _flux_french("chloe", _F),
    _flux_french("florian", _M),
    _flux_french("julien", _M),
    _flux_french("mathieu", _M),
    _flux_french("pierre", _M),
    _flux_french("thierry", _M),
    _flux_french("veronique", _F),
    _flux_french("yasmine", _F),
]


def list_voices() -> List[VoiceInfo]:
    """Return the voice menu."""
    return [
        VoiceInfo(
            provider=voice.provider,
            voice=voice.voice,
            name=voice.name,
            language=voice.language,
            gender=voice.gender,
            accent=voice.accent,
            traits=voice.traits,
        )
        for voice in _VOICES
    ]


def find_voice(provider: str, voice: str) -> Optional[Voice]:
    """Return the listed voice `voice` of `provider`, or None."""
    for candidate in _VOICES:
        if candidate.provider == provider and candidate.voice == voice:
            return candidate
    return None


def primary_language(language: str) -> str:
    """Return the primary subtag of a BCP 47 code, e.g. `en` for `en-US`."""
    return language.split("-", 1)[0].strip().lower()


def tts_group(voice: Voice, language: str) -> Dict[str, Any]:
    """Return the `integrations.yml` model group that speaks with `voice`.

    Args:
        voice: The listed voice.
        language: `agent.language`, the key of the `language_map` entry.
    """
    entry = {_VOICE_KEY[voice.provider]: voice.voice}
    return {
        "id": TTS_GROUP_ID,
        "models": [{"provider": voice.provider, "language_map": {language: entry}}],
    }


def voice_of_group(group: Any, language: str) -> Optional[Dict[str, str]]:
    """Return `{provider, voice}` that a speech model group speaks with.

    Reads the `language_map` entry of `language`, then the model itself.

    Args:
        group: A `model_groups` entry of `integrations.yml`.
        language: `agent.language`.

    Returns:
        The provider and voice, or None when the group does not name one in a
        way the builder knows.
    """
    if not isinstance(group, dict):
        return None
    models = group.get("models")
    if not isinstance(models, list) or len(models) != 1:
        return None
    model = models[0]
    if not isinstance(model, dict):
        return None
    provider = model.get("provider")
    if not isinstance(provider, str) or provider not in _VOICE_KEY:
        return None
    key = _VOICE_KEY[provider]
    language_map = model.get("language_map")
    entry = language_map.get(language) if isinstance(language_map, dict) else None
    value = entry.get(key) if isinstance(entry, dict) else model.get(key)
    if not isinstance(value, str) or not value:
        return None
    return {"provider": provider, "voice": value}


def voices_in(language: str) -> List[Voice]:
    """Return the listed voices that speak `language`, e.g. `fr` for `fr-CA`."""
    primary = primary_language(language)
    return [voice for voice in _VOICES if voice.language == primary]


def random_voice(language: str, rng: Optional[random.Random] = None) -> Voice:
    """Return a random listed voice that speaks `language`.

    The voice comes from the first provider in `RANDOM_VOICE_PROVIDERS` with a
    voice in `language`: a Flux voice, else an Aura voice. When no listed voice
    speaks `language`, it is an English Flux voice.

    Args:
        language: `agent.language` of the agent.
        rng: The random source, for tests.
    """
    choice = (rng or random).choice
    for candidates in (voices_in(language), voices_in(DEFAULT_AGENT_LANGUAGE)):
        for provider in RANDOM_VOICE_PROVIDERS:
            of_provider = [voice for voice in candidates if voice.provider == provider]
            if of_provider:
                return choice(of_provider)
    raise ValueError("The voice menu has no English voice.")


@dataclass(frozen=True)
class VoiceWrite:
    """The files a voice edit wrote, and what it left behind.

    Attributes:
        files: The text of `agent.yml` and `integrations.yml`, keyed by path
            relative to the project folder.
        unused_asr_group_id: The id of the user's speech recognition group
            that `voice.asr` no longer names, or None.
        asr_group_reset: Whether the builder's speech recognition group was
            replaced by a Nova group, dropping a setup the builder cannot move
            to the language.
        failing_tts_group_id: The id of the user's speech synthesis group that
            the TTS engine refuses in the language, or None. Only a language
            edit reports it; the builder never changes that group.
    """

    files: Dict[str, str]
    unused_asr_group_id: Optional[str] = None
    asr_group_reset: bool = False
    failing_tts_group_id: Optional[str] = None


def write_voice(
    agent_text: str, integrations_text: Optional[str], voice: Voice, language: str
) -> VoiceWrite:
    """Return `agent.yml` and `integrations.yml` with `voice` written into both.

    `agent.yml` names the builder's speech synthesis group as `voice.tts`, and
    `integrations.yml` gets that group, replaced in place or appended. The
    speech recognition side changes only when the group `voice.asr` names does
    not listen in `language` (see `decide_asr_write`). Comments and every other
    key survive.

    Args:
        agent_text: Text of `agent.yml`.
        integrations_text: Text of `integrations.yml`, or None when missing.
        voice: The voice to speak with.
        language: `agent.language`, the key of the `language_map` entries.

    Returns:
        The text of both files, the user's speech recognition group the agent
        no longer listens with, and whether the builder's group was reset.
    """
    yaml = round_trip_yaml()
    agent = yaml.load(agent_text)
    section = agent.setdefault("voice", CommentedMap())
    section["tts"] = TTS_GROUP_ID

    # Same layout as the project templates, so untouched lines keep their indent.
    yaml.indent(mapping=2, sequence=4, offset=2)
    integrations = yaml.load(integrations_text or "") or CommentedMap()
    groups = integrations.get("model_groups")
    if not isinstance(groups, list):
        groups = CommentedSeq()
        integrations["model_groups"] = groups

    asr = _write_groups(
        section,
        groups,
        language,
        _additional_languages(agent),
        _commented(tts_group(voice, language)),
    )

    return VoiceWrite(
        files={
            MANTLE_AGENT_FILE: _dump(yaml, agent),
            MANTLE_INTEGRATIONS_FILE: _dump(yaml, integrations),
        },
        unused_asr_group_id=asr.unused_group_id,
        asr_group_reset=asr.reset,
    )


def write_language(
    agent_text: str, integrations_text: Optional[str], language: str
) -> VoiceWrite:
    """Return the speech groups of an agent whose voice the builder did not write.

    For a language edit while `voice.tts` names a user's group or a voice that
    is not listed. The speech synthesis side is never changed. Its group is
    reported when the TTS engine would refuse it in `language`. The speech
    recognition side follows `language` as on a voice pick (see
    `decide_asr_write`), but only when `voice.asr` names a group in
    `integrations.yml`.

    Args:
        agent_text: Text of `agent.yml`, with the edit already merged.
        integrations_text: Text of `integrations.yml`, or None when missing.
        language: `agent.language` after the edit.

    Returns:
        Both files when the speech recognition side changed, else no files.
        A broken `integrations.yml` gives no files and no report, so the
        validation of the edit reports it instead.
    """
    yaml = round_trip_yaml()
    agent = yaml.load(agent_text)
    section = agent.get("voice") if isinstance(agent, dict) else None
    if not isinstance(section, dict) or integrations_text is None:
        return VoiceWrite(files={})
    yaml.indent(mapping=2, sequence=4, offset=2)
    try:
        integrations = yaml.load(integrations_text)
    except YAMLError:
        return VoiceWrite(files={})
    groups = (
        integrations.get("model_groups") if isinstance(integrations, dict) else None
    )
    if not isinstance(groups, list):
        return VoiceWrite(files={})

    additional_languages = _additional_languages(agent)
    failing_tts = _failing_tts_group_id(
        section.get("tts"), groups, language, additional_languages
    )
    pointer = section.get("asr")
    # A `voice.asr` that names no group is left for the validation to report.
    if not isinstance(pointer, str) or find_group(groups, pointer) is None:
        return VoiceWrite(files={}, failing_tts_group_id=failing_tts)
    asr = _write_groups(section, groups, language, additional_languages)
    if asr.group is None:
        return VoiceWrite(files={}, failing_tts_group_id=failing_tts)
    return VoiceWrite(
        files={
            MANTLE_AGENT_FILE: _dump(yaml, agent),
            MANTLE_INTEGRATIONS_FILE: _dump(yaml, integrations),
        },
        unused_asr_group_id=asr.unused_group_id,
        asr_group_reset=asr.reset,
        failing_tts_group_id=failing_tts,
    )


def _write_groups(
    section: Any,
    groups: Any,
    language: str,
    additional_languages: List[str],
    tts: Optional[Dict[str, Any]] = None,
) -> AsrWrite:
    """Point `voice.asr` at the group that listens in `language` and upsert it.

    `tts`, the builder's speech synthesis group, is upserted too when given.
    The blank lines and comments after the last group stay at the end.

    Args:
        section: The `voice` section of `agent.yml`, edited in place.
        groups: The `model_groups` list of `integrations.yml`, edited in place.
        language: `agent.language`.
        additional_languages: `additional_languages` of `agent.yml`.
        tts: The builder's speech synthesis group to write, or None.

    Returns:
        What was decided for the speech recognition side.
    """
    trailing = pop_trailing_comment(groups)
    asr = decide_asr_write(section.get("asr"), groups, language, additional_languages)
    if asr.pointer is not None:
        section["asr"] = asr.pointer
    if tts is not None:
        _upsert_group(groups, tts)
    # A group edited in place is already in `groups`, with its comments.
    if asr.group is not None and not any(asr.group is group for group in groups):
        _upsert_group(groups, _commented(asr.group))
    put_trailing_comment(groups, trailing)
    return asr


def _failing_tts_group_id(
    pointer: Any, groups: Any, language: str, additional_languages: List[str]
) -> Optional[str]:
    """Return `pointer` when the TTS engine refuses its group in `language`.

    The engine starts only when the agent's language is a `language_map` key,
    every key is the agent's language or one of `additional_languages`, and no
    deprecated top-level `language`, `voice` or `model` sits next to the map.
    A model without `language_map` gets the engine's default entry, keyed by
    the agent's language, so it is not reported. Nor is a group the builder
    cannot read, which the validation of the edit reports.
    """
    group = find_group(groups, pointer) if isinstance(pointer, str) else None
    models = group.get("models") if group is not None else None
    if not isinstance(models, list) or len(models) != 1:
        return None
    model = models[0]
    language_map = model.get("language_map") if isinstance(model, dict) else None
    if not isinstance(language_map, dict):
        return None
    allowed = {language, *additional_languages}
    has_deprecated = any(model.get(key) is not None for key in _TTS_DEPRECATED_KEYS)
    if language in language_map and set(language_map) <= allowed and not has_deprecated:
        return None
    return pointer.strip()


def _additional_languages(agent: Any) -> List[str]:
    """Return `additional_languages` of a loaded `agent.yml`, [] when unset."""
    languages = agent.get(CONFIG_ADDITIONAL_LANGUAGES_KEY)
    if not isinstance(languages, list):
        return []
    return [language for language in languages if isinstance(language, str)]


def _commented(value: Any) -> Any:
    """Return `value` as ruamel nodes, which can carry comments."""
    if isinstance(value, dict):
        return CommentedMap((key, _commented(item)) for key, item in value.items())
    if isinstance(value, list):
        return CommentedSeq(_commented(item) for item in value)
    return value


def _upsert_group(groups: Any, group: Dict[str, Any]) -> None:
    """Replace the group with the id of `group` in `groups`, or append it."""
    for index, existing in enumerate(groups):
        if isinstance(existing, dict) and existing.get("id") == group["id"]:
            groups[index] = group
            return
    groups.append(group)


def _dump(yaml: Any, document: Any) -> str:
    """Return `document` as text, the way `yaml` writes it."""
    stream = io.StringIO()
    yaml.dump(document, stream)
    return stream.getvalue()
