import pytest

from elementary_runtime.warehouses import (
    UnknownWarehouseConnectionError,
    WarehouseClientRegistry,
)

from .factory import Factory, RecordingClient, RecordingFactory


def test_get_returns_the_same_client() -> None:
    factory = RecordingFactory()
    registry = WarehouseClientRegistry(
        [Factory.connection(Factory.snowflake_connection())], factory=factory
    )
    first = registry.get(Factory.CONNECTION_ID)
    second = registry.get(Factory.CONNECTION_ID)
    assert first is second
    assert factory.created == [Factory.CONNECTION_ID]


def test_list_connection_ids_follows_registration_order() -> None:
    registry = WarehouseClientRegistry(
        [
            Factory.connection(Factory.snowflake_connection()),
            Factory.connection(
                Factory.postgres_connection(
                    warehouse_connection_id=Factory.OTHER_CONNECTION_ID
                )
            ),
        ],
        factory=RecordingFactory(),
    )
    assert registry.list_connection_ids() == [
        Factory.CONNECTION_ID,
        Factory.OTHER_CONNECTION_ID,
    ]


def test_unknown_connection_id() -> None:
    registry = WarehouseClientRegistry(
        [Factory.connection(Factory.snowflake_connection())],
        factory=RecordingFactory(),
    )
    with pytest.raises(
        UnknownWarehouseConnectionError, match=Factory.OTHER_CONNECTION_ID
    ):
        registry.get(Factory.OTHER_CONNECTION_ID)


def test_close_only_created_clients() -> None:
    factory = RecordingFactory()
    connections = [
        Factory.connection(Factory.snowflake_connection()),
        Factory.connection(
            Factory.postgres_connection(
                warehouse_connection_id=Factory.OTHER_CONNECTION_ID
            )
        ),
    ]
    registry = WarehouseClientRegistry(connections, factory=factory)
    created = registry.get(Factory.CONNECTION_ID)
    registry.close()
    assert factory.created == [Factory.CONNECTION_ID]
    assert isinstance(created, RecordingClient)
    assert created.close_calls == 1


def test_context_manager_closes_clients() -> None:
    factory = RecordingFactory()
    with WarehouseClientRegistry(
        [Factory.connection(Factory.snowflake_connection())], factory=factory
    ) as registry:
        created = registry.get(Factory.CONNECTION_ID)
    assert isinstance(created, RecordingClient)
    assert created.close_calls == 1
