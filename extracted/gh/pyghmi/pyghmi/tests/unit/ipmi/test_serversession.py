# Copyright 2026 Canonical Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

"""Unit tests for ServerSession cipher suite negotiation."""

import hashlib
from unittest import mock

from pyghmi.ipmi.private import serversession
from pyghmi.tests.unit import base


class TestCipherSuiteMap(base.TestCase):
    """Test cipher suite configuration constants."""

    def test_cipher_suite_3_exists(self):
        """Cipher suite 3 should use SHA1 with 12-byte truncation."""
        self.assertIn((1, 1), serversession.CIPHER_SUITE_MAP)
        hashfunc, hashlen = serversession.CIPHER_SUITE_MAP[(1, 1)]
        self.assertEqual(hashfunc, hashlib.sha1)
        self.assertEqual(hashlen, 12)

    def test_cipher_suite_8_exists(self):
        """Cipher suite 8 should use MD5 with 16-byte truncation."""
        self.assertIn((2, 2), serversession.CIPHER_SUITE_MAP)
        hashfunc, hashlen = serversession.CIPHER_SUITE_MAP[(2, 2)]
        self.assertEqual(hashfunc, hashlib.md5)
        self.assertEqual(hashlen, 16)

    def test_cipher_suite_17_exists(self):
        """Cipher suite 17 should use SHA256 with 16-byte truncation."""
        self.assertIn((3, 4), serversession.CIPHER_SUITE_MAP)
        hashfunc, hashlen = serversession.CIPHER_SUITE_MAP[(3, 4)]
        self.assertEqual(hashfunc, hashlib.sha256)
        self.assertEqual(hashlen, 16)

    def test_default_cipher_suite_is_3(self):
        """Default cipher suite should be 3 (SHA1)."""
        self.assertEqual(serversession.DEFAULT_AUTH_ALGO, 1)
        self.assertEqual(serversession.DEFAULT_INTEGRITY_ALGO, 1)
        self.assertEqual(serversession.DEFAULT_CONF_ALGO, 1)


class TestOpenSessionResponse(base.TestCase):
    """Test create_open_session_response cipher negotiation."""

    def _make_open_session_request(self, tag, auth, integrity, conf):
        """Create an Open Session Request payload.

        Per IPMI spec, the Open Session Request format is:
        - Byte 0: Message tag
        - Byte 1: Requested max privilege level
        - Bytes 2-3: Reserved
        - Bytes 4-7: Remote console session ID (little-endian)
        - Bytes 8-15: Auth algorithm payload [type, 0, 0, len, algo, 0, 0, 0]
        - Bytes 16-23: Integrity algorithm payload
        - Bytes 24-31: Confidentiality algorithm payload
        """
        return bytearray([
            tag,           # Message tag
            0x00,          # Max privilege
            0x00, 0x00,    # Reserved
            0x01, 0x02, 0x03, 0x04,  # Remote console session ID
            0, 0, 0, 8, auth, 0, 0, 0,       # Auth algorithm payload
            1, 0, 0, 8, integrity, 0, 0, 0,  # Integrity algorithm payload
            2, 0, 0, 8, conf, 0, 0, 0,       # Conf algorithm payload
        ])

    def _create_mock_session(self):
        """Create a mock ServerSession for testing."""
        session = mock.Mock(spec=serversession.ServerSession)
        # Set up required attributes
        session.clientsessionid = None
        session.managedsessionid = None
        session.auth_algo = None
        session.integrity_algo = None
        session.conf_algo = None
        session.currhashlib = None
        session.currhashlen = None
        session.privlevel = None
        return session

    def test_accepts_cipher_suite_3(self):
        """Server should accept cipher suite 3 (SHA1/SHA1-96/AES)."""
        session = self._create_mock_session()
        request = self._make_open_session_request(
            tag=0x01, auth=1, integrity=1, conf=1)

        # Call the actual method with mock session
        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Check response status code (byte 1) is 0 (success)
        self.assertEqual(response[1], 0)
        # Check negotiated algorithms
        self.assertEqual(session.auth_algo, 1)
        self.assertEqual(session.integrity_algo, 1)
        self.assertEqual(session.conf_algo, 1)
        self.assertEqual(session.currhashlib, hashlib.sha1)
        self.assertEqual(session.currhashlen, 12)

    def test_accepts_cipher_suite_8(self):
        """Server should accept cipher suite 8 (MD5/MD5-128/AES)."""
        session = self._create_mock_session()
        request = self._make_open_session_request(
            tag=0x02, auth=2, integrity=2, conf=1)

        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Check response status code is 0 (success)
        self.assertEqual(response[1], 0)
        self.assertEqual(session.auth_algo, 2)
        self.assertEqual(session.integrity_algo, 2)
        self.assertEqual(session.currhashlib, hashlib.md5)
        self.assertEqual(session.currhashlen, 16)

    def test_accepts_cipher_suite_17(self):
        """Server should accept cipher suite 17 (SHA256/SHA256-128/AES)."""
        session = self._create_mock_session()
        request = self._make_open_session_request(
            tag=0x03, auth=3, integrity=4, conf=1)

        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Check response status code is 0 (success)
        self.assertEqual(response[1], 0)
        self.assertEqual(session.auth_algo, 3)
        self.assertEqual(session.integrity_algo, 4)
        self.assertEqual(session.currhashlib, hashlib.sha256)
        self.assertEqual(session.currhashlen, 16)

    def test_rejects_unsupported_auth_algo(self):
        """Unsupported auth algorithm should return error 0x11."""
        session = self._create_mock_session()
        # Auth algo 99 is not supported
        request = self._make_open_session_request(
            tag=0x04, auth=99, integrity=1, conf=1)

        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Check response status code is 0x11 (No Cipher suite match)
        self.assertEqual(response[1], 0x11)

    def test_rejects_unsupported_integrity_algo(self):
        """Unsupported integrity algorithm should return error 0x11."""
        session = self._create_mock_session()
        # Auth=1 with integrity=4 is not a valid combination
        request = self._make_open_session_request(
            tag=0x05, auth=1, integrity=4, conf=1)

        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Check response status code is 0x11
        self.assertEqual(response[1], 0x11)

    def test_rejects_unsupported_conf_algo(self):
        """Non-AES confidentiality should return error 0x11."""
        session = self._create_mock_session()
        # Conf algo 2 (XRC4) is not supported
        request = self._make_open_session_request(
            tag=0x06, auth=1, integrity=1, conf=2)

        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Check response status code is 0x11
        self.assertEqual(response[1], 0x11)

    def test_rejects_cipher_suite_12(self):
        """Cipher suite 12 (MD5/MD5-128 raw) is not supported."""
        session = self._create_mock_session()
        # Cipher suite 12: auth=2 (HMAC-MD5), integrity=3 (MD5-128 raw)
        request = self._make_open_session_request(
            tag=0x07, auth=2, integrity=3, conf=1)

        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Should be rejected since we don't support MD5-128 (raw hash)
        self.assertEqual(response[1], 0x11)

    def test_response_contains_correct_algorithms(self):
        """Response should echo back the negotiated algorithms."""
        session = self._create_mock_session()
        request = self._make_open_session_request(
            tag=0x08, auth=3, integrity=4, conf=1)

        with mock.patch('os.urandom', return_value=b'\xaa\xbb\xcc\xdd'):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Response format:
        # Bytes 0: tag, 1: status, 2: priv, 3: reserved
        # Bytes 4-7: client session ID
        # Bytes 8-11: managed session ID
        # Bytes 12-19: auth payload
        # Bytes 20-27: integrity payload
        # Bytes 28-35: conf payload
        self.assertEqual(response[0], 0x08)  # tag echoed
        self.assertEqual(response[1], 0)     # success
        self.assertEqual(response[16], 3)    # auth algo at offset 12+4
        self.assertEqual(response[24], 4)    # integrity algo at offset 20+4
        self.assertEqual(response[32], 1)    # conf algo at offset 28+4

    def test_short_request_uses_defaults(self):
        """Short request should use default algorithms."""
        session = self._create_mock_session()
        # Minimal request - just tag, privilege, reserved, session ID
        request = bytearray([
            0x09,          # Message tag
            0x00,          # Max privilege
            0x00, 0x00,    # Reserved
            0x01, 0x02, 0x03, 0x04,  # Remote console session ID
        ])

        with mock.patch('os.urandom', return_value=b'\x00' * 4):
            response = serversession.ServerSession.\
                create_open_session_response(session, request)

        # Should succeed with defaults (cipher suite 3)
        self.assertEqual(response[1], 0)
        self.assertEqual(session.auth_algo, 1)
        self.assertEqual(session.integrity_algo, 1)
