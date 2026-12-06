import socket
import ssl
import threading
import unittest
from types import SimpleNamespace

from adp_operator.c2c.protocol import client_handshake, server_handshake
from adp_operator.operators.c2c_bridge_node import (
    C2CBridgeNode,
    TLS_CA_FILE,
    TLS_CERT_FILE,
    TLS_KEY_FILE,
    TLS_SERVER_NAME,
)


class HandshakeState:
    handshake_controls = 0b00000011

    def __init__(self, instance_id):
        self.instance_id = instance_id

    def identity(self):
        return "BridgeTlsTest", self.instance_id


class C2CBridgeTlsTest(unittest.TestCase):
    def setUp(self):
        if not getattr(ssl, "HAS_TLSv1_3", False):
            self.skipTest("runtime does not support TLS 1.3")
        self.stop_event = threading.Event()
        self.threads = []
        self.client_state = HandshakeState("tls-client")
        self.server_state = HandshakeState("tls-server")

        self.echo_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.echo_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.echo_server.bind(("127.0.0.1", 0))
        self.echo_server.listen()
        self.echo_server.settimeout(0.1)
        self._start_thread(self._serve_echo)

        self.bridge = C2CBridgeNode()
        self.bridge.stop_event = self.stop_event
        self.bridge._start_thread = self._start_thread
        self.bridge._tls_client_context = (
            self.bridge._create_client_tls_context()
        )
        self.bridge._tls_server_context = (
            self.bridge._create_server_tls_context()
        )
        self.bridge.c2c = SimpleNamespace(client=SimpleNamespace(
            state=SimpleNamespace(
                service_port=self.echo_server.getsockname()[1]
            )
        ))

        self.tls_server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tls_server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tls_server.bind(("127.0.0.1", 0))
        self.tls_server.listen()
        self.tls_server.settimeout(0.1)
        self.bridge.target = self.tls_server.getsockname()
        self._start_thread(self.bridge._serve_tls, self.tls_server)

    def tearDown(self):
        self.stop_event.set()
        self.tls_server.close()
        self.echo_server.close()
        for thread in self.threads:
            thread.join(timeout=2)

    def _start_thread(self, target, *args, **kwargs):
        positional = kwargs.pop("args", args)
        thread = threading.Thread(
            target=target,
            args=positional,
            daemon=True,
            **kwargs,
        )
        thread.start()
        self.threads.append(thread)
        return thread

    def _serve_echo(self):
        while not self.stop_event.is_set():
            try:
                connection, _ = self.echo_server.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            self._start_thread(self._echo, connection)

    def _echo(self, connection):
        with connection:
            server_handshake(connection, self.server_state, timeout=2)
            while True:
                data = connection.recv(65536)
                if not data:
                    return
                connection.sendall(data)

    def test_contexts_require_tls13_and_mutual_certificates(self):
        client = self.bridge._tls_client_context
        server = self.bridge._tls_server_context
        self.assertEqual(client.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(client.maximum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(client.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(client.check_hostname)
        self.assertEqual(server.minimum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(server.maximum_version, ssl.TLSVersion.TLSv1_3)
        self.assertEqual(server.verify_mode, ssl.CERT_REQUIRED)

    def test_authenticated_tls13_connections_relay_both_directions(self):
        for payload in (b"first", b"second", b"third"):
            with self.bridge._dial() as connection:
                self.assertEqual(connection.version(), "TLSv1.3")
                self.assertIn(
                    ("DNS", TLS_SERVER_NAME),
                    connection.getpeercert()["subjectAltName"],
                )
                peer = client_handshake(
                    connection, self.client_state, timeout=2
                )
                self.assertEqual(peer["instance_id"], "tls-server")
                connection.sendall(payload)
                self.assertEqual(connection.recv(len(payload)), payload)

    def test_client_without_certificate_is_rejected(self):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.maximum_version = ssl.TLSVersion.TLSv1_3
        context.verify_mode = ssl.CERT_REQUIRED
        context.check_hostname = True
        context.load_verify_locations(cafile=str(TLS_CA_FILE))
        raw = socket.create_connection(self.bridge.target, timeout=2)
        try:
            try:
                connection = context.wrap_socket(
                    raw, server_hostname=TLS_SERVER_NAME
                )
            except ssl.SSLError:
                return
            with connection:
                connection.settimeout(2)
                connection.sendall(b"unauthenticated")
                with self.assertRaises((ssl.SSLError, OSError)):
                    connection.recv(1)
        finally:
            raw.close()

    def test_tls12_is_rejected(self):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.maximum_version = ssl.TLSVersion.TLSv1_2
        context.verify_mode = ssl.CERT_REQUIRED
        context.check_hostname = True
        context.load_verify_locations(cafile=str(TLS_CA_FILE))
        context.load_cert_chain(
            certfile=str(TLS_CERT_FILE), keyfile=str(TLS_KEY_FILE)
        )
        raw = socket.create_connection(self.bridge.target, timeout=2)
        try:
            with self.assertRaises(ssl.SSLError):
                context.wrap_socket(raw, server_hostname=TLS_SERVER_NAME)
        finally:
            raw.close()


if __name__ == "__main__":
    unittest.main()
