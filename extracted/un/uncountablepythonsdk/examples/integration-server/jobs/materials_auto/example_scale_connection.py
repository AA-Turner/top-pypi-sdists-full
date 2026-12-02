import asyncio
import json
import random
from dataclasses import dataclass, field
from decimal import Decimal
from typing import override

from uncountable.core.client import Client
from uncountable.integration.service import Service, ServiceArguments, register_service
from uncountable.serialization import serialize_for_api
from uncountable.types import entity_t, identifier_t, listing_t, sockets_t
from uncountable.types.base_t import ObjectId
from uncountable.types.integration_session_t import IntegrationSessionInstrument
from websockets.asyncio.client import connect

SCALE_EQUIPMENT_NAMES = [
    "Instrument Scale One",
    "Instrument Scale Two",
    "Instrument Scale Three",
]
EQUIPMENT_ID_COLUMN_REF_NAME = "id"
EQUIPMENT_NAME_COLUMN_REF_NAME = "name"
SOCKET_URL = "ws://host.docker.internal:8765"
READING_INTERVAL_SECONDS = 1.0


@dataclass(kw_only=True)
class InstrumentRoom:
    equipment_name: str
    token: str = field(repr=False)
    room_key: str


@dataclass(kw_only=True)
class InstrumentReading:
    equipment_name: str
    value: Decimal


def _build_equipment_column(ref_name: str) -> listing_t.ColumnIdentifierEntityRefName:
    return listing_t.ColumnIdentifierEntityRefName(
        entity_type=entity_t.EntityType.EQUIPMENT, ref_name=ref_name
    )


def _resolve_equipment_id(*, client: Client, equipment_name: str) -> ObjectId:
    id_column = _build_equipment_column(EQUIPMENT_ID_COLUMN_REF_NAME)
    name_column = _build_equipment_column(EQUIPMENT_NAME_COLUMN_REF_NAME)
    results = client.fetch_listing(
        entity_type=entity_t.EntityType.EQUIPMENT,
        columns=[id_column],
        filters=listing_t.FilterNodeColumnAnd(
            filters=(
                listing_t.FilterSpecEquals(
                    relation=listing_t.FilterRelation.EQUALS,
                    column=name_column,
                    value=equipment_name,
                ),
            )
        ),
    ).results
    if len(results) != 1:
        raise Exception(
            f"expected exactly one equipment named {equipment_name}, found {len(results)}"
        )
    equipment_id = results[0].column_values[0]
    if not isinstance(equipment_id, int):
        raise TypeError(
            f"expected an integer id for equipment named {equipment_name}, found {equipment_id!r}"
        )
    return ObjectId(equipment_id)


@register_service
class ScaleConnectionService(Service):
    @override
    def run(self, args: ServiceArguments) -> None:
        rooms = [
            self._register_room(args=args, equipment_name=equipment_name)
            for equipment_name in SCALE_EQUIPMENT_NAMES
        ]
        asyncio.run(self._stream_readings(args=args, rooms=rooms))

    def _register_room(
        self, *, args: ServiceArguments, equipment_name: str
    ) -> InstrumentRoom:
        equipment_id = _resolve_equipment_id(
            client=args.client, equipment_name=equipment_name
        )
        registration = args.client.register_sockets_token(
            socket_request=sockets_t.SocketRequestIntegrationSession(
                integration_session=IntegrationSessionInstrument(
                    equipment_key=identifier_t.IdentifierKeyId(id=equipment_id)
                )
            )
        ).response
        return InstrumentRoom(
            equipment_name=equipment_name,
            token=registration.token,
            room_key=registration.room_key,
        )

    async def _stream_readings(
        self, *, args: ServiceArguments, rooms: list[InstrumentRoom]
    ) -> None:
        rooms_by_name = {room.equipment_name: room for room in rooms}
        async with connect(
            SOCKET_URL, additional_headers={"X-UNC-EXTERNAL": "true"}
        ) as ws:
            for room in rooms:
                await ws.send(
                    json.dumps(
                        serialize_for_api(
                            sockets_t.JoinRoomWithTokenSocketClientMessage(
                                token=room.token
                            )
                        )
                    )
                )
                args.logger.log_info(f"Joined room for instrument {room.equipment_name}")

            readings: asyncio.Queue[InstrumentReading] = asyncio.Queue()
            emit_task = asyncio.create_task(
                self._emit_readings(rooms=rooms, readings=readings)
            )
            try:
                while True:
                    reading = await readings.get()
                    room = rooms_by_name[reading.equipment_name]
                    await ws.send(
                        json.dumps(
                            serialize_for_api(
                                sockets_t.SendInstrumentReadingClientMessage(
                                    value=reading.value, room_key=room.room_key
                                )
                            )
                        )
                    )
            finally:
                emit_task.cancel()

    async def _emit_readings(
        self, *, rooms: list[InstrumentRoom], readings: asyncio.Queue[InstrumentReading]
    ) -> None:
        while True:
            room = random.choice(rooms)
            value = Decimal(str(round(random.uniform(0, 500), 2)))
            await readings.put(
                InstrumentReading(equipment_name=room.equipment_name, value=value)
            )
            await asyncio.sleep(READING_INTERVAL_SECONDS)
