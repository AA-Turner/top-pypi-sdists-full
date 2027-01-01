"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class GrokChatChoice(ApiModel):
    index: Optional[int] = None
    role: Optional[str] = None
    content: Optional[str] = None
    finish_reason: Optional[str] = None

@dataclass
class GrokChatUsage(ApiModel):
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None

@dataclass
class GrokChatResponse(ApiModel):
    id: Optional[str] = None
    model: Optional[str] = None
    choices: Optional[list[GrokChatChoice]] = None
    usage: Optional[GrokChatUsage] = None

@dataclass
class GrokEncounterReason(ApiModel):
    encounterreasonid: Optional[str] = None
    laterality: Optional[str] = None

@dataclass
class GrokHpiFinding(ApiModel):
    findingid: Optional[str] = None
    findingnote: Optional[str] = None
    freetext: Optional[str] = None
    selectedoptions: Optional[list[JsonValue]] = None

@dataclass
class GrokHpiSentence(ApiModel):
    sentenceid: Optional[str] = None
    sentencenote: Optional[str] = None
    findings: Optional[list[GrokHpiFinding]] = None

@dataclass
class GrokHpiParagraph(ApiModel):
    paragraphid: Optional[str] = None
    templateid: Optional[str] = None
    sentences: Optional[list[GrokHpiSentence]] = None

@dataclass
class GrokHpiTemplateData(ApiModel):
    templateid: Optional[str] = None
    templatenote: Optional[str] = None

@dataclass
class UpdateHPIFindingsForEncounterRequest(ApiModel):
    hpi: Optional[list[GrokHpiParagraph]] = None
    hpitoros: Optional[bool] = None
    replacesectionnote: Optional[bool] = None
    sectionnote: Optional[str] = None
    templatedata: Optional[list[GrokHpiTemplateData]] = None
    reportedby: Optional[str] = None
