"""La marca de un chat de prueba del flujo de atención (`Chat.prueba_del_flujo`).

Un chat marcado corre el borrador del flujo de esa cuenta (`FlujoBorrador`) y nunca lo publicado para los clientes.
La escribe api-chatty al crear el chat («Probar») o al conectar un celular con un código de prueba.
"""
from pydantic import BaseModel, ConfigDict

from ..utils.types.identifier import StrObjectId


class PruebaDelFlujo(BaseModel):
    model_config = ConfigDict(extra="ignore")

    account_id: StrObjectId
