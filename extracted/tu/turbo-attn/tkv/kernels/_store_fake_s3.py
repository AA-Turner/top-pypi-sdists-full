# SPDX-License-Identifier: Apache-2.0
"In-process S3 stand-in for kernel store tests."

from __future__ import annotations

import datetime as dt
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape


class FakeS3:
    def __init__(self, bucket: str = "tkv-kernels"):
        self.bucket = bucket
        self.objects: dict[str, tuple[bytes, dict[str, str], dt.datetime]] = {}
        self.requests: list[tuple[str, str, dict[str, str]]] = []
        #: key -> replacement bytes served on GET (a tampering proxy).
        self.tamper: dict[str, bytes] = {}
        self.page_size = 1000
        self.fail_status: int | None = None
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _key(self) -> tuple[str, dict[str, str]]:
                parts = urllib.parse.urlsplit(self.path)
                path = urllib.parse.unquote(parts.path)
                prefix = f"/{fake.bucket}/"
                if not (path + "/").startswith(prefix):
                    return "\0", {}
                return path[len(prefix) :], dict(urllib.parse.parse_qsl(parts.query))

            def _send(self, status: int, body: bytes = b"", headers=None):
                self.send_response(status)
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if self.command != "HEAD":
                    self.wfile.write(body)

            def _common(self) -> str | None:
                key, _ = self._key()
                fake.requests.append((self.command, key, dict(self.headers.items())))
                if fake.fail_status:
                    self._send(fake.fail_status, b"injected")
                    return None
                return key

            def do_GET(self):
                key = self._common()
                if key is None:
                    return
                _, query = self._key()
                if key == "" and query.get("list-type") == "2":
                    return self._list(query)
                if key not in fake.objects:
                    return self._send(404, b"<Error><Code>NoSuchKey</Code></Error>")
                body = fake.tamper.get(key, fake.objects[key][0])
                self._send(200, body)

            def do_HEAD(self):
                key = self._common()
                if key is None:
                    return
                if key not in fake.objects:
                    return self._send(404)
                body, meta, _ = fake.objects[key]
                hdrs = {f"x-amz-meta-{k}": v for k, v in meta.items()}
                self.send_response(200)
                for k, v in hdrs.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()

            def do_PUT(self):
                key = self._common()
                if key is None:
                    return
                n = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(n)
                if self.headers.get("If-None-Match") == "*" and key in fake.objects:
                    return self._send(412, b"<Error><Code>PreconditionFailed</Code></Error>")
                meta = {
                    k.lower()[len("x-amz-meta-") :]: v
                    for k, v in self.headers.items()
                    if k.lower().startswith("x-amz-meta-")
                }
                fake.objects[key] = (body, meta, dt.datetime.now(dt.timezone.utc))
                self._send(200)

            def do_DELETE(self):
                key = self._common()
                if key is None:
                    return
                fake.objects.pop(key, None)
                self._send(204)

            def _list(self, query):
                prefix = query.get("prefix", "")
                keys = sorted(k for k in fake.objects if k.startswith(prefix))
                start = int(query.get("continuation-token", "0"))
                page = keys[start : start + fake.page_size]
                more = start + fake.page_size < len(keys)
                items = "".join(
                    f"<Contents><Key>{escape(k)}</Key>"
                    f"<LastModified>{fake.objects[k][2].strftime('%Y-%m-%dT%H:%M:%S.000Z')}"
                    f"</LastModified><Size>{len(fake.objects[k][0])}</Size></Contents>"
                    for k in page
                )
                token = (
                    f"<NextContinuationToken>{start + fake.page_size}</NextContinuationToken>"
                    if more
                    else ""
                )
                body = (
                    '<?xml version="1.0" encoding="UTF-8"?>'
                    '<ListBucketResult xmlns="http://s3.amazonaws.com/doc/2006-03-01/">'
                    f"<IsTruncated>{'true' if more else 'false'}</IsTruncated>{token}{items}"
                    "</ListBucketResult>"
                ).encode()
                self._send(200, body, {"Content-Type": "application/xml"})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/{bucket}"

    def put(self, key: str, body: bytes, age_days: float = 0.0):
        when = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=age_days)
        self.objects[key] = (body, {}, when)

    def close(self):
        self.server.shutdown()
        self.server.server_close()
