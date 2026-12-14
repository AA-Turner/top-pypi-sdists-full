"""将 HTTP 请求转发给 C2C 网络中声明了 HTTP 路由的算子节点。"""
from __future__ import annotations


import asyncio
import http.client
import logging
import mimetypes
import socket
import sys
import tempfile
import threading
import time
import uuid
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse

from adp_operator.c2c.operator import PermanentOperator
from adp_operator.c2c.file_stream import read_json_line
from adp_operator.c2c.handlers.frontend import handle_frontend_stream
from adp_operator.c2c.handlers.http import handle_http_stream
from adp_operator.c2c.handlers.scan import collect_scan
from adp_operator.c2c.routing import discover_route_group


FULL_SCAN_INTERVAL = 360


class C2CHttpGateway(PermanentOperator):
    http_port = 8080

    def __init__(self) -> None:
        self._http_route_cache = {}
        self._http_route_cache_lock = threading.Lock()
        self._http_stream_lock = threading.Lock()
        self._active_http_streams = {}

    def _track_http_stream(self, connection, target, setup_ms: int) -> None:
        with self._http_stream_lock:
            self._active_http_streams[id(connection)] = (
                time.monotonic(), target[1], target[2],
            )
            active = len(self._active_http_streams)
        logging.info(
            "[HTTP流] 已打开: operator=%s handler=%s setup_ms=%s active=%s",
            target[1], target[2], setup_ms, active,
        )

    def _finish_http_stream(self, connection, transferred: int) -> None:
        with self._http_stream_lock:
            tracked = self._active_http_streams.pop(id(connection), None)
            active = len(self._active_http_streams)
        if tracked is not None:
            opened_at, operator_name, handler = tracked
            logging.info(
                "[HTTP流] 已关闭: operator=%s handler=%s "
                "duration_ms=%s bytes=%s active=%s",
                operator_name, handler,
                int((time.monotonic() - opened_at) * 1000),
                transferred, active,
            )

    def run(self) -> None:
        return None

    def background(self) -> None:
        self.c2c.client.registry.add_listener(self._http_route_peer_changed)
        self.c2c.client.start_thread(
            target=self._scan_http_routes,
            name="c2c-http-gateway-scan",
        )
        app = FastAPI(title="C2C HTTP Gateway")
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=[
                "Accept-Ranges",
                "Content-Length",
                "Content-Range",
            ],
        )

        @app.get("/nodes/{operator_name}/frontend/{asset_path:path}")
        async def node_frontend(
            operator_name: str,
            asset_path: str,
        ):
            asset = asset_path or "index.html"
            try:
                connection, size = await asyncio.to_thread(
                    self._open_frontend_stream,
                    operator_name,
                    asset,
                )
                return StreamingResponse(
                    self._stream_binary_response(connection, size),
                    media_type=mimetypes.guess_type(asset)[0] or "application/octet-stream",
                    headers={"content-length": str(size)},
                )
            except FileNotFoundError as error:
                return JSONResponse({"error": str(error)}, status_code=404)
            except Exception as error:
                logging.exception(
                    "[HTTP] 获取节点前端失败: operator_name=%s",
                    operator_name,
                )
                return JSONResponse({"error": str(error)}, status_code=502)

        @app.api_route(
            "/{path:path}",
            methods=[
                "GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"
            ],
        )
        async def dispatch(request: Request, path: str):
            route_path = f"/{path}"
            targets = self._find_routes(request.method, route_path)
            if not targets:
                return JSONResponse(
                    {"error": f"未找到路由: {request.method} {route_path}"},
                    status_code=404,
                )

            if targets[0][3] is not None:
                last_error = None
                for target in targets:
                    try:
                        response = await asyncio.to_thread(
                            self._open_channel_response,
                            target,
                            request,
                            route_path,
                        )
                        headers = self._response_headers(response)
                        if request.method == "HEAD":
                            self._close_channel_response(response)
                            return Response(
                                b"",
                                status_code=response.status,
                                headers=headers,
                            )
                        return StreamingResponse(
                            self._stream_response(response),
                            status_code=response.status,
                            headers=headers,
                        )
                    except Exception as error:
                        last_error = error
                        self._discard_http_route(target)
                        logging.warning(
                            "[HTTP] 通道候选转发失败，尝试下一个: "
                            "%s %s target=%s error=%s",
                            request.method,
                            route_path,
                            target,
                            error,
                        )
                return JSONResponse(
                    {"error": str(last_error or "所有路由候选均不可用")},
                    status_code=502,
                )

            request_data = {
                "method": request.method,
                "path": route_path,
                "query": dict(request.query_params),
                "headers": dict(request.headers),
                "client": {
                    "host": request.client.host,
                    "port": request.client.port,
                } if request.client is not None else None,
            }
            connection = None
            try:
                setup_started = time.monotonic()
                with tempfile.SpooledTemporaryFile(
                    max_size=8 * 1024 * 1024
                ) as body:
                    body_size = 0
                    async for chunk in request.stream():
                        body.write(chunk)
                        body_size += len(chunk)
                    body.seek(0)
                    last_error = None
                    connection = response = None
                    for target in targets:
                        body.seek(0)
                        try:
                            connection, response = await asyncio.to_thread(
                                self._open_stream_response,
                                target,
                                request_data,
                                body,
                                body_size,
                            )
                            break
                        except Exception as error:
                            last_error = error
                            self._discard_http_route(target)
                            logging.warning(
                                "[HTTP] 路由候选转发失败，尝试下一个: "
                                "%s %s target=%s error=%s",
                                request.method,
                                route_path,
                                target,
                                error,
                            )
                    if connection is None or response is None:
                        raise last_error or RuntimeError("所有路由候选均不可用")
                headers = response["headers"]
                if not any(name.lower() == "content-length" for name in headers):
                    headers["content-length"] = str(response["body_size"])
                if request.method == "HEAD":
                    connection.close()
                    return Response(
                        b"",
                        status_code=response["status"],
                        headers=headers,
                    )
                self._track_http_stream(
                    connection, target,
                    int((time.monotonic() - setup_started) * 1000),
                )
                return StreamingResponse(
                    self._stream_binary_response(
                        connection,
                        response["body_size"],
                    ),
                    status_code=response["status"],
                    headers=headers,
                )
            except Exception as error:
                if connection is not None:
                    connection.close()
                    self._finish_http_stream(connection, 0)
                self._discard_http_route(target)
                logging.exception(
                    "[HTTP] 转发失败: %s %s", request.method, route_path
                )
                return JSONResponse({"error": str(error)}, status_code=502)

        config = uvicorn.Config(
            app,
            host="0.0.0.0",
            port=self.http_port,
            log_level="info",
        )
        server = uvicorn.Server(config)

        def stop_server() -> None:
            self.stop_event.wait()
            server.should_exit = True

        self.c2c.client.start_thread(
            target=stop_server,
            name="c2c-http-gateway-stop",
        )
        logging.info("[HTTP] C2C HTTP 网关监听 0.0.0.0:%s", self.http_port)
        server.run()

    def _scan_http_routes(self) -> None:
        """低频扫描全网声明，并重新探测所有已声明的 HTTP 路由。"""
        while not self.stop_event.is_set():
            try:
                response = collect_scan(
                    {
                        "type": "scan",
                        "scan_id": uuid.uuid4().hex,
                    },
                    self.c2c.client.node_id,
                    self.c2c.client.registry,
                    self.c2c.client.operator_registry,
                    self.c2c.client.request_tracker,
                )
                route_keys = set()
                for operator in response.get("operators") or ():
                    if not isinstance(operator, dict):
                        continue
                    for route in operator.get("http_routes") or ():
                        if not isinstance(route, dict):
                            continue
                        method = route.get("method")
                        path = route.get("path")
                        if isinstance(method, str) and isinstance(path, str):
                            route_keys.add((method, path))
                with self._http_route_cache_lock:
                    route_keys.update(self._http_route_cache)
                for method, path in sorted(route_keys):
                    self._probe_http_route(method, path)
                logging.info(
                    "[HTTP路由] 全网兜底扫描完成: operators=%s routes=%s errors=%s",
                    len(response.get("operators") or ()),
                    len(route_keys),
                    len(response.get("errors") or ()),
                )
            except Exception:
                logging.exception("[HTTP路由] 全网兜底扫描失败")
            self.stop_event.wait(FULL_SCAN_INTERVAL)

    def _open_frontend_stream(
        self,
        operator_name: str,
        asset: str,
    ):
        local_executor = self.c2c.client.operator_registry.resolve_executor(
            operator_name
        )
        if local_executor is not None:
            client, server = socket.socketpair()

            def serve_frontend():
                try:
                    handle_frontend_stream(
                        server,
                        {
                            "type": "frontend_stream",
                            "operator_name": operator_name,
                            "asset": asset,
                        },
                        self.c2c.client.node_id,
                        local_executor,
                    )
                finally:
                    server.close()

            threading.Thread(target=serve_frontend, daemon=True).start()
            try:
                ready = read_json_line(client)
                if ready.get("status") != "ok":
                    raise RuntimeError(
                        ready.get("error", "成员节点前端响应无效")
                    )
                response = read_json_line(client)
                size = response.get("size")
                if (
                    response.get("type") != "frontend_stream_response"
                    or response.get("status") != "ok"
                    or not isinstance(size, int)
                    or size < 0
                ):
                    raise RuntimeError(
                        response.get("error", "成员节点前端响应无效")
                    )
                return client, size
            except Exception:
                client.close()
                raise
        routes = discover_route_group(
            self.c2c.client.node_id,
            self.c2c.client.instance_id,
            operator_name,
            self.c2c.client.registry,
            self.c2c.client.request_tracker,
        )
        selected = next((route for route in routes if (
            route.get("operator_name") == operator_name
        )), None)
        if selected is None:
            raise ConnectionError(f"探测不到算子 {operator_name}")
        route = selected["route"]
        connection = self.c2c.client.registry.open_stream(route[1], {
            "type": "frontend_stream",
            "identifier": route[-1],
            "operator_name": operator_name,
            "route": route[1:],
            "asset": asset,
        })
        try:
            response = read_json_line(connection)
            if (
                response.get("type") != "frontend_stream_response"
                or response.get("status") != "ok"
            ):
                raise RuntimeError(response.get("error", "节点前端响应无效"))
            size = response.get("size")
            if not isinstance(size, int) or size < 0:
                raise ValueError("节点前端资源大小无效")
            return connection, size
        except Exception:
            connection.close()
            raise

    def _find_routes(
        self,
        method: str,
        path: str,
    ) -> list[tuple[str, str, str | None, str | None]]:
        matches = self._matching_routes(method, path)
        if not matches:
            self._probe_http_route(method, path)
            matches = self._matching_routes(method, path)
        return matches

    def _matching_routes(
        self,
        method: str,
        path: str,
    ) -> list[tuple[str, str, str | None, str | None]]:
        direct_matches = []
        routed_matches = []
        local_executors = self.c2c.client.operator_registry.executors()
        for executor in local_executors:
            if executor.get_runtime_info().get(
                "business_status", "online"
            ) != "online":
                continue
            operator_info = executor.get_extra_info()
            for route in operator_info.get("http_routes") or ():
                if (
                    isinstance(route, dict)
                    and route.get("method") == method
                    and route.get("path") == path
                ):
                    direct_matches.append((
                        self.c2c.client.instance_id,
                        executor.operator_name,
                        route.get("handler"),
                        route.get("channel"),
                    ))
        for peer_id, peer in self.c2c.client.registry.services().items():
            if peer.get("business_status", "online") != "online":
                continue
            operator_info = peer.get("operator_info") or {}
            operator_name = operator_info.get("name")
            if not isinstance(operator_name, str) or not operator_name:
                continue
            for route in operator_info.get("http_routes") or ():
                if (
                    isinstance(route, dict)
                    and route.get("method") == method
                    and route.get("path") == path
                ):
                    handler = route.get("handler")
                    channel = route.get("channel")
                    channels = peer.get("channels") or {}
                    if (
                        channel is None
                        and isinstance(handler, str)
                        and isinstance(channels, dict)
                        and handler in channels
                    ):
                        channel = handler
                    target = (
                        peer_id,
                        operator_name,
                        handler,
                        channel,
                    )
                    if peer.get("via") is None:
                        direct_matches.append(target)
                    else:
                        routed_matches.append(target)
        matches = direct_matches or routed_matches
        cache_key = (method, path)
        with self._http_route_cache_lock:
            active = self._http_route_cache.get(cache_key, {})
        if not matches:
            matches.extend(active)
        return list(dict.fromkeys(matches))

    def _probe_http_route(self, method: str, path: str) -> None:
        registry = self.c2c.client.registry
        candidates = []
        with self.c2c.execution(uuid.uuid4().hex):
            responses = self.c2c.probe({
                "capability": "http_route",
                "method": method,
                "path": path,
            }, timeout=5, multiple=True)
            for discovered in responses:
                route = discovered.get("route")
                operator_name = discovered.get("operator_name")
                if not isinstance(route, list) or len(route) < 2:
                    continue
                if not isinstance(operator_name, str) or not operator_name:
                    continue
                if registry.get(route[1]) is None:
                    continue
                result = discovered.get("result")
                if not isinstance(result, dict):
                    continue
                declared_route = result.get("http_route")
                node_id = discovered.get("node_id")
                if not isinstance(node_id, str) or not node_id:
                    continue
                physical_route = []
                for route_instance_id in route:
                    if route_instance_id == self.c2c.client.instance_id:
                        route_node_id = self.c2c.client.node_id
                    else:
                        route_peer = registry.get(route_instance_id) or {}
                        route_node_id = route_peer.get("node_id", route_instance_id)
                    if not physical_route or physical_route[-1] != route_node_id:
                        physical_route.append(route_node_id)
                source_operator = self.c2c.client.executor.operator_name
                logical_route = [source_operator]
                for route_node_id in (*physical_route, operator_name):
                    if logical_route[-1] != route_node_id:
                        logical_route.append(route_node_id)
                logging.info(
                    "[HTTP路由] %s %s: %s；instance 路径: %s",
                    method,
                    path,
                    " -> ".join(logical_route),
                    " -> ".join(route),
                )
                if (
                    isinstance(declared_route, dict)
                    and declared_route.get("method") == method
                    and declared_route.get("path") == path
                ):
                    candidates.append((len(route), (
                        node_id,
                        operator_name,
                        declared_route.get("handler"),
                        declared_route.get("channel"),
                    )))
        cache_key = (method, path)
        with self._http_route_cache_lock:
            if not candidates:
                self._http_route_cache.pop(cache_key, None)
                return
            nearest_hops = min(hops for hops, _ in candidates)
            self._http_route_cache[cache_key] = {
                target: None
                for hops, target in candidates
                if hops == nearest_hops
            }

    def _discard_http_route(self, target) -> None:
        with self._http_route_cache_lock:
            for cache_key, cached in list(self._http_route_cache.items()):
                cached.pop(target, None)
                if not cached:
                    self._http_route_cache.pop(cache_key, None)

    def _http_route_peer_changed(
        self,
        peer_id,
        peer,
        previous,
        reason=None,
    ) -> None:
        del previous, reason
        if peer and peer.get("business_status", "online") == "online":
            return
        with self._http_route_cache_lock:
            for cache_key, cached in list(self._http_route_cache.items()):
                retained = {
                    target: value
                    for target, value in cached.items()
                    if target[0] != peer_id
                }
                if retained:
                    self._http_route_cache[cache_key] = retained
                else:
                    self._http_route_cache.pop(cache_key, None)

    def _open_stream_response(
        self,
        target: tuple[str, str, str | None, str | None],
        request_data: dict[str, Any],
        body,
        body_size: int,
    ) -> tuple[Any, dict[str, Any]]:
        peer_id, operator_name, handler, _ = target
        if handler is None:
            raise ValueError(f"节点 {operator_name} 未声明 HTTP 处理方法")
        local_executor = self.c2c.client.operator_registry.resolve_executor(
            operator_name
        )
        if local_executor is not None:
            client, server = socket.socketpair()
            threading.Thread(
                target=handle_http_stream,
                args=(
                    server,
                    {
                        "type": "http_stream",
                        "operator_name": operator_name,
                        "handler": handler,
                        "request": request_data,
                        "body_size": body_size,
                    },
                    self.c2c.client.node_id,
                    local_executor,
                ),
                daemon=True,
            ).start()
            try:
                ready = read_json_line(client)
                if ready.get("status") != "ok":
                    raise RuntimeError(ready.get("error", "内部 HTTP 通道启动失败"))
                while True:
                    chunk = body.read(1024 * 1024)
                    if not chunk:
                        break
                    client.sendall(chunk)
                response = read_json_line(client)
                if response.get("type") != "http_stream_response":
                    raise RuntimeError("内部 HTTP 二进制流响应头无效")
                status = response.get("status")
                headers = response.get("headers")
                response_size = response.get("body_size")
                if not isinstance(status, int) or not 100 <= status <= 599:
                    raise ValueError("内部 HTTP 二进制流响应状态无效")
                if not isinstance(headers, dict):
                    raise ValueError("内部 HTTP 二进制流响应 headers 无效")
                if not isinstance(response_size, int) or response_size < 0:
                    raise ValueError("内部 HTTP 二进制流响应大小无效")
                response["headers"] = {
                    str(name): str(value)
                    for name, value in headers.items()
                }
                return client, response
            except Exception:
                client.close()
                raise
        routes = discover_route_group(
            self.c2c.client.node_id,
            self.c2c.client.instance_id,
            operator_name,
            self.c2c.client.registry,
            self.c2c.client.request_tracker,
        )
        selected = next(
            (route for route in routes if route.get("node_id") == peer_id),
            None,
        )
        if selected is None:
            raise ConnectionError(
                f"节点 {peer_id} 中探测不到算子 {operator_name}"
            )
        route = selected["route"]
        connection = self.c2c.client.registry.open_stream(route[1], {
            "type": "http_stream",
            "identifier": route[-1],
            "operator_name": operator_name,
            "route": route[1:],
            "handler": handler,
            "request": request_data,
            "body_size": body_size,
        })
        try:
            while True:
                chunk = body.read(1024 * 1024)
                if not chunk:
                    break
                connection.sendall(chunk)
            response = read_json_line(connection)
            if response.get("type") != "http_stream_response":
                raise RuntimeError("HTTP 二进制流响应头无效")
            status = response.get("status")
            headers = response.get("headers")
            response_size = response.get("body_size")
            if not isinstance(status, int) or not 100 <= status <= 599:
                raise ValueError("HTTP 二进制流响应状态无效")
            if not isinstance(headers, dict):
                raise ValueError("HTTP 二进制流响应 headers 无效")
            if not isinstance(response_size, int) or response_size < 0:
                raise ValueError("HTTP 二进制流响应大小无效")
            response["headers"] = {
                str(name): str(value) for name, value in headers.items()
            }
            connection.settimeout(None)
            return connection, response
        except Exception:
            connection.close()
            raise

    def _stream_binary_response(self, connection, size: int):
        remaining = size
        try:
            while remaining:
                chunk = connection.recv(min(1024 * 1024, remaining))
                if not chunk:
                    raise ConnectionError("HTTP 响应体传输提前关闭")
                remaining -= len(chunk)
                yield chunk
        finally:
            connection.close()
            self._finish_http_stream(connection, size - remaining)

    def _open_channel_response(
        self,
        target: tuple[str, str, str | None, str | None],
        request: Request,
        route_path: str,
    ) -> http.client.HTTPResponse:
        peer_id, operator_name, _, channel_name = target
        if channel_name is None:
            raise ValueError("HTTP 路由未声明通道")
        local_executor = self.c2c.client.operator_registry.resolve_executor(
            operator_name
        )
        if local_executor is not None:
            channel_config = local_executor.get_runtime_info().get(
                "channels", {}
            ).get(channel_name, {})
            port = (
                channel_config.get("port")
                if isinstance(channel_config, dict)
                else None
            )
            if not isinstance(port, int):
                raise ValueError(f"成员 {operator_name} 未提供通道: {channel_name}")
            channel = socket.create_connection(("127.0.0.1", port), timeout=5)
        else:
            routes = discover_route_group(
                self.c2c.client.node_id,
                self.c2c.client.instance_id,
                operator_name,
                self.c2c.client.registry,
                self.c2c.client.request_tracker,
            )
            selected = next(
                (route for route in routes if route.get("node_id") == peer_id),
                None,
            )
            if selected is None:
                raise ConnectionError(
                    f"节点 {peer_id} 中探测不到算子 {operator_name}"
                )
            route = selected["route"]
            channel = self.c2c.client.registry.open_channel(
                route[1],
                channel_name,
                message={
                    "type": "channel",
                    "identifier": route[-1],
                    "operator_name": operator_name,
                    "route": route[1:],
                    "channel": channel_name,
                },
            )
        try:
            query = request.scope.get("query_string", b"")
            request_target = route_path.encode("ascii")
            if query:
                request_target += b"?" + query
            lines = [
                request.method.encode("ascii")
                + b" "
                + request_target
                + b" HTTP/1.1",
                b"Host: localhost",
                b"Connection: close",
            ]
            excluded = {b"host", b"connection", b"proxy-connection"}
            lines.extend(
                name + b": " + value
                for name, value in request.headers.raw
                if name.lower() not in excluded
            )
            channel.sendall(b"\r\n".join(lines) + b"\r\n\r\n")
            response = http.client.HTTPResponse(channel)
            response.begin()
            channel.settimeout(None)
            response._c2c_channel = channel
            return response
        except Exception:
            channel.close()
            raise

    @staticmethod
    def _response_headers(response: http.client.HTTPResponse) -> dict[str, str]:
        excluded = {
            "connection",
            "keep-alive",
            "proxy-authenticate",
            "proxy-authorization",
            "te",
            "trailer",
            "transfer-encoding",
            "upgrade",
        }
        return {
            name: value
            for name, value in response.getheaders()
            if name.lower() not in excluded
        }

    @staticmethod
    def _stream_response(response: http.client.HTTPResponse):
        try:
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    return
                yield chunk
        finally:
            C2CHttpGateway._close_channel_response(response)

    @staticmethod
    def _close_channel_response(response: http.client.HTTPResponse) -> None:
        response.close()
        channel = getattr(response, "_c2c_channel", None)
        if channel is not None:
            channel.close()

    @staticmethod
    def get_desc(lang: str = "zh") -> str:
        return "监听 8080 端口，并将 HTTP 请求转发给 C2C 网络中声明路由的节点。"


if __name__ == "__main__":
    from adp_operator import serve

    serve(C2CHttpGateway, sys.argv, weight="high")
