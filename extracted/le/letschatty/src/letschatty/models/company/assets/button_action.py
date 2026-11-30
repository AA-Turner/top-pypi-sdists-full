"""Acción de botón: «al tocar este botón, hacé esto» (y, si querés, que la IA no conteste).

Spec: utnlabs `docs/acciones-de-boton-spec.md`. Colección `button_actions`. Lo configura la empresa; lo
ejecuta api-chatty en `MessageProcessor._resto_del_mensaje`, antes de la entrada del chat. Una acción
puede mandar una respuesta rápida, llamar a un webhook firmado (asíncrono) o poner/sacar una etiqueta, y
decide con `ai_policy` si la IA atiende ese toque.

Sólo un TOQUE dispara: un mensaje de botón de plantilla (`ButtonMessage`: texto + payload) o un
interactivo (`InteractiveMessage`: `reply_id` de un botón o una lista). Un texto tipeado nunca.

El secreto del webhook vive en `webhook_secret` y NUNCA sale por la API ni el frontend (`exclude_fields`);
el frontend ve sólo `webhook_secret_set`.
"""
from __future__ import annotations

from enum import StrEnum
from typing import Any, ClassVar, List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from ...base_models.chatty_asset_model import ChattyAssetPreview, CompanyAssetModel
from ...utils.types.serializer_type import SerializerType
from .destino_externo import validar_url_de_destino

__all__ = [
    "ButtonAction", "ButtonActionPreview", "ButtonTrigger", "ButtonActionStep",
    "ButtonTriggerType", "ButtonMatch", "ButtonActionType", "ButtonAiPolicy",
    "AI_POLICY_CONTEXT_KEY", "HANDLED_BY_ACTION_CONTEXT_KEY",
]

#: Claves que api-chatty estampa en `message.context` cuando un toque tiene acción. cintia-lambdas
#: (cintia-creator) las lee para no contestar. Son contrato entre repos: no renombrar.
HANDLED_BY_ACTION_CONTEXT_KEY = "handled_by_action"
AI_POLICY_CONTEXT_KEY = "ai_policy"

MAX_TRIGGERS = 50
MAX_STEPS = 10
MAX_VALOR = 256


class ButtonTriggerType(StrEnum):
    #: `reply_id` de un botón o una fila de lista interactivos (`InteractiveMessage`).
    REPLY_ID = "reply_id"
    #: `payload` de un botón de plantilla (`ButtonMessage`).
    PAYLOAD = "payload"
    #: Texto del botón de plantilla (para los viejos sin payload útil), opcionalmente de UNA plantilla.
    TEMPLATE_TEXT = "template_text"


class ButtonMatch(StrEnum):
    EXACT = "exact"
    PREFIX = "prefix"


class ButtonActionType(StrEnum):
    FAST_ANSWER = "fast_answer"
    WEBHOOK = "webhook"
    TAG_ADD = "tag_add"
    TAG_REMOVE = "tag_remove"


class ButtonAiPolicy(StrEnum):
    #: La IA no atiende este toque.
    SKIP = "skip"
    #: La IA atiende como siempre.
    CONTINUE = "continue"
    #: La IA no atiende, salvo que una acción haya fallado (entonces atiende de respaldo).
    SKIP_UNLESS_FAILED = "skip_unless_failed"


class ButtonTrigger(BaseModel):
    type: ButtonTriggerType
    value: str = Field(min_length=1, max_length=MAX_VALOR)
    match: ButtonMatch = ButtonMatch.EXACT
    template_name: Optional[str] = Field(
        default=None, max_length=MAX_VALOR,
        description="Sólo con `template_text`: limita el disparador a esa plantilla (vacío = cualquiera)",
    )

    @field_validator("value")
    @classmethod
    def _value(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("El disparador necesita un valor")
        return v

    @model_validator(mode="after")
    def _coherente(self) -> "ButtonTrigger":
        if self.type == ButtonTriggerType.TEMPLATE_TEXT and self.match != ButtonMatch.EXACT:
            raise ValueError("El texto de un botón de plantilla se compara exacto")
        if self.type != ButtonTriggerType.TEMPLATE_TEXT and self.template_name:
            raise ValueError("`template_name` sólo va con `template_text`")
        return self


class ButtonActionStep(BaseModel):
    type: ButtonActionType
    fast_answer_id: Optional[str] = None
    tag_id: Optional[str] = None
    url: Optional[str] = None

    @model_validator(mode="after")
    def _campos(self) -> "ButtonActionStep":
        if self.type == ButtonActionType.FAST_ANSWER and not self.fast_answer_id:
            raise ValueError("`fast_answer` necesita `fast_answer_id`")
        if self.type in (ButtonActionType.TAG_ADD, ButtonActionType.TAG_REMOVE) and not self.tag_id:
            raise ValueError("Poner o sacar una etiqueta necesita `tag_id`")
        if self.type == ButtonActionType.WEBHOOK:
            if not self.url:
                raise ValueError("`webhook` necesita `url`")
            self.url = validar_url_de_destino(self.url)
        return self


class ButtonActionPreview(ChattyAssetPreview):
    enabled: bool = Field(default=True)
    ai_policy: ButtonAiPolicy = Field(default=ButtonAiPolicy.SKIP)

    @classmethod
    def get_projection(cls) -> dict[str, Any]:
        return super().get_projection() | {"enabled": 1, "ai_policy": 1}

    @classmethod
    def from_asset(cls, asset: "ButtonAction") -> "ButtonActionPreview":
        return cls(
            _id=asset.id, name=asset.name, company_id=asset.company_id,
            created_at=asset.created_at, updated_at=asset.updated_at, deleted_at=asset.deleted_at,
            enabled=asset.enabled, ai_policy=asset.ai_policy,
        )


class ButtonAction(CompanyAssetModel):
    name: str = Field(min_length=1, max_length=120)
    enabled: bool = True
    triggers: List[ButtonTrigger] = Field(default_factory=list, max_length=MAX_TRIGGERS)
    actions: List[ButtonActionStep] = Field(default_factory=list, max_length=MAX_STEPS)
    ai_policy: ButtonAiPolicy = ButtonAiPolicy.SKIP
    webhook_secret: Optional[str] = Field(
        default=None, description="Secreto HMAC del webhook. Sólo en la base: nunca sale al frontend ni a la API",
    )

    preview_class: ClassVar[type[ButtonActionPreview]] = ButtonActionPreview
    exclude_fields: ClassVar[dict[SerializerType, set[str]]] = {
        SerializerType.FRONTEND: {"webhook_secret"},
        SerializerType.FRONTEND_ASSET_PREVIEW: {"webhook_secret"},
        SerializerType.API: {"webhook_secret"},
    }

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        v = " ".join(v.split())
        if not v:
            raise ValueError("La acción necesita un nombre")
        return v

    @model_validator(mode="after")
    def _webhook_con_secreto(self) -> "ButtonAction":
        if any(a.type == ButtonActionType.WEBHOOK for a in self.actions) and not self.webhook_secret:
            raise ValueError("Un webhook necesita su secreto de firma")
        return self

    @property
    def webhook_secret_set(self) -> bool:
        return bool(self.webhook_secret)

    @property
    def has_webhook(self) -> bool:
        return any(a.type == ButtonActionType.WEBHOOK for a in self.actions)

    def model_dump(self, *args, serializer: SerializerType = SerializerType.API, **kwargs):
        data = super().model_dump(*args, serializer=serializer, **kwargs)
        if serializer != SerializerType.DATABASE:
            data["webhook_secret_set"] = self.webhook_secret_set
        return data
