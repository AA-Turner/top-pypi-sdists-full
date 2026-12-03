import socket

import pandas as pd
import pyarrow as pa
import pyarrow.ipc as ipc


_LENGTH_HEADER_SIZE = 8


def _receive_exact(connection: socket.socket, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        chunk = connection.recv(min(65536, size - len(data)))
        if not chunk:
            raise ConnectionError(
                f"连接已关闭，需要接收 {size} 字节，实际收到 {len(data)} 字节"
            )
        data.extend(chunk)
    return bytes(data)


def send_dataframe(connection: socket.socket, dataframe: pd.DataFrame) -> None:
    """通过已连接的 socket 发送一个 Pandas DataFrame。"""
    table = pa.Table.from_pandas(dataframe)
    sink = pa.BufferOutputStream()
    with ipc.new_stream(sink, table.schema) as writer:
        writer.write_table(table)

    payload = sink.getvalue().to_pybytes()
    connection.sendall(len(payload).to_bytes(_LENGTH_HEADER_SIZE, "big"))
    connection.sendall(payload)


def receive_dataframe(connection: socket.socket) -> pd.DataFrame:
    """从已连接的 socket 接收并还原一个 Pandas DataFrame。"""
    header = _receive_exact(connection, _LENGTH_HEADER_SIZE)
    payload_size = int.from_bytes(header, "big")
    payload = _receive_exact(connection, payload_size)

    reader = ipc.open_stream(pa.BufferReader(payload))
    return reader.read_all().to_pandas()
