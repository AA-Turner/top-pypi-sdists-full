"""Which speech recognition group an agent listens with after a voice edit.

A voice pick changes only how the agent speaks. The group `voice.asr` names
stays as it is while it listens in `agent.language`, so an ASR the user set up,
such as Deepgram Flux, survives. Otherwise the agent listens with the builder's
own group, set up for that language.

"Listens" follows what the ASR engine does when it starts: the agent's
language must be a `language_map` key, and every key must be the agent's
language or one of `additional_languages`, else the engine refuses to start. A
model without `language_map` gets the engine's default entry, which for some
providers is English whatever the agent's language.
"""

from dataclasses import dataclass
from typing import Any, Collection, Dict, FrozenSet, Optional

from ruamel.yaml.comments import CommentedMap

from rasa.api.voice.asr.v1.deepgram.constants import DEFAULT_NOVA_MODEL
from rasa.api.voice.asr.v1.deepgram_flux.constants import (
    DEFAULT_MODEL as DEFAULT_FLUX_MODEL,
)
from rasa.builder._yaml_comments import pop_trailing_comment, put_trailing_comment
from rasa.mantle.config.agent_spec import DEFAULT_AGENT_LANGUAGE

# Id of the speech recognition group the builder writes and may rewrite.
ASR_GROUP_ID = "voice_asr"

# The provider of the group the builder writes when it has none.
ASR_PROVIDER = "deepgram"

FLUX_ASR_PROVIDER = "deepgram_flux"

# Flux model that recognises any language other than English.
FLUX_MULTILINGUAL_MODEL = "flux-general-multi"

# The language a provider's default entry listens in, when it is fixed rather
# than the agent's language (`get_default_config` of each ASR engine). A
# deprecated top-level `language` overrides it. Flux is handled on its own,
# since its entry language is only a hint to the model.
_FIXED_DEFAULT_LANGUAGE: Dict[str, str] = {
    ASR_PROVIDER: "en",
    "speechmatics": "en",
    "azure": "en-US",
}


@dataclass(frozen=True)
class AsrWrite:
    """What a voice edit writes on the speech recognition side.

    Attributes:
        group: The builder's group that `voice.asr` names after the edit, to
            upsert into `model_groups` unless it is already there, or None to
            leave `voice.asr` and the groups as they are.
        unused_group_id: The id of the user's group `voice.asr` named before,
            which the agent no longer listens with, or None.
        reset: Whether the builder's group had a setup the builder cannot move
            to the language, such as another provider, and was replaced by a
            Nova group, dropping that setup.
    """

    group: Optional[Dict[str, Any]]
    unused_group_id: Optional[str] = None
    reset: bool = False

    @property
    def pointer(self) -> Optional[str]:
        """Return the group `voice.asr` names after the edit, None to keep it."""
        return ASR_GROUP_ID if self.group is not None else None


def asr_group(language: str) -> Dict[str, Any]:
    """Return the builder's Nova group that listens in `language`."""
    return {
        "id": ASR_GROUP_ID,
        "models": [
            {
                "provider": ASR_PROVIDER,
                "language_map": {language: _nova_entry(language)},
            }
        ],
    }


def decide_asr_write(
    pointer: Any,
    groups: Any,
    language: str,
    additional_languages: Collection[str] = (),
) -> AsrWrite:
    """Return what a voice edit writes so the agent listens in `language`.

    The builder's group is edited in place when it is kept.

    Args:
        pointer: The value of `voice.asr` in `agent.yml`, if any.
        groups: The `model_groups` list of `integrations.yml`.
        language: `agent.language` after the edit.
        additional_languages: `additional_languages` of `agent.yml`.

    Returns:
        No change when the group `pointer` names listens in `language`. Else
        the builder's group: as it is when it already listens, else moved to
        `language` when the builder knows its provider, else a new Nova group,
        reported as a reset when it replaced an existing one. When `pointer`
        named a user's group, its id is reported as unused.
    """
    allowed = frozenset({language, *additional_languages})
    named = find_group(groups, pointer) if isinstance(pointer, str) else None
    if named is not None and _listens_in(named, language, allowed):
        return AsrWrite(group=None)
    existing = find_group(groups, ASR_GROUP_ID)
    unused = pointer if named is not None and named is not existing else None
    if existing is not None and _listens_in(existing, language, allowed):
        return AsrWrite(group=existing, unused_group_id=unused)
    group = _builder_group(existing, language, allowed)
    return AsrWrite(
        group=group,
        unused_group_id=unused,
        reset=existing is not None and group is not existing,
    )


def _builder_group(
    existing: Optional[Dict[str, Any]], language: str, allowed: FrozenSet[str]
) -> Any:
    """Return the builder's group, set up to listen in `language`.

    When it lists one Deepgram model with a `language_map` and no deprecated
    top-level `language` or `model`, the existing group is edited in place: it
    loses the keys the engine refuses, gains an entry in `language` if it has
    none, and keeps everything else, comments included. Any other shape is
    replaced by a Nova group.
    """
    model = _single_model(existing) if existing is not None else None
    provider = _provider(model) if model is not None else None
    if model is None or provider not in (ASR_PROVIDER, FLUX_ASR_PROVIDER):
        return asr_group(language)
    language_map = model.get("language_map")
    if not isinstance(language_map, dict) or _has_deprecated_fields(model):
        return asr_group(language)
    # What follows the map, such as the blank line before the next group, sits
    # on its last key, which may be one that is deleted.
    trailing = pop_trailing_comment(language_map)
    for key in [key for key in language_map if key not in allowed]:
        del language_map[key]
    if language not in language_map:
        entry = (
            _flux_entry(language)
            if provider == FLUX_ASR_PROVIDER
            else _nova_entry(language)
        )
        # A ruamel node, so the blank line after the last group can sit on it.
        language_map[language] = CommentedMap(entry)
    put_trailing_comment(language_map, trailing)
    return existing


def _nova_entry(language: str) -> Dict[str, str]:
    # Nova sends a missing model as `model=None`, which Deepgram rejects.
    return {"language": language, "model": DEFAULT_NOVA_MODEL}


def _flux_entry(language: str) -> Dict[str, str]:
    if _primary(language) == DEFAULT_AGENT_LANGUAGE:
        return {"model": DEFAULT_FLUX_MODEL}
    return {"language": _primary(language), "model": FLUX_MULTILINGUAL_MODEL}


def _primary(language: str) -> str:
    return language.split("-", 1)[0].strip().lower()


def find_group(groups: Any, group_id: str) -> Optional[Dict[str, Any]]:
    """Return the group with `group_id` in `groups`, or None.

    The runtime strips `voice.asr` but matches group ids exactly, so only
    `group_id` is stripped.
    """
    for group in groups if isinstance(groups, list) else []:
        if isinstance(group, dict) and group.get("id") == group_id.strip():
            return group
    return None


def _single_model(group: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    models = group.get("models")
    if isinstance(models, list) and len(models) == 1 and isinstance(models[0], dict):
        return models[0]
    return None


def _provider(model: Dict[str, Any]) -> Optional[str]:
    """Return the engine id of `model`, as the runtime reads it."""
    provider = model.get("provider")
    return provider.strip().lower() if isinstance(provider, str) else None


def _listens_in(group: Dict[str, Any], language: str, allowed: FrozenSet[str]) -> bool:
    """Return whether the ASR engine of `group` starts and listens in `language`.

    Args:
        group: A speech model group of `integrations.yml`.
        language: `agent.language`.
        allowed: `language` and the agent's `additional_languages`, the only
            `language_map` keys the engine accepts.
    """
    model = _single_model(group)
    if model is None:
        return False
    language_map = model.get("language_map")
    if language_map is None:
        return _default_listens_in(model, language)
    if not isinstance(language_map, dict) or _has_deprecated_fields(model):
        return False
    return language in language_map and set(language_map) <= allowed


def _has_deprecated_fields(model: Dict[str, Any]) -> bool:
    """Return whether `model` sets the deprecated top-level `language` or `model`.

    Next to a `language_map`, the engine refuses them.
    """
    return model.get("language") is not None or model.get("model") is not None


def _default_listens_in(model: Dict[str, Any], language: str) -> bool:
    """Return whether the default entry of a model without `language_map` fits.

    A deprecated top-level `language` sets the entry's language. A provider the
    builder does not know is trusted to listen in any language.
    """
    provider = _provider(model)
    top_language = model.get("language")
    top_language = top_language if isinstance(top_language, str) else None
    if provider == FLUX_ASR_PROVIDER:
        flux_model = model.get("model") or DEFAULT_FLUX_MODEL
        if flux_model != FLUX_MULTILINGUAL_MODEL:
            # The language is only a hint; the English model hears English.
            return _primary(language) == DEFAULT_AGENT_LANGUAGE
    spoken = top_language or _FIXED_DEFAULT_LANGUAGE.get(provider or "")
    return spoken is None or _primary(spoken) == _primary(language)
