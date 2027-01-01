import getpass
import socket
import threading

from cosmosforge import config
from cosmosforge.server.provision import _Handler
import socketserver


def test_provision_uses_peer_account_and_private_token(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "USERS_DIR", tmp_path / "users")
    path = tmp_path / "provision.sock"
    with socketserver.ThreadingUnixStreamServer(str(path), _Handler) as server:
        worker = threading.Thread(target=server.serve_forever)
        worker.start()
        try:
            def request(name):
                with socket.socket(socket.AF_UNIX) as client:
                    client.connect(str(path))
                    client.sendall((name + "\n").encode())
                    return client.makefile("r").readline().strip()

            assert request("another-account") == "ERROR=account mismatch"
            first = request(getpass.getuser())
            assert first.startswith("TOKEN=")
            assert request(getpass.getuser()) == first
            token = config.USERS_DIR / getpass.getuser() / "token"
            assert token.read_text() == first.removeprefix("TOKEN=")
            assert token.parent.stat().st_mode & 0o777 == 0o700
            assert token.stat().st_mode & 0o777 == 0o600
        finally:
            server.shutdown()
            worker.join()
