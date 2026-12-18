"""El borrador del flujo de atención de una cuenta (`flujos_borrador`, un documento por empresa y cuenta).

Es una copia editable de lo publicado que sólo corren los chats de prueba de esa cuenta. api-chatty es el único que lo
escribe; acá va sólo la forma, para que los servicios que lo leen (cintia-lambdas) lo lean igual.
"""
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ...base_models.chatty_asset_model import CompanyAssetModel
from ...utils.types.identifier import StrObjectId
from ...utils.types.serializer_type import SerializerType
from .atencion.entradas import Entrada
from .chatty_fast_answers.chatty_fast_answer import ChattyFastAnswer
from .motivo import Motivo
from .recepcion import Recepcion

__all__ = ["FlujoBorrador", "CopiadoDe"]


class CopiadoDe(BaseModel):
    """La huella de lo publicado de la cuenta cuando se copió al borrador."""
    model_config = ConfigDict(extra="ignore")

    hash: str
    at: datetime
    huellas: dict[str, str] = Field(
        default_factory=dict,
        description="Una huella por ítem de lo publicado al copiar (recepcion.<campo>, motivo.<id>, entrada.<id>, "
                    "respuesta.<id>, frases.<motivo_id>): la base de la fusión de tres lados al publicar",
    )


class FlujoBorrador(CompanyAssetModel):
    name: str = Field(default="Borrador")
    account_id: StrObjectId = Field(
        frozen=True,
        description="La cuenta, siempre por su id (la por defecto también; una empresa sin número usa su company_id)",
    )
    copiado_de: Optional[CopiadoDe] = Field(default=None)
    recepcion: Recepcion = Field(description="La base con el bloque de esta cuenta ya fusionado")
    motivos: list[Motivo] = Field(default_factory=list, description="Los que valen en esta cuenta, con sus ids reales")
    entradas: list[Entrada] = Field(default_factory=list, description="Las que valen en esta cuenta")
    respuestas: dict[str, ChattyFastAnswer] = Field(
        default_factory=dict, description="Copias de las respuestas rápidas que el borrador cambió, por id",
    )
    condiciones_de_seguimientos: dict[str, Any] = Field(default_factory=dict)
    fuentes: dict[str, dict[str, Any]] = Field(
        default_factory=dict,
        description="Por id de fuente, el mapeo a motivos que el borrador cambió, con la forma de la fuente: "
                    "{motivo_ids: [...], mapeo_motivo: {origen, estado (pendiente|sugerido|confirmado), ...}}; "
                    "sólo las fuentes cambiadas (diferencia contra la publicada; su base va en `copiado_de.huellas` "
                    "como `fuente.<id>`). Publicar escribe el mismo estado en la fuente, nunca lo confirma",
    )
    deshacer: dict[str, Any] = Field(
        default_factory=dict,
        description="Por tipo (plantilla | asistente), una copia del estado anterior del borrador y cuándo se guardó (datos planos, `at` en ISO); "
                    "deshacer en borrador la restaura (no es el historial de 30 días, que es de lo publicado)",
    )
    version: int = Field(default=0, ge=0, description="Para la escritura condicional")
    updated_by: Optional[str] = Field(default=None)

    model_config = ConfigDict(extra="ignore", validate_by_name=True, validate_by_alias=True)

    @model_validator(mode="after")
    def _answers_are_keyed_by_their_id(self) -> "FlujoBorrador":
        wrong = [key for key, answer in self.respuestas.items() if key != answer.id]
        if wrong:
            raise ValueError(f"respuestas: la clave tiene que ser el id de la respuesta ({', '.join(wrong)})")
        return self

    def model_dump_json(self, *args, serializer: SerializerType = SerializerType.API, **kwargs) -> Any:
        """A Mongo, cada parte va con la forma de su propia colección (`_id`, fechas como fecha): así la lee quien
        ya lee la publicada."""
        data = super().model_dump_json(*args, serializer=serializer, **kwargs)
        if serializer != SerializerType.DATABASE:
            return data

        def stored(asset):
            return asset.model_dump_json(serializer=SerializerType.DATABASE)

        data["recepcion"] = stored(self.recepcion)
        data["motivos"] = [stored(m) for m in self.motivos]
        data["entradas"] = [stored(e) for e in self.entradas]
        data["respuestas"] = {key: stored(answer) for key, answer in self.respuestas.items()}
        if self.copiado_de is not None:
            data["copiado_de"] = {"hash": self.copiado_de.hash, "at": self.copiado_de.at, "huellas": dict(self.copiado_de.huellas)}
        return data
