"""Encrypted credential storage for the CLI.

The file is an AES-GCM blob whose plaintext is JSON. The JSON keeps the
historical shape (an object with _class naming the credential type), so files
written by earlier, oauth2client-based releases still load and upgrading does
not force a re-login.
"""

import json
import os
import threading

from .keyring import KeyringEncrypter


def _validate_file(filename):
    if os.path.islink(filename):
        raise ValueError("file is a symbolic link: {}".format(filename))


def _deserialize(content):
    data = json.loads(content)
    if data.get("_class") == "TokenStore":
        from .access import TokenStore

        return TokenStore(data=data)
    from .oauth_flow import OAuth2Credential

    return OAuth2Credential.from_dict(data)


class Storage:
    """Store and retrieve a single credential to and from an encrypted file."""

    def __init__(self, filename):
        self._filename = filename
        self._lock = threading.Lock()
        self.encrypter = KeyringEncrypter()

    def get(self):
        with self._lock:
            return self.locked_get()

    def put(self, credentials):
        with self._lock:
            self.locked_put(credentials)

    def delete(self):
        with self._lock:
            self.locked_delete()

    def locked_get(self):
        """Retrieve the stored credential, or None."""
        _validate_file(self._filename)
        try:
            with open(self._filename, "rb") as fd:
                encrypted = fd.read()
        except OSError:
            return None
        if not encrypted:
            return None
        try:
            credentials = _deserialize(self.encrypter.decrypt(encrypted))
        except ValueError:
            return None
        credentials.set_store(self)
        return credentials

    def locked_put(self, credentials):
        self._create_file_if_needed()
        _validate_file(self._filename)
        encrypted = self.encrypter.encrypt(credentials.to_json())
        with open(self._filename, "wb") as fd:
            fd.write(encrypted)

    def locked_delete(self):
        try:
            os.unlink(self._filename)
        except FileNotFoundError:
            pass

    def _create_file_if_needed(self):
        """Create an empty file if necessary, with owner-only permissions."""
        if not os.path.exists(self._filename):
            old_umask = os.umask(0o177)
            try:
                open(self._filename, "a+b").close()
            finally:
                os.umask(old_umask)
