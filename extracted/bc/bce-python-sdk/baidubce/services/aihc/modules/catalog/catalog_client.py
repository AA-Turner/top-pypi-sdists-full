# -*- coding: utf-8 -*-
# Copyright (c) 2026 Baidu.com, Inc. All Rights Reserved
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may not use this file
# except in compliance with the License. You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software distributed under the
# License is distributed on an "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND,
# either express or implied. See the License for the specific language governing permissions
# and limitations under the License.

"""
AIHC 数据湖目录服务（Catalog）客户端模块。
"""
from __future__ import absolute_import

import copy
import functools
import http.client
import json

from baidubce import bce_base_client
from baidubce import compat
from baidubce import protocol as bce_protocol
from baidubce import utils
from baidubce.auth import bce_v1_signer
from baidubce.exception import BceClientError
from baidubce.exception import BceServerError
from baidubce.http import bce_http_client
from baidubce.http import handler
from baidubce.http import http_content_types
from baidubce.http import http_headers
from baidubce.http import http_methods
from baidubce.services.aihc.modules.catalog.catalog_model import DatasetVisibilityScope
from baidubce.services.aihc.modules.catalog.catalog_model import build_body
from baidubce.services.aihc.modules.catalog.catalog_model import serialize_model
from baidubce.services.aihc.modules.catalog.catalog_model import serialize_model_list
from baidubce.services.aihc.modules.catalog.retrieval_query import RetrievalQuery
from baidubce.services.aihc.modules.catalog.retrieval_query import _submit_and_wait


def required(**types):
    """必填参数类型校验装饰器，同时通过 functools.wraps 保留原始签名与文档。"""
    base_decorator = utils.required(**types)

    def _decorator(func):
        """包装目标函数并复制元数据。"""
        wrapped = base_decorator(func)
        return functools.wraps(func)(wrapped)

    return _decorator


def _decode_body_safely(body):
    """安全解码响应体字节串，避免非 UTF-8 网关错误触发 UnicodeDecodeError。"""
    if isinstance(body, compat.binary_type):
        return body.decode('utf-8', 'replace')
    return compat.convert_to_string(body)


def parse_error(http_response, response):
    """解析 Catalog OpenAPI 的非 2xx 错误响应。

    Catalog OpenAPI 失败响应格式为
    ``{"code": <int>, "message": "<str>", "requestId": "<str>", ...}``；
    遇到非 JSON 或非 UTF-8 网关错误时也会安全兜底，保留 HTTP 状态码与请求 ID 供重试策略识别。

    Args:
        http_response: 底层 ``http.client.HTTPResponse`` 对象
        response: 已解析响应头的 ``baidubce.bce_response.BceResponse`` 对象

    Returns:
        bool: 2xx 响应返回 False，交由后续响应体解析器处理

    Raises:
        BceClientError: 收到 1xx 状态码时抛出
        BceServerError: 收到非 2xx 状态码时抛出
    """
    if http_response.status // 100 == http.client.OK // 100:
        return False
    if http_response.status // 100 == http.client.CONTINUE // 100:
        raise BceClientError(b'Can not handle 1xx http status code')

    body = http_response.read()
    http_response.close()
    default_request_id = (
        getattr(response.metadata, 'bce_request_id', None)
        or getattr(response.metadata, 'x-bce-request-id', None)
    )
    if body:
        body_text = _decode_body_safely(body)
        try:
            err = json.loads(body_text)
        except ValueError:
            raise BceServerError(
                body_text or http_response.reason,
                status_code=http_response.status,
                request_id=default_request_id,
            )
        if isinstance(err, dict):
            message = err.get('message')
            if isinstance(message, dict):
                message = message.get('global') or json.dumps(message)
            if message is None:
                message = http_response.reason
            code = err.get('code')
            request_id = err.get('requestId') or err.get('request_id') or default_request_id
            raise BceServerError(
                message,
                status_code=http_response.status,
                code=code,
                request_id=request_id,
            )
        raise BceServerError(
            body_text,
            status_code=http_response.status,
            request_id=default_request_id,
        )
    raise BceServerError(
        http_response.reason,
        status_code=http_response.status,
        request_id=default_request_id,
    )


class CatalogClient(bce_base_client.BceBaseClient):
    """AIHC 数据湖目录服务（Catalog）客户端。

    所有 Catalog OpenAPI 接口均采用 ``POST`` + JSON body 协议，路径前缀为 ``/catalog/v1``，
    使用标准 ``bce-auth-v1`` 鉴权（支持 STS ``x-bce-security-token``）。
    默认公网端点为 ``http://aihc-dl.<region>.baidubce.com``（默认地域 ``bj``）。
    """

    DEFAULT_HOST_PREFIX = b'aihc-dl'
    DEFAULT_DOMAIN = b'baidubce.com'
    URL_PREFIX = b'/catalog/v1'

    def __init__(self, config=None):
        """初始化 CatalogClient。

        默认使用 HTTP 传输（与 ``bce-python-sdk`` 其他服务客户端一致），
        若需走 HTTPS 可显式设置 ``config.protocol=protocol.HTTPS`` 或传入 ``https://`` 端点。

        Args:
            config: ``BceClientConfiguration`` 配置实例；省略 ``endpoint`` 时默认拼接
                ``http://aihc-dl.{region}.baidubce.com``（可选）
        """
        self._has_explicit_endpoint = bool(config is not None and config.endpoint is not None)
        bce_base_client.BceBaseClient.__init__(self, config)
        self._normalize_endpoint_and_protocol(self.config)

    @staticmethod
    def _normalize_endpoint_and_protocol(cfg):
        """将 endpoint / backup_endpoint 统一转为 bytes 并按协议头对齐 protocol。

        兼容先创建配置再赋值 ``cfg.endpoint = 'https://...'`` 的写法，并避免传入
        ``https://`` 端点而未显式设置 ``protocol=HTTPS`` 时 Host 头多拼接 ``:443``。
        """
        if cfg is None:
            return
        if cfg.backup_endpoint is not None:
            cfg.backup_endpoint = compat.convert_to_bytes(cfg.backup_endpoint)
        if not cfg.endpoint:
            return
        cfg.endpoint = compat.convert_to_bytes(cfg.endpoint)
        endpoint_lower = cfg.endpoint.lower()
        if endpoint_lower.startswith(b'https://'):
            cfg.protocol = bce_protocol.HTTPS
        elif endpoint_lower.startswith(b'http://'):
            cfg.protocol = bce_protocol.HTTP

    def _compute_service_id(self):
        """返回 Catalog 服务标识。"""
        return 'catalog'

    @classmethod
    def _build_default_endpoint(cls, cfg):
        """根据配置中的 protocol 与 region 构造默认端点 ``{protocol}://aihc-dl.{region}.baidubce.com``。"""
        protocol = cfg.protocol
        if hasattr(protocol, 'name'):
            protocol = protocol.name
        region = cfg.region
        if hasattr(region, 'region_id_list') and region.region_id_list:
            region = region.region_id_list[0]
        if not region:
            region = 'bj'
        return b'%s://%s.%s.%s' % (
            compat.convert_to_bytes(protocol),
            cls.DEFAULT_HOST_PREFIX,
            compat.convert_to_bytes(region),
            cls.DEFAULT_DOMAIN,
        )

    def _compute_endpoint(self):
        """计算默认公网端点 ``{protocol}://aihc-dl.{region}.baidubce.com``。"""
        if self.config.endpoint:
            return self.config.endpoint
        return self._build_default_endpoint(self.config)

    def _merge_config(self, config=None):
        """合并单次请求配置覆盖项。

        当客户端使用自动计算的默认端点时，按次覆盖 ``region`` 或 ``protocol`` 会重新计算目标端点；
        按次覆盖 ``credentials`` 时会同步替换或清空 ``security_token``，避免新长期凭证误带旧 STS token。

        Args:
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_client_configuration.BceClientConfiguration: 本次请求实际生效的配置
        """
        if config is None:
            return self.config
        new_config = copy.copy(self.config)
        new_config.merge_non_none_values(config)
        # 凭证与 security_token 作为整体覆盖，避免新长期 AK/SK 沿用客户端旧 STS token
        if config.credentials is not None:
            new_config.security_token = config.security_token
        if config.endpoint is not None:
            self._normalize_endpoint_and_protocol(new_config)
        elif (not self._has_explicit_endpoint
              and (config.region is not None or config.protocol is not None)):
            new_config.endpoint = self._build_default_endpoint(new_config)
            self._normalize_endpoint_and_protocol(new_config)
        else:
            self._normalize_endpoint_and_protocol(new_config)
        return new_config

    def _send_catalog_request(self, sub_path, body=None, headers=None,
                              config=None, body_parser=None):
        """向 Catalog OpenAPI 发送带签名的 POST JSON 请求。

        Args:
            sub_path: 相对 ``/catalog/v1`` 的子路径，如 ``b'/catalog/create'``
            body: 请求体字典，为空时发送 ``{}``（可选）
            headers: 额外 HTTP 请求头（可选）
            config: 单次请求配置覆盖项（可选）
            body_parser: 自定义响应体解析函数（可选，默认 ``handler.parse_json``）

        Returns:
            baidubce.bce_response.BceResponse: 解析后的响应对象
        """
        effective_config = self._merge_config(config)
        if body_parser is None:
            body_parser = handler.parse_json

        req_headers = {}
        if headers is not None:
            req_headers.update(headers)
        req_headers[http_headers.CONTENT_TYPE] = http_content_types.JSON
        if effective_config.security_token is not None:
            req_headers[http_headers.STS_SECURITY_TOKEN] = effective_config.security_token

        path = self.URL_PREFIX + compat.convert_to_bytes(sub_path)
        payload = compat.convert_to_bytes(json.dumps(body if body is not None else {}))

        return bce_http_client.send_request(
            effective_config,
            bce_v1_signer.sign,
            [parse_error, body_parser],
            http_methods.POST,
            path,
            payload,
            req_headers,
            None,
        )

    # ==================== Catalog / Database / Table 管理 ====================

    # ---------------------------- Catalog ----------------------------

    @required(name=compat.string_types)
    def create_catalog(self, name, path=None, comment=None, default_role=None, config=None):
        """在当前认证账号下创建数据目录（Catalog）。

        Args:
            name: 目录名称，账号内唯一（必填）
            path: 目录的 BOS 根路径，如 ``bos://bucket/prefix``（可选）
            comment: 备注/描述（可选）
            default_role: 账号内其他成员默认角色，取值 1/2/3/9，缺省 3=VIEWER（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含新建的 ``catalog`` 对象
        """
        body = build_body([
            ('name', name),
            ('path', path),
            ('comment', comment),
            ('defaultRole', default_role),
        ])
        return self._send_catalog_request(b'/catalog/create', body=body, config=config)

    def get_catalog(self, catalog_id=None, name=None, config=None):
        """查询单个数据目录，支持按 ``catalog_id`` 或 ``name`` 点查。

        Args:
            catalog_id: 目录 ID；省略时必须提供 ``name``（可选）
            name: 目录名称，``catalog_id`` 省略时按当前账号与名称点查（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``catalog`` 对象

        Raises:
            ValueError: 当 ``catalog_id`` 与 ``name`` 同时未传入时
        """
        if catalog_id is None and name is None:
            raise ValueError('Either catalog_id or name must be provided.')
        body = build_body([
            ('catalogId', catalog_id),
            ('name', name),
        ])
        return self._send_catalog_request(b'/catalog/get', body=body, config=config)

    def list_catalogs(self, marker=None, limit=None, page_no=None, page_size=None,
                      order_by=None, order=None, filters=None, config=None):
        """列举当前账号下可见的数据目录。

        Args:
            marker: 游标分页标记，传上一页返回的 ``next_marker``，首页留空（可选）
            limit: 游标分页每页条数，默认 100（可选）
            page_no: 页码，从 1 开始，与 ``marker`` 二选一（可选）
            page_size: 每页条数（可选）
            order_by: 排序字段（可选）
            order: 排序方向，``asc`` 或 ``desc``（可选）
            filters: 通用过滤字典，如 ``{'name': 'foo'}``（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``catalogs``、``has_more``、``next_marker``
        """
        body = build_body([
            ('marker', marker),
            ('limit', limit),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('orderBy', order_by),
            ('order', order),
            ('filters', filters),
        ])
        return self._send_catalog_request(b'/catalog/list', body=body, config=config)

    @required(catalog_id=compat.string_types)
    def update_catalog(self, catalog_id, name=None, comment=None, default_role=None, config=None):
        """更新数据目录元信息，仅更新非 None 字段。

        Args:
            catalog_id: 目标目录 ID（必填）
            name: 新目录名称，不传表示不改名（可选）
            comment: 新备注，不传表示不修改（可选）
            default_role: 新默认角色，接受 0/1/2/3/9，0 回落为 VIEWER（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok`` 及可选 ``message``
        """
        body = build_body([
            ('catalogId', catalog_id),
            ('name', name),
            ('comment', comment),
            ('defaultRole', default_role),
        ])
        return self._send_catalog_request(b'/catalog/update', body=body, config=config)

    @required(catalog_id=compat.string_types)
    def delete_catalog(self, catalog_id, config=None):
        """删除空的数据目录（非空目录需先清空下属数据库）。

        Args:
            catalog_id: 目标目录 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([('catalogId', catalog_id)])
        return self._send_catalog_request(b'/catalog/delete', body=body, config=config)

    # ---------------------------- Database ----------------------------

    @required(catalog_id=compat.string_types, name=compat.string_types)
    def create_database(self, catalog_id, name, path=None, comment=None, config=None):
        """在指定目录下创建数据库（Database）。

        Args:
            catalog_id: 所属目录 ID（必填）
            name: 数据库名称，目录内唯一（必填）
            path: 数据库的 BOS 路径（可选）
            comment: 备注/描述（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含新建的 ``database`` 对象
        """
        body = build_body([
            ('catalogId', catalog_id),
            ('name', name),
            ('path', path),
            ('comment', comment),
        ])
        return self._send_catalog_request(b'/database/create', body=body, config=config)

    def get_database(self, database_id=None, catalog_id=None, name=None, config=None):
        """查询单个数据库，支持按 ``database_id`` 或 ``(catalog_id, name)`` 点查。

        Args:
            database_id: 数据库 ID（可选）
            catalog_id: 所属目录 ID，按名称点查时必填（可选）
            name: 数据库名称，``database_id`` 省略时与 ``catalog_id`` 配合使用（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``database`` 对象

        Raises:
            ValueError: 当未提供 ``database_id`` 且 ``(catalog_id, name)`` 不完整时
        """
        if database_id is None and (catalog_id is None or name is None):
            raise ValueError('Either database_id or both catalog_id and name must be provided.')
        body = build_body([
            ('databaseId', database_id),
            ('catalogId', catalog_id),
            ('name', name),
        ])
        return self._send_catalog_request(b'/database/get', body=body, config=config)

    @required(catalog_id=compat.string_types)
    def list_databases(self, catalog_id, marker=None, limit=None, page_no=None,
                       page_size=None, order_by=None, order=None, filters=None,
                       config=None):
        """列举指定目录下的数据库。

        Args:
            catalog_id: 所属目录 ID（必填）
            marker: 游标分页标记（可选）
            limit: 每页条数（可选）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数（可选）
            order_by: 排序字段（可选）
            order: 排序方向，``asc`` 或 ``desc``（可选）
            filters: 通用过滤字典（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``databases``、``has_more``、``next_marker``
        """
        body = build_body([
            ('catalogId', catalog_id),
            ('marker', marker),
            ('limit', limit),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('orderBy', order_by),
            ('order', order),
            ('filters', filters),
        ])
        return self._send_catalog_request(b'/database/list', body=body, config=config)

    @required(database_id=compat.string_types)
    def update_database(self, database_id, name=None, comment=None, config=None):
        """更新数据库元信息，仅更新非 None 字段。

        Args:
            database_id: 目标数据库 ID（必填）
            name: 新数据库名称（可选）
            comment: 新备注/描述（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('databaseId', database_id),
            ('name', name),
            ('comment', comment),
        ])
        return self._send_catalog_request(b'/database/update', body=body, config=config)

    @required(database_id=compat.string_types)
    def delete_database(self, database_id, config=None):
        """删除空的数据库（非空库需先删除下属数据表）。

        Args:
            database_id: 目标数据库 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([('databaseId', database_id)])
        return self._send_catalog_request(b'/database/delete', body=body, config=config)

    # ---------------------------- Table ----------------------------

    @required(database_id=compat.string_types, name=compat.string_types)
    def create_table(self, database_id, name, catalog_id=None, path=None,
                     table_format=None, managed_mode=None, source_type=None,
                     comment=None, dataset_id=None, config=None):
        """在指定数据库下创建或注册数据表（Table）。

        Args:
            database_id: 所属数据库 ID（必填）
            name: 表名，库内唯一（必填）
            catalog_id: 所属目录 ID，传入时必须与数据库所属目录一致（可选）
            path: 表数据的 BOS 路径，如 ``bos://{bucket}/{prefix}/name.lance``
                （普通 Lance 表路径须以 ``.lance`` 结尾）（可选）
            table_format: 表格式枚举，1=LANCE、2=LEROBOT_LANCE，默认 1（可选）
            managed_mode: 建表方式，1=从 BOS 导入、2=从数据集导入、3=创建空表占位；
                LeRobot 表仅支持 1 或 2（可选）
            source_type: 预留数据来源类型，默认 0（可选）
            comment: 备注/描述（可选）
            dataset_id: 从百舸数据集导入时的数据集 ID，传入后自动绑定该数据集（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含新建的 ``table`` 对象
        """
        body = build_body([
            ('catalogId', catalog_id),
            ('databaseId', database_id),
            ('name', name),
            ('path', path),
            ('format', table_format),
            ('managedMode', managed_mode),
            ('sourceType', source_type),
            ('comment', comment),
            ('datasetId', dataset_id),
        ])
        return self._send_catalog_request(b'/table/create', body=body, config=config)

    def get_table(self, table_id=None, database_id=None, name=None, config=None):
        """查询单个数据表详情，支持按 ``table_id`` 或 ``(database_id, name)`` 点查。

        Args:
            table_id: 数据表 ID（可选）
            database_id: 所属数据库 ID，按表名点查时必填（可选）
            name: 表名，``table_id`` 省略时与 ``database_id`` 配合使用（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``table``、``num_fragments``、``tags``、
                ``datasets``、``data_update_time``、``latest_scan``、``lerobot``、
                ``tags_sync_error``、``tags_sync_error_msg``

        Raises:
            ValueError: 当未提供 ``table_id`` 且 ``(database_id, name)`` 不完整时
        """
        if table_id is None and (database_id is None or name is None):
            raise ValueError('Either table_id or both database_id and name must be provided.')
        body = build_body([
            ('tableId', table_id),
            ('databaseId', database_id),
            ('name', name),
        ])
        return self._send_catalog_request(b'/table/get', body=body, config=config)

    @required(database_id=compat.string_types)
    def list_tables(self, database_id, marker=None, limit=None, page_no=None,
                    page_size=None, order_by=None, order=None, filters=None,
                    config=None):
        """列举指定数据库下的数据表。

        Args:
            database_id: 所属数据库 ID（必填）
            marker: 游标分页标记（可选）
            limit: 每页条数（可选）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数（可选）
            order_by: 排序字段（可选）
            order: 排序方向，``asc`` 或 ``desc``（可选）
            filters: 通用过滤字典（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``tables``、``has_more``、``next_marker``
        """
        body = build_body([
            ('databaseId', database_id),
            ('marker', marker),
            ('limit', limit),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('orderBy', order_by),
            ('order', order),
            ('filters', filters),
        ])
        return self._send_catalog_request(b'/table/list', body=body, config=config)

    @required(table_id=compat.string_types)
    def update_table(self, table_id, name=None, comment=None, config=None):
        """更新数据表元信息，仅更新非 None 字段。

        Args:
            table_id: 目标表 ID（必填）
            name: 新表名（可选）
            comment: 新备注/描述（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('tableId', table_id),
            ('name', name),
            ('comment', comment),
        ])
        return self._send_catalog_request(b'/table/update', body=body, config=config)

    @required(table_id=compat.string_types)
    def delete_table(self, table_id, config=None):
        """从目录中删除数据表元数据（不删除底层 BOS 数据）。

        Args:
            table_id: 目标表 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([('tableId', table_id)])
        return self._send_catalog_request(b'/table/delete', body=body, config=config)

    # ==================== 表元数据、版本、Schema、Tag、Branch 与扫描 ====================

    @required(table_id=compat.string_types)
    def list_table_versions(self, table_id, marker=None, limit=None, page_no=None,
                            page_size=None, order_by=None, order=None,
                            version=None, branch=None, tagged_only=None,
                            config=None):
        """列举数据表的历史版本。

        Args:
            table_id: 目标表 ID（必填）
            marker: 游标分页标记（可选）
            limit: 每页条数，默认 100（可选）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数（可选）
            order_by: 排序字段（可选）
            order: 排序方向，``asc`` 或 ``desc``（可选）
            version: 精确版本号过滤，命中返回 1 条（可选）
            branch: 分支名，省略或 ``'main'`` 表示主干（可选）
            tagged_only: 是否仅返回已打标签的版本（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``versions``、``has_more``、``next_marker``
        """
        body = build_body([
            ('tableId', table_id),
            ('marker', marker),
            ('limit', limit),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('orderBy', order_by),
            ('order', order),
            ('version', version),
            ('branch', branch),
            ('taggedOnly', tagged_only),
        ])
        return self._send_catalog_request(b'/table/versions', body=body, config=config)

    @required(table_id=compat.string_types, version=compat.integer_types)
    def get_table_version(self, table_id, version, branch=None, config=None):
        """查询数据表单个版本的详细信息。

        Args:
            table_id: 目标表 ID（必填）
            version: 精确版本号（必填）
            branch: 分支名，省略或 ``'main'`` 表示主干（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``version`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('version', version),
            ('branch', branch),
        ])
        return self._send_catalog_request(b'/table/version/get', body=body, config=config)

    @required(table_id=compat.string_types)
    def get_table_schema(self, table_id, version=None, sub_table=None, branch=None,
                         config=None):
        """查询数据表当前版本或指定版本的 Schema 视图。

        Args:
            table_id: 目标表 ID（必填）
            version: 版本号，省略表示当前版本（可选）
            sub_table: LeRobot 子表名（``'frames'`` / ``'videos'`` / ``'meta'``），
                仅 LeRobot 表支持（可选）
            branch: 分支名，省略或 ``'main'`` 表示主干（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``schema``、``scanned``、``latest_scan``
        """
        body = build_body([
            ('tableId', table_id),
            ('version', version),
            ('subTable', sub_table),
            ('branch', branch),
        ])
        return self._send_catalog_request(b'/table/schema', body=body, config=config)

    @required(
        table_id=compat.string_types,
        tag=compat.string_types,
        version=compat.integer_types,
    )
    def create_table_tag(self, table_id, tag, version, branch=None, comment=None,
                         config=None):
        """在数据表的主干或指定分支版本上创建不可变标签（Tag）。

        Args:
            table_id: 目标表 ID（必填）
            tag: 标签名称，表内唯一（必填）
            version: 目标版本号（必填）
            branch: 分支名，省略或 ``'main'`` 表示主干（可选）
            comment: 备注/描述（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含新建的 ``tag`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('tag', tag),
            ('version', version),
            ('branch', branch),
            ('comment', comment),
        ])
        return self._send_catalog_request(b'/table/tag/create', body=body, config=config)

    @required(table_id=compat.string_types, tag=compat.string_types)
    def delete_table_tag(self, table_id, tag, config=None):
        """删除数据表上的指定标签（Tag）。

        Args:
            table_id: 目标表 ID（必填）
            tag: 标签名称（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('tableId', table_id),
            ('tag', tag),
        ])
        return self._send_catalog_request(b'/table/tag/delete', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_table_tags(self, table_id, branch=None, config=None):
        """列举数据表上的标签（Tag）。

        Args:
            table_id: 目标表 ID（必填）
            branch: 按分支过滤标签，省略返回全表标签（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``tags`` 列表及可选
                ``tags_sync_error``、``tags_sync_error_msg``
        """
        body = build_body([
            ('tableId', table_id),
            ('branch', branch),
        ])
        return self._send_catalog_request(b'/table/tags', body=body, config=config)

    @required(table_id=compat.string_types, branch=compat.string_types)
    def create_table_branch(self, table_id, branch, parent_version=None, comment=None,
                            config=None):
        """从数据表 main 分支创建新分支（普通 Lance 表支持）。

        服务端可能同步完成或返回 ``pending=True`` 与 ``op_id``，
        异步场景可通过 :meth:`get_table_branch_op` 轮询结果。

        Args:
            table_id: 目标表 ID（必填）
            branch: 分支名称，表内唯一且不可为 ``'main'``（必填）
            parent_version: 基于 main 的父版本号，省略默认当前最新版本（可选）
            comment: 备注/描述（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``branch``、``pending``、``op_id``
        """
        body = build_body([
            ('tableId', table_id),
            ('branch', branch),
            ('parentVersion', parent_version),
            ('comment', comment),
        ])
        return self._send_catalog_request(b'/table/branch/create', body=body, config=config)

    @required(table_id=compat.string_types, branch=compat.string_types)
    def delete_table_branch(self, table_id, branch, config=None):
        """删除数据表的指定非默认分支。

        若分支存在子分支或标签会返回 409 冲突；异步删除场景返回 ``deleting=True`` 与 ``op_id``，
        可通过 :meth:`get_table_branch_op` 查询进度。

        Args:
            table_id: 目标表 ID（必填）
            branch: 待删除的分支名，不可为 ``'main'``（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``ok``、``deleting``、``op_id``、``message``
        """
        body = build_body([
            ('tableId', table_id),
            ('branch', branch),
        ])
        return self._send_catalog_request(b'/table/branch/delete', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_table_branches(self, table_id, config=None):
        """列举数据表的全部活跃分支（包含 main 主干）。

        Args:
            table_id: 目标表 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``branches`` 列表
        """
        body = build_body([('tableId', table_id)])
        return self._send_catalog_request(b'/table/branch/list', body=body, config=config)

    @required(table_id=compat.string_types, op_id=compat.string_types)
    def get_table_branch_op(self, table_id, op_id, config=None):
        """查询分支异步创建/删除操作的执行状态。

        Args:
            table_id: 目标表 ID（必填）
            op_id: 分支异步操作 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``op`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('opId', op_id),
        ])
        return self._send_catalog_request(b'/table/branch/op/get', body=body, config=config)

    @required(table_id=compat.string_types)
    def refresh_table(self, table_id, config=None):
        """手动触发一次异步元数据扫描任务。

        Args:
            table_id: 目标表 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``scan_id`` 和 ``coalesced``
        """
        body = build_body([('tableId', table_id)])
        return self._send_catalog_request(b'/table/refresh', body=body, config=config)

    @required(table_id=compat.string_types)
    def get_table_scan(self, table_id, scan_id=None, config=None):
        """查询表的元数据扫描任务状态。

        Args:
            table_id: 目标表 ID（必填）
            scan_id: 扫描任务 ID，省略或 <=0 时返回最近一次扫描（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``scan`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('scanId', scan_id),
        ])
        return self._send_catalog_request(b'/table/scan/get', body=body, config=config)

    @required(table_id=compat.string_types, scan_id=compat.integer_types)
    def cancel_table_scan(self, table_id, scan_id, config=None):
        """取消正在执行中的元数据扫描任务。

        Args:
            table_id: 目标表 ID（必填）
            scan_id: 待取消的扫描任务 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('tableId', table_id),
            ('scanId', scan_id),
        ])
        return self._send_catalog_request(b'/table/scan/cancel', body=body, config=config)

    @required(
        table_id=compat.string_types,
        from_version=compat.integer_types,
        to_version=compat.integer_types,
    )
    def get_schema_diff(self, table_id, from_version, to_version,
                        from_branch=None, to_branch=None, config=None):
        """对比数据表两个版本（同分支或跨分支）之间的 Schema 差异。

        Args:
            table_id: 目标表 ID（必填）
            from_version: 基准版本号（必填）
            to_version: 目标版本号（必填）
            from_branch: 基准版本所在分支，省略表示 ``'main'``（可选）
            to_branch: 目标版本所在分支，省略表示 ``'main'``（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``from_digest``、``to_digest``、
                ``identical``、``changes``、``from_num_rows``、``to_num_rows``
        """
        body = build_body([
            ('tableId', table_id),
            ('fromVersion', from_version),
            ('toVersion', to_version),
            ('fromBranch', from_branch),
            ('toBranch', to_branch),
        ])
        return self._send_catalog_request(b'/table/schema/diff', body=body, config=config)

    # ==================== 数据血缘、逻辑血缘、执行节点与血缘图 ====================

    # ---------------------------- 表数据血缘 ----------------------------

    @required(table_id=compat.string_types)
    def get_version_lineage(self, table_id, version=None, config=None):
        """查询数据表指定版本的上游数据血缘。

        Args:
            table_id: 目标表 ID（必填）
            version: 版本号，省略表示当前版本（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``producer``、``engine_kind``、
                ``operation_type``、``inputs``
        """
        body = build_body([
            ('tableId', table_id),
            ('version', version),
        ])
        return self._send_catalog_request(b'/table/lineage', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_downstream(self, table_id, version=None, limit=None, config=None):
        """查询数据表（或指定版本）的下游影响表列表。

        Args:
            table_id: 上游表 ID（必填）
            version: 版本号；省略或 <=0 时按表级跨版本聚合（可选）
            limit: 表级聚合返回上限，默认 1000（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``downstream``、``has_more``、``aggregated``
        """
        body = build_body([
            ('tableId', table_id),
            ('version', version),
            ('limit', limit),
        ])
        return self._send_catalog_request(b'/table/downstream', body=body, config=config)

    @required(table_id=compat.string_types)
    def get_column_lineage(self, table_id, column=None, version=None, config=None):
        """查询数据表的列级血缘。

        Args:
            table_id: 目标表 ID（必填）
            column: 关注的列名（可选）
            version: 版本号，省略表示当前版本（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``column``、``column_lineage_json``、``entries``
        """
        body = build_body([
            ('tableId', table_id),
            ('column', column),
            ('version', version),
        ])
        return self._send_catalog_request(b'/table/column/lineage', body=body, config=config)

    @required(table_id=compat.string_types)
    def get_table_lineage_summary(self, table_id, version=None, config=None):
        """一次性拉取数据表的全局血缘汇总（含数据血缘、逻辑血缘与执行节点）。

        Args:
            table_id: 目标表 ID（必填）
            version: 数据血缘依据的版本号，省略表示当前版本（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``summary`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('version', version),
        ])
        return self._send_catalog_request(b'/table/lineage/summary', body=body, config=config)

    # ---------------------------- 逻辑血缘与执行节点 ----------------------------

    @required(edges=(list, tuple))
    def register_lineage(self, edges, client_token=None, source=None, config=None):
        """上报实体级逻辑血缘边。

        Args:
            edges: :class:`LogicalLineageEdge` 或字典列表（必填）
            client_token: 幂等键，同账号 24 小时内重复提交不再重复落库（可选）
            source: 上报来源枚举，见 :class:`LineageSource`，默认 2=CUSTOMER（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``accepted``、``rejected``、``duplicated``
        """
        body = build_body([
            ('clientToken', client_token),
            ('source', source),
            ('edges', serialize_model_list(edges)),
        ])
        return self._send_catalog_request(b'/lineage/register', body=body, config=config)

    @required(entity_id=compat.string_types, entity_type=compat.string_types)
    def get_entity_lineage(self, entity_id, entity_type, direction=None, config=None):
        """按实体查询其上下游逻辑血缘边。

        Args:
            entity_id: 实体唯一标识（必填）
            entity_type: 实体类型字符串，需与上报时一致（必填）
            direction: 查询方向，0=上游、1=下游、2=双向，默认 2（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``upstream`` 和 ``downstream`` 列表
        """
        body = build_body([
            ('entityId', entity_id),
            ('entityType', entity_type),
            ('direction', direction),
        ])
        return self._send_catalog_request(b'/lineage/entity', body=body, config=config)

    def register_lineage_process(self, process, inputs=None, outputs=None,
                                 client_token=None, source=None, config=None):
        """上报血缘执行节点及其输入/输出实体。

        Args:
            process: 执行节点，:class:`LineageProcess` 或字典（必填）
            inputs: 输入实体列表，元素为 :class:`LineageIO` 或字典（可选）
            outputs: 输出实体列表，元素为 :class:`LineageIO` 或字典（可选）
            client_token: 幂等键，建议与 ``process_key`` 一致（可选）
            source: 上报来源枚举，见 :class:`LineageSource`（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``accepted``、``rejected``、``duplicated``、
                ``process_key``、``inferred_commits``

        Raises:
            ValueError: 当 ``process`` 为 None 时
        """
        if process is None:
            raise ValueError('process must not be None.')
        body = build_body([
            ('clientToken', client_token),
            ('source', source),
            ('process', serialize_model(process)),
            ('inputs', serialize_model_list(inputs) if inputs is not None else None),
            ('outputs', serialize_model_list(outputs) if outputs is not None else None),
        ])
        return self._send_catalog_request(
            b'/lineage/process/register', body=body, config=config)

    @required(process_keys=(list, tuple))
    def batch_get_lineage_process(self, process_keys, config=None):
        """按 processKey 批量查询血缘执行节点（最多 100 个）。

        Args:
            process_keys: 执行节点 key 列表（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items`` 列表
        """
        body = build_body([('processKeys', list(process_keys))])
        return self._send_catalog_request(
            b'/lineage/process/batchGet', body=body, config=config)

    @required(parent_key=compat.string_types)
    def list_lineage_process(self, parent_key, limit=None, config=None):
        """按父级键列举血缘执行节点。

        Args:
            parent_key: 父级键，如 ``aihc-wf-run:{runId}``（必填）
            limit: 返回条数上限，默认 100，最大 1000（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items`` 和 ``has_more``
        """
        body = build_body([
            ('parentKey', parent_key),
            ('limit', limit),
        ])
        return self._send_catalog_request(b'/lineage/process/list', body=body, config=config)

    def get_lineage_graph(self, root, direction=None, depth=None, max_nodes=None,
                          merge_runs=None, config=None):
        """查询以指定实体或执行节点为中心的多跳统一血缘图。

        Args:
            root: 根节点，:class:`LineageEntity` 或字典（必填）
            direction: 遍历方向，0=上游、1=下游、2=双向，默认 2（可选）
            depth: 遍历跳数，范围 1-5，默认 2（可选）
            max_nodes: 最大节点数，默认 300，最大 1000（可选）
            merge_runs: 是否将同一工作流步骤的多次运行合并为单节点，默认 False（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``nodes``、``edges``、``truncated``

        Raises:
            ValueError: 当 ``root`` 为 None 时
        """
        if root is None:
            raise ValueError('root must not be None.')
        body = build_body([
            ('root', serialize_model(root)),
            ('direction', direction),
            ('depth', depth),
            ('maxNodes', max_nodes),
            ('mergeRuns', merge_runs),
        ])
        return self._send_catalog_request(b'/lineage/graph', body=body, config=config)

    # ---------------------------- SDK 血缘自动通知 ----------------------------

    @required(uri=compat.string_types, version=compat.integer_types)
    def notify_lineage_commit(self, uri, version, read_version=None, operation=None,
                              process_key=None, properties=None, config=None):
        """通知 Catalog 数据集产生了新提交，触发元数据扫描。

        Args:
            uri: 数据集存储 URI，如 ``bos://...`` 或 ``s3://...``（必填）
            version: 新提交的版本号（必填）
            read_version: 提交前读取的基准版本号（可选）
            operation: 提交操作类型名称（可选）
            process_key: 执行节点 key（可选）
            properties: 本次提交的 transaction_properties 字符串键值映射（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``queued`` 和 ``table_id``
        """
        body = build_body([
            ('uri', uri),
            ('version', version),
            ('readVersion', read_version),
            ('operation', operation),
            ('processKey', process_key),
            ('properties', properties),
        ])
        return self._send_catalog_request(
            b'/lineage/commit/notify', body=body, config=config)

    @required(process_key=compat.string_types, reads=(list, tuple))
    def notify_lineage_read(self, process_key, reads, config=None):
        """通知 Catalog 当前执行过程读取了哪些数据集及版本（记录 consume 血缘边）。

        Args:
            process_key: 执行节点 key（必填）
            reads: 读取记录列表，元素为 :class:`LineageRead` 或字典，最多 500 条（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``accepted`` 和 ``ignored``
        """
        body = build_body([
            ('processKey', process_key),
            ('reads', serialize_model_list(reads)),
        ])
        return self._send_catalog_request(
            b'/lineage/read/notify', body=body, config=config)

    # ==================== 数据集与湖表版本联动 ====================

    @required(table_id=compat.string_types, name=compat.string_types)
    def generate_dataset(self, table_id, name,
                         visibility_scope=DatasetVisibilityScope.ONLY_OWNER,
                         visibility_user=None, visibility_group=None,
                         mount_path=None, description=None, config=None):
        """基于指定湖表创建百舸数据集并建立 1:1 绑定关系。

        Args:
            table_id: 目标湖表 ID，表需至少有一个已提交版本（必填）
            name: 数据集名称，须匹配 ``[a-z][a-z0-9-]*``，长度不超过 50 且不以 ``-`` 结尾（必填）
            visibility_scope: 可见性范围，见 :class:`DatasetVisibilityScope`，
                默认 ``ONLY_OWNER``（可选）
            visibility_user: ``visibility_scope='USER_GROUP'`` 时的用户授权列表，
                元素为 :class:`DatasetPermissionEntry` 或字典（可选）
            visibility_group: ``visibility_scope='USER_GROUP'`` 时的用户组授权列表，
                元素为 :class:`DatasetPermissionEntry` 或字典（可选）
            mount_path: 默认挂载路径，省略时服务端默认为 ``/mnt/dataset``（可选）
            description: 数据集描述，不超过 1000 字符（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``dataset_id`` 和 ``binding``
        """
        body = build_body([
            ('tableId', table_id),
            ('name', name),
            ('visibilityScope', visibility_scope),
            ('visibilityUser',
             serialize_model_list(visibility_user) if visibility_user is not None else None),
            ('visibilityGroup',
             serialize_model_list(visibility_group) if visibility_group is not None else None),
            ('mountPath', mount_path),
            ('description', description),
        ])
        return self._send_catalog_request(
            b'/table/dataset/generate', body=body, config=config)

    @required(table_id=compat.string_types, dataset_id=compat.string_types)
    def bind_dataset(self, table_id, dataset_id, config=None):
        """将已有百舸数据集与指定湖表建立 1:1 绑定关系。

        要求湖表至少有一个已提交版本，且百舸数据集的 BOS 桶、路径及表格式与湖表一致。
        绑定成功后 ``bind_type`` 为 3（MANUAL），默认 ``version_mode`` 为 1（LATEST）。

        Args:
            table_id: 目标湖表 ID（必填）
            dataset_id: 已有百舸数据集 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含新建的 ``binding`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('datasetId', dataset_id),
        ])
        return self._send_catalog_request(b'/dataset/bind', body=body, config=config)

    @required(dataset_ids=(list, tuple))
    def batch_get_dataset_sync_info(self, dataset_ids, config=None):
        """批量查询数据集与湖表的绑定及同步摘要（单次最多 100 个）。

        Args:
            dataset_ids: 百舸数据集 ID 列表，1-100 个（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items`` 列表
        """
        body = build_body([('datasetIds', list(dataset_ids))])
        return self._send_catalog_request(
            b'/dataset/syncInfo/batchGet', body=body, config=config)

    @required(dataset_id=compat.string_types)
    def list_dataset_versions(self, dataset_id, table_id=None, branch=None,
                              tagged_only=None, page_no=None, page_size=None,
                              order=None, config=None):
        """通过百舸数据集视图分页列举其绑定湖表的版本（支持双轨读鉴权）。

        Args:
            dataset_id: 百舸数据集 ID（必填）
            table_id: 历史多绑定消歧用的湖表 ID（可选）
            branch: 分支名，省略或 ``'main'`` 表示主干（可选）
            tagged_only: 是否仅返回已打标签的版本（可选）
            page_no: 页码，从 1 开始，默认 1（可选）
            page_size: 每页条数，1-100，默认 20（可选）
            order: 排序方向，``asc`` 或 ``desc``，默认 ``desc``（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``table_id``、``table_name``、``format``、
                ``branch``、``branch_state``、``versions``、``has_more``、``page_no``、
                ``page_size``、``total_count`` 等字段
        """
        body = build_body([
            ('datasetId', dataset_id),
            ('tableId', table_id),
            ('branch', branch),
            ('taggedOnly', tagged_only),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('order', order),
        ])
        return self._send_catalog_request(b'/dataset/versions', body=body, config=config)

    @required(dataset_id=compat.string_types)
    def list_dataset_branches(self, dataset_id, table_id=None, config=None):
        """通过百舸数据集视图列举其绑定湖表的活跃分支（支持双轨读鉴权）。

        Args:
            dataset_id: 百舸数据集 ID（必填）
            table_id: 历史多绑定消歧用的湖表 ID（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``table_id``、``format``、``branches``
        """
        body = build_body([
            ('datasetId', dataset_id),
            ('tableId', table_id),
        ])
        return self._send_catalog_request(b'/dataset/branches', body=body, config=config)

    @required(dataset_id=compat.string_types, table_id=compat.string_types)
    def get_dataset_binding(self, dataset_id, table_id, config=None):
        """查询数据集与湖表的绑定详情。

        Args:
            dataset_id: 百舸数据集 ID（必填）
            table_id: 湖表 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``binding`` 对象
        """
        body = build_body([
            ('datasetId', dataset_id),
            ('tableId', table_id),
        ])
        return self._send_catalog_request(b'/dataset/binding/get', body=body, config=config)

    @required(dataset_id=compat.string_types)
    def list_dataset_bindings(self, dataset_id, config=None):
        """列举指定数据集绑定的全部湖表。

        Args:
            dataset_id: 百舸数据集 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``bindings`` 列表
        """
        body = build_body([('datasetId', dataset_id)])
        return self._send_catalog_request(b'/dataset/binding/list', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_table_dataset_bindings(self, table_id, page_no=None, page_size=None,
                                    order_by=None, order=None, config=None):
        """按表反查绑定了该湖表的全部数据集。

        Args:
            table_id: 目标表 ID（必填）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数，默认 100（可选）
            order_by: 排序字段（可选）
            order: 排序方向（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``bindings``、``has_more``、``next_marker``
        """
        body = build_body([
            ('tableId', table_id),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('orderBy', order_by),
            ('order', order),
        ])
        return self._send_catalog_request(
            b'/table/datasetBindings', body=body, config=config)

    @required(dataset_id=compat.string_types, table_id=compat.string_types)
    def unbind_dataset(self, dataset_id, table_id, new_state=None, config=None):
        """解除数据集与湖表的绑定关系（绑定不存在时返回 404）。

        Args:
            dataset_id: 百舸数据集 ID（必填）
            table_id: 湖表 ID（必填）
            new_state: 解绑后状态，2=SOURCE_DELETED 或 3=UNBOUND，默认 3（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('datasetId', dataset_id),
            ('tableId', table_id),
            ('newState', new_state),
        ])
        return self._send_catalog_request(b'/dataset/unbind', body=body, config=config)

    @required(dataset_id=compat.string_types)
    def resolve_dataset_version(self, dataset_id, table_id=None, branch=None,
                                version=None, tag=None, config=None):
        """将数据集绑定解析为实际生效的快照版本、位置及匹配 PFS 副本。

        支持按 ``branch``、``version``、``tag`` 精确解析（``version`` 与 ``tag`` 互斥；
        省略 ``branch`` 时服务端按 ``tag`` 跨分支定位）；历史多绑定场景可传 ``table_id`` 消歧。

        Args:
            dataset_id: 百舸数据集 ID（必填）
            table_id: 湖表 ID，用于历史多绑定消歧或兼容旧版读版策略（可选）
            branch: 目标分支名，省略表示 ``'main'`` 或按 ``tag`` 自动定位（可选）
            version: 指定版本号，与 ``tag`` 互斥（可选）
            tag: 指定标签名，与 ``version`` 互斥（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``table_id``、``table_name``、``format``、
                ``location``、``branch``、``tag``、``effective_version``、``version_mode``、
                ``resolved_from``、``sub_tables``、``pfs_replicas``
        """
        body = build_body([
            ('datasetId', dataset_id),
            ('tableId', table_id),
            ('branch', branch),
            ('version', version),
            ('tag', tag),
        ])
        return self._send_catalog_request(
            b'/dataset/resolveVersion', body=body, config=config)

    @required(
        dataset_id=compat.string_types,
        table_id=compat.string_types,
        version_mode=compat.integer_types,
    )
    def update_dataset_version(self, dataset_id, table_id, version_mode,
                               pinned_version=None, pinned_tag=None, config=None):
        """更新已有数据集绑定的读版策略（绑定不存在时返回 404）。

        Args:
            dataset_id: 百舸数据集 ID（必填）
            table_id: 湖表 ID（必填）
            version_mode: 读版策略，1=LATEST、2=PINNED、3=TAG（LeRobot 表不支持 3）（必填）
            pinned_version: 钉住的版本号，``version_mode=2`` 时必填（可选）
            pinned_tag: 跟随的标签名，``version_mode=3`` 时必填（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含更新后的 ``binding`` 对象
        """
        body = build_body([
            ('datasetId', dataset_id),
            ('tableId', table_id),
            ('versionMode', version_mode),
            ('pinnedVersion', pinned_version),
            ('pinnedTag', pinned_tag),
        ])
        return self._send_catalog_request(b'/dataset/setVersion', body=body, config=config)

    # ==================== 表治理配置与运维任务 ====================

    @required(table_id=compat.string_types, optimizer_type=compat.integer_types)
    def put_optimizer(self, table_id, optimizer_type, enabled=None, schedule_unit=None,
                      schedule_interval=None, terminate_previous=None, resource_cu=None,
                      trigger_threshold=None, retention_sec=None, older_than_sec=None,
                      dry_run=None, delete_rate_limit=None, custom_params=None,
                      filter_expr=None, config=None):
        """创建或更新表的治理（Optimizer）配置。

        Args:
            table_id: 目标表 ID（必填）
            optimizer_type: 治理类型枚举，见 :class:`OptimizerType`（必填）
            enabled: 是否开启定时调度（可选）
            schedule_unit: 调度粒度，3=HOUR、4=DAY（可选）
            schedule_interval: 每 N 个调度粒度触发一次（可选）
            terminate_previous: 触发新任务前是否终止上一个任务（可选）
            resource_cu: 资源规格 CU 数（可选）
            trigger_threshold: 自动触发阈值 JSON 字符串（可选）
            retention_sec: 快照清理历史版本保留时长（秒），下限 86400（可选）
            older_than_sec: 孤儿清理保护时间窗（秒），下限 86400 且不可为 0（可选）
            dry_run: 是否仅预览不真实删除（可选）
            delete_rate_limit: 删除限速 ops/s，0 表示不限速，范围 [0, 10000]（可选）
            custom_params: 透传给 Worker 的治理参数 JSON 字符串（可选）
            filter_expr: 分区过滤条件（WHERE 子句片段）（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含保存后的 ``optimizer`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('type', optimizer_type),
            ('enabled', enabled),
            ('scheduleUnit', schedule_unit),
            ('scheduleInterval', schedule_interval),
            ('terminatePrevious', terminate_previous),
            ('resourceCu', resource_cu),
            ('triggerThreshold', trigger_threshold),
            ('retentionSec', retention_sec),
            ('olderThanSec', older_than_sec),
            ('dryRun', dry_run),
            ('deleteRateLimit', delete_rate_limit),
            ('customParams', custom_params),
            ('filterExpr', filter_expr),
        ])
        return self._send_catalog_request(b'/optimizer/put', body=body, config=config)

    @required(table_id=compat.string_types, optimizer_type=compat.integer_types)
    def get_optimizer(self, table_id, optimizer_type, config=None):
        """查询表指定类型的治理配置。

        Args:
            table_id: 目标表 ID（必填）
            optimizer_type: 治理类型枚举，见 :class:`OptimizerType`（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``optimizer`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('type', optimizer_type),
        ])
        return self._send_catalog_request(b'/optimizer/get', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_optimizers(self, table_id, page_no=None, page_size=None, config=None):
        """列举指定表的全部治理配置。

        Args:
            table_id: 目标表 ID（必填）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数，默认 100（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``optimizers``、``has_more``、``next_marker``
        """
        body = build_body([
            ('tableId', table_id),
            ('pageNo', page_no),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(b'/optimizer/list', body=body, config=config)

    @required(table_id=compat.string_types, optimizer_type=compat.integer_types)
    def delete_optimizer(self, table_id, optimizer_type, config=None):
        """删除表指定类型的治理配置。

        Args:
            table_id: 目标表 ID（必填）
            optimizer_type: 治理类型枚举，见 :class:`OptimizerType`（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('tableId', table_id),
            ('type', optimizer_type),
        ])
        return self._send_catalog_request(b'/optimizer/delete', body=body, config=config)

    @required(table_id=compat.string_types, optimizer_type=compat.integer_types)
    def trigger_optimizer_task(self, table_id, optimizer_type, idempotency_key=None,
                               custom_params=None, config=None):
        """手动触发一次表治理任务。

        Args:
            table_id: 目标表 ID（必填）
            optimizer_type: 治理类型枚举，见 :class:`OptimizerType`（必填）
            idempotency_key: 幂等键，同 (table, type) 下重复触发复用同一任务（可选）
            custom_params: 手动触发时的参数覆盖 JSON 串（如 ``CREATE_INDEX``）（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``task_id``、``task``、``created``
        """
        body = build_body([
            ('tableId', table_id),
            ('type', optimizer_type),
            ('idempotencyKey', idempotency_key),
            ('customParams', custom_params),
        ])
        return self._send_catalog_request(b'/optimizer/trigger', body=body, config=config)

    @required(table_id=compat.string_types, task_id=compat.string_types)
    def get_optimizer_task(self, table_id, task_id, create_time=None, config=None):
        """查询单个治理任务的执行详情。

        Args:
            table_id: 目标表 ID（必填）
            task_id: 治理任务 ID（必填）
            create_time: 任务创建时间（毫秒），传入时走主键点查更快（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``task`` 对象
        """
        body = build_body([
            ('tableId', table_id),
            ('taskId', task_id),
            ('createTime', create_time),
        ])
        return self._send_catalog_request(b'/optimizer/task/get', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_optimizer_tasks(self, table_id, marker=None, limit=None, state_filter=None,
                             page_no=None, page_size=None, type_filter=None, config=None):
        """列举指定表的治理任务历史。

        Args:
            table_id: 目标表 ID（必填）
            marker: 游标分页标记（可选）
            limit: 每页条数（可选）
            state_filter: 按任务状态筛选，0=PENDING..5=SKIPPED（可选）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数，默认 100（可选）
            type_filter: 按治理类型筛选，见 :class:`OptimizerType`（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``tasks``、``has_more``、``next_marker``
        """
        body = build_body([
            ('tableId', table_id),
            ('marker', marker),
            ('limit', limit),
            ('stateFilter', state_filter),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('typeFilter', type_filter),
        ])
        return self._send_catalog_request(b'/optimizer/task/list', body=body, config=config)

    @required(table_id=compat.string_types, task_id=compat.string_types)
    def cancel_optimizer_task(self, table_id, task_id, create_time=None, config=None):
        """取消待执行或运行中的治理任务。

        Args:
            table_id: 目标表 ID（必填）
            task_id: 治理任务 ID（必填）
            create_time: 任务创建时间（毫秒），同 ``get_optimizer_task``（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('tableId', table_id),
            ('taskId', task_id),
            ('createTime', create_time),
        ])
        return self._send_catalog_request(b'/optimizer/task/cancel', body=body, config=config)

    @required(table_id=compat.string_types)
    def preview_orphan_files(self, table_id, marker=None, limit=None,
                             older_than_sec=None, config=None):
        """孤儿文件清理 dry-run 预览（仅返回候选文件，不执行删除）。

        Args:
            table_id: 目标表 ID（必填）
            marker: 透传上一页返回的 ``next_marker``（可选）
            limit: 返回条数上限，<=0 时使用服务端默认值 100（可选）
            older_than_sec: 保护时间窗（秒），<=0 默认 7 天，最小 24 小时（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``files``、``total_bytes``、
                ``has_more``、``next_marker``
        """
        body = build_body([
            ('tableId', table_id),
            ('marker', marker),
            ('limit', limit),
            ('olderThanSec', older_than_sec),
        ])
        return self._send_catalog_request(
            b'/optimizer/orphan/preview', body=body, config=config)

    # ==================== 权限管理、凭证代发与操作审计 ====================

    @required(
        resource_type=compat.integer_types,
        resource_ids=(list, tuple),
        principal_type=compat.integer_types,
        principal_ids=(list, tuple),
    )
    def grant_permission(self, resource_type, resource_ids, principal_type, principal_ids,
                         role=None, effect=None, expire_time=None, config=None):
        """批量为一组主体在一组资源上授予湖内权限（多对多）。

        Args:
            resource_type: 资源层级，1=CATALOG、2=DATABASE、3=TABLE、4=ACCOUNT（必填）
            resource_ids: 资源 ID 列表，上限 20；账号级传 ``['__account__']``（必填）
            principal_type: 主体类型，1=子用户、2=用户组、3=IAM 角色（必填）
            principal_ids: 主体 ID 列表，上限 20，且笛卡尔积不超过 100（必填）
            role: 角色枚举，``effect=1``（ALLOW）时必填，1=ADMIN、2=DEVELOPER、3=VIEWER（可选）
            effect: 生效方式，1=ALLOW（默认）、2=DENY（可选）
            expire_time: 失效时间，须带时区的 ISO8601 字符串，``""`` 或省略表示永久（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含逐组合结果 ``results`` 列表
        """
        body = build_body([
            ('resourceType', resource_type),
            ('resourceIds', list(resource_ids)),
            ('principalType', principal_type),
            ('principalIds', list(principal_ids)),
            ('role', role),
            ('effect', effect),
            ('expireTime', expire_time),
        ])
        return self._send_catalog_request(b'/permission/grant', body=body, config=config)

    @required(resource_id=compat.string_types, principal_id=compat.string_types)
    def update_grant(self, resource_id, principal_id, role=None, effect=None,
                     expire_time=None, config=None):
        """修改一条已有授权的角色、生效方式或失效时间。

        Args:
            resource_id: 目标资源 ID，账号级传 ``'__account__'``（必填）
            principal_id: 目标主体 ID（必填）
            role: 新角色，1=ADMIN、2=DEVELOPER、3=VIEWER（可选）
            effect: 新生效方式，1=ALLOW、2=DENY（可选）
            expire_time: 新失效时间（带时区 ISO8601 字符串）；传 ``""`` 改为永久，
                省略/None 表示保持不变（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('resourceId', resource_id),
            ('principalId', principal_id),
            ('role', role),
            ('effect', effect),
            ('expireTime', expire_time),
        ])
        return self._send_catalog_request(b'/permission/update', body=body, config=config)

    @required(resource_id=compat.string_types, principal_id=compat.string_types)
    def revoke_permission(self, resource_id, principal_id, config=None):
        """回收指定资源上对指定主体的授权（仅删授权，不删资源或数据）。

        Args:
            resource_id: 目标资源 ID（必填）
            principal_id: 目标主体 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('resourceId', resource_id),
            ('principalId', principal_id),
        ])
        return self._send_catalog_request(b'/permission/revoke', body=body, config=config)

    def list_permissions(self, resource_id=None, resource_type=None, principal_id=None,
                         include_inherited=None, page_no=None, page_size=None, config=None):
        """分页列举指定资源或全账号范围内的授权记录。

        Args:
            resource_id: 资源 ID；省略时列举当前账号下全部有权查看的授权（可选）
            resource_type: 按授权来源资源层级过滤，0=不过滤、1-4=具体层级（可选）
            principal_id: 按主体 ID 过滤（可选）
            include_inherited: 指定 ``resource_id`` 时是否包含祖先层级继承授权（可选）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数，上限 100（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``grants``、``has_more``、``next_marker``
        """
        body = build_body([
            ('resourceId', resource_id),
            ('resourceType', resource_type),
            ('principalId', principal_id),
            ('includeInherited', include_inherited),
            ('pageNo', page_no),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(b'/permission/list', body=body, config=config)

    @required(principal_id=compat.string_types)
    def list_principal_permissions(self, principal_id, page_no=None, page_size=None,
                                   config=None):
        """按主体反查其在当前账号下的全部湖内授权记录。

        Args:
            principal_id: 目标 IAM 主体 ID（必填）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数，上限 100（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``grants``、``has_more``、``next_marker``
        """
        body = build_body([
            ('principalId', principal_id),
            ('pageNo', page_no),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(
            b'/permission/principal/list', body=body, config=config)

    @required(table_id=compat.string_types)
    def vend_credential(self, table_id, duration_seconds=None, read_only=None,
                        pinned_version=None, config=None):
        """为指定湖表代发作用域收敛到表前缀的临时 STS 访问凭证。

        Args:
            table_id: 目标表 ID（必填）
            duration_seconds: 凭证有效期（秒），范围 900-7200，默认 3600（可选）
            read_only: 是否只读凭证，False 表示申请可写（READ+PutObject+LIST）（可选）
            pinned_version: 审计记录中钉住的 Lance 版本号（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``access_key_id``、``secret_access_key``、
                ``session_token``、``location``、``expire_time``、``permissions``、
                ``issue_id``、``storage_options``
        """
        body = build_body([
            ('tableId', table_id),
            ('durationSeconds', duration_seconds),
            ('readOnly', read_only),
            ('pinnedVersion', pinned_version),
        ])
        return self._send_catalog_request(b'/credential/vend', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_credential_issues(self, table_id, page_no=None, page_size=None,
                               marker=None, config=None):
        """列举指定湖表的临时凭证签发审计记录（按时间倒序）。

        Args:
            table_id: 目标表 ID（必填）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数，上限 100（可选）
            marker: 上一页返回的 ``next_marker``，传 ``marker`` 时 ``page_no`` 须为 1 或省略（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items``、``has_more``、``next_marker``
        """
        body = build_body([
            ('tableId', table_id),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('marker', marker),
        ])
        return self._send_catalog_request(b'/credential/issues', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_audit_logs(self, table_id, marker=None, limit=None, config=None):
        """列举指定湖表的元数据变更操作审计日志（按事件时间倒序）。

        Args:
            table_id: 目标表 ID（必填）
            marker: 上一页返回的 ``next_marker``（可选）
            limit: 返回条数上限，<=0 默认 50，最大 100（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``logs``、``has_more``、``next_marker``
        """
        body = build_body([
            ('tableId', table_id),
            ('marker', marker),
            ('limit', limit),
        ])
        return self._send_catalog_request(b'/table/audit/list', body=body, config=config)

    # ==================== PFS 副本与数据流转实例 ====================

    @required(
        table_id=compat.string_types,
        pfs_instance=compat.string_types,
        pfs_path=compat.string_types,
    )
    def register_table_replica(self, table_id, pfs_instance, pfs_path, version=None,
                               file_count=None, size_bytes=None, reporter=None,
                               config=None):
        """登记或刷新指定湖表的 PFS 副本记录。

        Args:
            table_id: 目标表 ID（必填）
            pfs_instance: PFS 实例 ID（必填）
            pfs_path: PFS 实例内绝对目录路径，不以 ``/`` 结尾（必填）
            version: 副本对应的表版本号（正整数），省略表示未上报（可选）
            file_count: 副本文件数（非负整数），省略表示未上报（可选）
            size_bytes: 副本字节大小（非负整数），省略表示未上报（可选）
            reporter: 上报者名称，不超过 128 字节；省略时取当前调用者显示名（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``replica`` 对象和 ``created`` 标志
        """
        body = build_body([
            ('tableId', table_id),
            ('pfsInstance', pfs_instance),
            ('pfsPath', pfs_path),
            ('version', version),
            ('fileCount', file_count),
            ('sizeBytes', size_bytes),
            ('reporter', reporter),
        ])
        return self._send_catalog_request(
            b'/table/replica/register', body=body, config=config)

    @required(
        table_id=compat.string_types,
        pfs_instance=compat.string_types,
        pfs_path=compat.string_types,
    )
    def delete_table_replica(self, table_id, pfs_instance, pfs_path, config=None):
        """移除指定湖表的 PFS 副本登记（不删除底层 PFS 文件，幂等）。

        Args:
            table_id: 目标表 ID（必填）
            pfs_instance: PFS 实例 ID（必填）
            pfs_path: PFS 实例内绝对目录路径（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('tableId', table_id),
            ('pfsInstance', pfs_instance),
            ('pfsPath', pfs_path),
        ])
        return self._send_catalog_request(
            b'/table/replica/delete', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_table_replicas(self, table_id, page_no=None, page_size=None, config=None):
        """分页列举指定湖表的 PFS 副本（按最近上报时间倒序）。

        Args:
            table_id: 目标表 ID（必填）
            page_no: 页码，从 1 开始，默认 1（可选）
            page_size: 每页条数，1-100，默认 10（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``replicas``、``has_more``、
                ``next_marker``、``page_no``、``page_size``、``total_count``
        """
        body = build_body([
            ('tableId', table_id),
            ('pageNo', page_no),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(
            b'/table/replica/list', body=body, config=config)

    @required(table_id=compat.string_types, pfs_instance=compat.string_types)
    def record_pfs_flow_instance(self, table_id, pfs_instance, config=None):
        """记录或刷新湖表关联的数据流转 PFS 实例。

        Args:
            table_id: 目标表 ID（必填）
            pfs_instance: PFS 实例 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 通用回执，包含 ``ok``
        """
        body = build_body([
            ('tableId', table_id),
            ('pfsInstance', pfs_instance),
        ])
        return self._send_catalog_request(
            b'/table/pfsFlowInstance/record', body=body, config=config)

    @required(table_id=compat.string_types)
    def list_pfs_flow_instances(self, table_id, config=None):
        """列举指定湖表已记录的数据流转 PFS 实例（按最近使用时间倒序）。

        Args:
            table_id: 目标表 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``instances``、``has_more``、``next_marker``
        """
        body = build_body([('tableId', table_id)])
        return self._send_catalog_request(
            b'/table/pfsFlowInstance/list', body=body, config=config)

    # ==================== 检索引擎管理 ====================

    @required(name=compat.string_types)
    def check_engine_name_availability(self, name, config=None):
        """检查检索引擎名称是否可用。

        Args:
            name: 引擎名称（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``available``、``reason`` 和 ``bucket_name``
        """
        body = build_body([('name', name)])
        return self._send_catalog_request(
            b'/engine/name-availability', body=body, config=config)

    def list_engine_queues(self, resource_pool_type=None, keyword=None,
                           hide_unselectable=None, config=None):
        """查询检索引擎可用的资源队列。

        Args:
            resource_pool_type: 资源池类型，见 :class:`EngineResourcePoolType`（可选）
            keyword: 搜索关键字（可选）
            hide_unselectable: 是否隐藏不可选队列，默认 True（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items`` 和 ``total_count``
        """
        body = build_body([
            ('resourcePoolType', resource_pool_type),
            ('keyword', keyword),
            ('hideUnselectable', hide_unselectable),
        ])
        return self._send_catalog_request(b'/engine/queue/list', body=body, config=config)

    @required(queue_id=compat.string_types)
    def list_engine_blbs(self, queue_id, resource_pool_type=None, keyword=None,
                         data_exit=None, page_no=None, page_size=None, config=None):
        """分页查询资源队列所在 VPC 内的负载均衡实例。

        Args:
            queue_id: 资源队列 ID（必填）
            resource_pool_type: 资源池类型，见 :class:`EngineResourcePoolType`（可选）
            keyword: 搜索关键字（可选）
            data_exit: 数据出口类型，见 :class:`EngineDataExit`，默认 1（可选）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items``、``vpc_id`` 和 ``total_count``
        """
        body = build_body([
            ('queueId', queue_id),
            ('resourcePoolType', resource_pool_type),
            ('keyword', keyword),
            ('dataExit', data_exit),
            ('pageNo', page_no),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(b'/engine/blb/list', body=body, config=config)

    @required(
        cpu=compat.integer_types,
        memory_gib=compat.integer_types,
        instance_count=compat.integer_types,
    )
    def estimate_engine_capacity(self, cpu, memory_gib, instance_count, dim=None,
                                 include_tenant=None, mounts=None, data_cache_mode=None,
                                 data_cache_path=None, data_cache_gib=None, config=None):
        """根据实例规格、向量维度和缓存配置预估检索引擎容量。

        Args:
            cpu: 单实例 CPU 核数，至少 8 核（必填）
            memory_gib: 单实例内存，至少 32 GiB（必填）
            instance_count: 实例数量（必填）
            dim: 向量维度，默认 1024（可选）
            include_tenant: 是否计入租户已有向量，默认 True（可选）
            mounts: 挂载配置列表，每项包含 ``mountType``、``mountPath`` 和对应的存储源 ID（可选）
            data_cache_mode: 缓存模式，取值为 ``auto``、``mem``、``off``、``local`` 或 ``pfs``（可选）
            data_cache_path: 数据缓存目录的绝对路径（可选）
            data_cache_gib: 数据缓存容量，单位为 GiB（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``per_instance``、``vector_rows``、``fit`` 和 ``warnings``
        """
        body = build_body([
            ('cpu', cpu),
            ('memoryGiB', memory_gib),
            ('instanceCount', instance_count),
            ('dim', dim),
            ('includeTenant', include_tenant),
            ('mounts', mounts),
            ('dataCacheMode', data_cache_mode),
            ('dataCachePath', data_cache_path),
            ('dataCacheGiB', data_cache_gib),
        ])
        return self._send_catalog_request(
            b'/engine/capacity/estimate', body=body, config=config)

    @required(
        name=compat.string_types,
        queue_id=compat.string_types,
        blb_id=compat.string_types,
    )
    def create_engine(self, name, queue_id, blb_id, resource_pool_type=None,
                      resource_pool_id=None, cpu=None, memory_gib=None, instance_count=None,
                      priority=None, description=None, tags=None, delete_protect=None,
                      data_exit=None, data_domain=None, data_cert_id=None, query_port=None,
                      http_port=None, stage_uri=None, mounts=None, data_cache_mode=None,
                      data_cache_path=None, data_cache_gib=None, client_token=None,
                      config=None):
        """创建检索引擎。

        Args:
            name: 引擎名称（必填）
            queue_id: 资源队列 ID（必填）
            blb_id: 负载均衡实例 ID（必填）
            resource_pool_type: 资源池类型，见 :class:`EngineResourcePoolType`（可选）
            resource_pool_id: 资源池 ID（可选）
            cpu: 单实例 CPU 核数，至少 8 核（可选）
            memory_gib: 单实例内存，至少 32 GiB（可选）
            instance_count: 实例数量（可选）
            priority: 优先级，见 :class:`EnginePriority`（可选）
            description: 引擎描述（可选）
            tags: 标签列表，每项为包含 ``key`` 和 ``value`` 的字典（可选）
            delete_protect: 是否开启删除保护（可选）
            data_exit: 数据出口类型，见 :class:`EngineDataExit`，默认 1（可选）
            data_domain: 数据出口域名，``data_exit=2`` 时使用（可选）
            data_cert_id: 数据出口证书 ID，``data_exit=2`` 时使用（可选）
            query_port: 查询端口，传 0 时自动选择（可选）
            http_port: HTTP 端口，传 0 时自动选择（可选）
            stage_uri: 用于暂存查询结果的 BOS 根路径，如 ``bos://bucket/prefix``（可选）
            mounts: 挂载配置列表，每项包含 ``mountType``、``mountPath`` 和对应的存储源 ID（可选）
            data_cache_mode: 缓存模式，取值为 ``auto``、``mem``、``off``、``local`` 或 ``pfs``（可选）
            data_cache_path: 数据缓存目录的绝对路径（可选）
            data_cache_gib: 数据缓存容量，单位为 GiB（可选）
            client_token: 请求幂等标识（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含新建的 ``engine`` 对象
        """
        body = build_body([
            ('name', name),
            ('queueId', queue_id),
            ('blbId', blb_id),
            ('resourcePoolType', resource_pool_type),
            ('resourcePoolId', resource_pool_id),
            ('cpu', cpu),
            ('memoryGiB', memory_gib),
            ('instanceCount', instance_count),
            ('priority', priority),
            ('description', description),
            ('tags', tags),
            ('deleteProtect', delete_protect),
            ('dataExit', data_exit),
            ('dataDomain', data_domain),
            ('dataCertId', data_cert_id),
            ('queryPort', query_port),
            ('httpPort', http_port),
            ('stageUri', stage_uri),
            ('mounts', mounts),
            ('dataCacheMode', data_cache_mode),
            ('dataCachePath', data_cache_path),
            ('dataCacheGiB', data_cache_gib),
            ('clientToken', client_token),
        ])
        return self._send_catalog_request(b'/engine/create', body=body, config=config)

    def get_engine(self, engine_id=None, name=None, force_sync=None, config=None):
        """按 ID 或名称查询检索引擎详情。

        Args:
            engine_id: 检索引擎 ID（可选）
            name: 引擎名称，省略 ``engine_id`` 时必填
            force_sync: 是否强制同步引擎状态（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``engine`` 对象

        Raises:
            ValueError: 当 ``engine_id`` 与 ``name`` 同时未传入时
        """
        if engine_id is None and name is None:
            raise ValueError('Either engine_id or name must be provided.')
        body = build_body([
            ('engineId', engine_id),
            ('name', name),
            ('forceSync', force_sync),
        ])
        return self._send_catalog_request(b'/engine/get', body=body, config=config)

    def list_engines(self, page_no=None, page_size=None, filters=None, config=None):
        """分页列举当前账号下的检索引擎。

        Args:
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数（可选）
            filters: 过滤字典，支持 ``name``、``status`` 和 ``engineId``（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items``、``total_count`` 和 ``has_more``
        """
        body = build_body([
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('filters', filters),
        ])
        return self._send_catalog_request(b'/engine/list', body=body, config=config)

    @required(engine_id=compat.string_types)
    def update_engine(self, engine_id, description=None, tags=None, delete_protect=None,
                      config=None):
        """更新检索引擎描述、标签或删除保护设置。

        Args:
            engine_id: 检索引擎 ID（必填）
            description: 引擎描述（可选）
            tags: 标签列表，每项为包含 ``key`` 和 ``value`` 的字典（可选）
            delete_protect: 是否开启删除保护（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``ok`` 和 ``message``
        """
        body = build_body([
            ('engineId', engine_id),
            ('description', description),
            ('tags', tags),
            ('deleteProtect', delete_protect),
        ])
        return self._send_catalog_request(b'/engine/update', body=body, config=config)

    @required(engine_id=compat.string_types)
    def update_engine_config(self, engine_id, be=None, fe=None, dynamic_be=None,
                             dynamic_fe=None, data_cache_mode=None, data_cache_path=None,
                             data_cache_gib=None, config=None):
        """更新检索引擎的 Doris 参数或数据缓存配置。

        Args:
            engine_id: 检索引擎 ID（必填）
            be: BE 静态配置字典（可选）
            fe: FE 静态配置字典（可选）
            dynamic_be: BE 动态配置字典（可选）
            dynamic_fe: FE 动态配置字典（可选）
            data_cache_mode: 缓存模式，更新时支持 ``pfs``、``mem`` 或 ``off``（可选）
            data_cache_path: 数据缓存目录的绝对路径（可选）
            data_cache_gib: 数据缓存容量，单位为 GiB（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含更新后的 ``engine`` 对象
        """
        body = build_body([
            ('engineId', engine_id),
            ('be', be),
            ('fe', fe),
            ('dynamicBe', dynamic_be),
            ('dynamicFe', dynamic_fe),
            ('dataCacheMode', data_cache_mode),
            ('dataCachePath', data_cache_path),
            ('dataCacheGiB', data_cache_gib),
        ])
        return self._send_catalog_request(b'/engine/config/update', body=body, config=config)

    @required(engine_id=compat.string_types, instance_count=compat.integer_types)
    def scale_engine(self, engine_id, instance_count, config=None):
        """调整检索引擎的实例数量。

        Args:
            engine_id: 检索引擎 ID（必填）
            instance_count: 目标实例总数（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``engine`` 和新增的资源用量
        """
        body = build_body([
            ('engineId', engine_id),
            ('instanceCount', instance_count),
        ])
        return self._send_catalog_request(b'/engine/scale', body=body, config=config)

    @required(engine_id=compat.string_types)
    def delete_engine(self, engine_id, config=None):
        """删除指定检索引擎。

        Args:
            engine_id: 检索引擎 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``ok`` 和 ``message``
        """
        body = build_body([('engineId', engine_id)])
        return self._send_catalog_request(b'/engine/delete', body=body, config=config)

    @required(engine_id=compat.string_types)
    def list_engine_instances(self, engine_id, config=None):
        """列举检索引擎实例。

        Args:
            engine_id: 检索引擎 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items`` 和 ``total_count``
        """
        body = build_body([('engineId', engine_id)])
        return self._send_catalog_request(b'/engine/instances', body=body, config=config)

    @required(engine_id=compat.string_types)
    def list_engine_events(self, engine_id, level=None, marker=None, page_size=None,
                           config=None):
        """分页查询检索引擎事件。

        Args:
            engine_id: 检索引擎 ID（必填）
            level: 事件级别，见 :class:`EngineEventLevel`（可选）
            marker: 分页游标，传上一页返回的 ``next_marker``（可选）
            page_size: 每页条数（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items``、``has_more`` 和 ``next_marker``
        """
        body = build_body([
            ('engineId', engine_id),
            ('level', level),
            ('marker', marker),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(b'/engine/events', body=body, config=config)

    @required(engine_id=compat.string_types)
    def get_engine_metrics(self, engine_id, metrics=None, start_time=None, end_time=None,
                           config=None):
        """查询检索引擎监控指标。

        Args:
            engine_id: 检索引擎 ID（必填）
            metrics: 指标名称列表，如 ``cpu_usage``、``query_qps``（可选）
            start_time: 起始时间，支持毫秒时间戳（可选）
            end_time: 结束时间，支持毫秒时间戳（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含指标来源 ``source`` 和时间序列 ``series``
        """
        body = build_body([
            ('engineId', engine_id),
            ('metrics', metrics),
            ('startTime', start_time),
            ('endTime', end_time),
        ])
        return self._send_catalog_request(b'/engine/metrics', body=body, config=config)

    @required(engine_id=compat.string_types)
    def get_engine_connection(self, engine_id, sql=None, config=None):
        """获取检索引擎连接信息和连接示例。

        Args:
            engine_id: 检索引擎 ID（必填）
            sql: 用于生成连接示例的 SQL，默认为 ``SELECT 1``（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``connection`` 对象
        """
        body = build_body([
            ('engineId', engine_id),
            ('sql', sql),
        ])
        return self._send_catalog_request(b'/engine/connection/get', body=body, config=config)

    @required(engine_id=compat.string_types)
    def reset_engine_connection_password(self, engine_id, config=None):
        """重置检索引擎只读账号的连接密码，请勿将响应写入日志。

        Args:
            engine_id: 检索引擎 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``user``、``password`` 和 ``effective_time_ms``
        """
        body = build_body([('engineId', engine_id)])
        return self._send_catalog_request(
            b'/engine/connection/resetPassword', body=body, config=config)

    # ==================== 湖检索表与查询任务 ====================

    def list_accessible_tables(self, engine_id=None, catalog_id=None, database_id=None,
                               keyword=None, has_vector=None, has_fts=None,
                               queryable_only=None, include_unauthorized=None, marker=None,
                               page_size=None, config=None):
        """分页查询湖检索可访问的表。

        Args:
            engine_id: 检索引擎 ID（可选）
            catalog_id: 数据目录 ID（可选）
            database_id: 数据库 ID（可选）
            keyword: 搜索关键字（可选）
            has_vector: 是否仅返回含向量列的表（可选）
            has_fts: 是否仅返回含全文索引的表（可选）
            queryable_only: 是否仅返回可查询的表（可选）
            include_unauthorized: 是否包含未授权表（可选）
            marker: 分页游标，传上一页返回的 ``next_marker``（可选）
            page_size: 每页条数（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items``、``has_more`` 和 ``next_marker``
        """
        body = build_body([
            ('engineId', engine_id),
            ('catalogId', catalog_id),
            ('databaseId', database_id),
            ('keyword', keyword),
            ('hasVector', has_vector),
            ('hasFts', has_fts),
            ('queryableOnly', queryable_only),
            ('includeUnauthorized', include_unauthorized),
            ('marker', marker),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(
            b'/retrieval/table/listAccessible', body=body, config=config)

    @required(table_id=compat.string_types)
    def describe_retrieval_table(self, table_id, version=None, config=None):
        """查询湖表的检索列信息和 Doris 表名。

        Args:
            table_id: 湖表 ID（必填）
            version: 湖表版本号，默认使用当前版本（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``table_id``、``doris_name``、``version`` 和 ``columns``
        """
        body = build_body([
            ('tableId', table_id),
            ('version', version),
        ])
        return self._send_catalog_request(
            b'/retrieval/table/describe', body=body, config=config)

    @required(engine_id=compat.string_types)
    def retrieval_table(self, engine_id, table=None, table_id=None, version=None, config=None):
        """创建只读的湖表查询，构造时不发送请求。

        Args:
            engine_id: 检索引擎 ID
            table: 目录、数据库和表组成的三段限定名
            table_id: 湖表 ID，省略表名时用于查询表描述
            version: 指定的表版本号，必须为正整数
            config: 请求配置覆盖项

        Returns:
            RetrievalQuery: 支持链式筛选、聚合与检索的查询对象
        """
        return RetrievalQuery(self, engine_id, table, table_id, version, config)

    @required(engine_id=compat.string_types, sql=compat.string_types)
    def execute_retrieval_query(self, engine_id, sql, params=None, version_pins=None, mode=None,
                                page_size=None, timeout_sec=None, max_rows=None, max_bytes=None,
                                client_token=None, poll_timeout=300, poll_interval=0.5, wait_ms=5000,
                                with_thumbnail=False, thumb_width=None, config=None):
        """提交只读 SQL，等待查询完成并收集所有结果页。

        Args:
            engine_id: 检索引擎 ID
            sql: 只读 SQL 语句
            params: 按占位符顺序排列的参数
            version_pins: 表版本列表，每项包含 dorisName 和 version（原始 SQL 未带
                ``FOR VERSION AS OF`` 时仅由控制面判权与描述使用，普通 Lance 物理版本建议在 SQL 中显式声明）
            mode: 查询模式，见 :class:`RetrievalQueryMode`
            page_size: 每页条数，支持 10、20、50、100，默认 100
            timeout_sec: 服务端查询超时秒数
            max_rows: 结果行数上限（同时在客户端分页读取阶段强制上限）
            max_bytes: 结果字节数上限
            client_token: 请求幂等标识
            poll_timeout: 客户端轮询时间预算秒数（不含单次阻塞 HTTP 请求传输耗时）
            poll_interval: 两次轮询之间的等待秒数
            wait_ms: 单次长轮询等待毫秒数
            with_thumbnail: 是否返回缩略图
            thumb_width: 缩略图宽度
            config: 请求配置覆盖项

        Returns:
            RetrievalResult: 保留原始列名的查询结果集

        Raises:
            RetrievalQueryError: 查询失败、取消、过期、结果不完整或轮询超时
        """
        result = _submit_and_wait(
            self, engine_id=engine_id, sql=sql, params=params, version_pins=version_pins, mode=mode,
            page_size=page_size, timeout_sec=timeout_sec, max_rows=max_rows, max_bytes=max_bytes,
            client_token=client_token, poll_timeout=poll_timeout, poll_interval=poll_interval,
            wait_ms=wait_ms, config=config)
        result.rows.extend(result._iter_rows(with_thumbnail, thumb_width, max_rows=max_rows))
        if result.total_rows is None:
            result.total_rows = len(result)
        return result

    @required(engine_id=compat.string_types, sql=compat.string_types)
    def submit_retrieval_query(self, engine_id, sql, mode=None, params=None,
                               version_pins=None, page_size=None, timeout_sec=None,
                               max_rows=None, max_bytes=None, client_token=None, config=None):
        """提交湖检索 SQL 查询。

        Args:
            engine_id: 检索引擎 ID（必填）
            sql: 只读 SQL 语句（必填）
            mode: 查询模式，见 :class:`RetrievalQueryMode`（可选）
            params: SQL 占位符对应的参数列表（可选）
            version_pins: 表版本列表，每项包含 ``dorisName`` 和 ``version``（可选）
            page_size: 每页条数，支持 10、20、50、100（可选）
            timeout_sec: 查询超时时间，单位为秒（可选）
            max_rows: 结果行数上限（可选）
            max_bytes: 结果字节数上限（可选）
            client_token: 请求幂等标识（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``query`` 对象，可通过 ``query.query_id`` 跟踪任务
        """
        body = build_body([
            ('engineId', engine_id),
            ('sql', sql),
            ('mode', mode),
            ('params', params),
            ('versionPins', version_pins),
            ('pageSize', page_size),
            ('timeoutSec', timeout_sec),
            ('maxRows', max_rows),
            ('maxBytes', max_bytes),
            ('clientToken', client_token),
        ])
        return self._send_catalog_request(b'/retrieval/query/submit', body=body, config=config)

    @required(query_id=compat.string_types)
    def get_retrieval_query(self, query_id, wait_ms=None, known_phase=None, config=None):
        """查询检索任务状态，支持长轮询。

        Args:
            query_id: 检索任务 ID（必填）
            wait_ms: 长轮询等待时间，单位为毫秒，上限 5000（可选）
            known_phase: 上次返回的 ``query.phase``，进入下一阶段时提前返回（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``query`` 对象
        """
        body = build_body([
            ('queryId', query_id),
            ('waitMs', wait_ms),
            ('knownPhase', known_phase),
        ])
        return self._send_catalog_request(b'/retrieval/query/get', body=body, config=config)

    @required(query_id=compat.string_types)
    def get_retrieval_query_page(self, query_id, page_no=None, page_size=None,
                                 page_token=None, with_thumbnail=None, thumb_width=None,
                                 config=None):
        """按页码或翻页令牌获取检索结果。

        Args:
            query_id: 检索任务 ID（必填）
            page_no: 页码，从 1 开始（可选）
            page_size: 每页条数，支持 10、20、50、100（可选）
            page_token: 翻页令牌，省略 ``page_no`` 时使用（可选）
            with_thumbnail: 是否返回缩略图，默认 False（可选）
            thumb_width: 缩略图宽度，单位为像素，默认 256（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``columns``、二维数组 ``rows`` 和分页信息 ``page``
        """
        body = build_body([
            ('queryId', query_id),
            ('pageNo', page_no),
            ('pageSize', page_size),
            ('pageToken', page_token),
            ('withThumbnail', with_thumbnail),
            ('thumbWidth', thumb_width),
        ])
        return self._send_catalog_request(b'/retrieval/query/page', body=body, config=config)

    @required(query_id=compat.string_types, row_index=compat.integer_types)
    def get_retrieval_query_row(self, query_id, row_index, columns=None, config=None):
        """获取检索结果中一行的列值，使用 ``get_body_map()`` 可保留原始列名。

        Args:
            query_id: 检索任务 ID（必填）
            row_index: 结果集中的行号，从 0 开始（必填）
            columns: 列名列表（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``row_index``、``values`` 和 ``truncated_columns``
        """
        body = build_body([
            ('queryId', query_id),
            ('rowIndex', row_index),
            ('columns', columns),
        ])
        return self._send_catalog_request(b'/retrieval/query/row', body=body, config=config)

    @required(query_id=compat.string_types)
    def cancel_retrieval_query(self, query_id, config=None):
        """取消检索任务。

        Args:
            query_id: 检索任务 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``query`` 对象
        """
        body = build_body([('queryId', query_id)])
        return self._send_catalog_request(b'/retrieval/query/cancel', body=body, config=config)

    @required(engine_id=compat.string_types)
    def list_retrieval_queries(self, engine_id, mine=None, state=None, keyword=None,
                               start_time=None, end_time=None, marker=None, page_size=None,
                               config=None):
        """分页查询指定引擎的检索历史。

        Args:
            engine_id: 检索引擎 ID（必填）
            mine: 是否只查询自己的任务，默认 True（可选）
            state: 任务状态，见 :class:`RetrievalQueryState`（可选）
            keyword: 搜索关键字（可选）
            start_time: 起始时间，支持毫秒时间戳（可选）
            end_time: 结束时间，支持毫秒时间戳（可选）
            marker: 分页游标，传上一页返回的 ``next_marker``（可选）
            page_size: 每页条数（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items``、``has_more`` 和 ``next_marker``
        """
        body = build_body([
            ('engineId', engine_id),
            ('mine', mine),
            ('state', state),
            ('keyword', keyword),
            ('startTime', start_time),
            ('endTime', end_time),
            ('marker', marker),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(b'/retrieval/query/list', body=body, config=config)

    @required(query_id=compat.string_types, media_keys=(list, tuple))
    def resolve_retrieval_media(self, query_id, media_keys, with_thumbnail=None,
                                thumbnail_width=None, config=None):
        """批量解析检索结果中的媒体资源。

        Args:
            query_id: 检索任务 ID（必填）
            media_keys: 媒体标识列表，传入 1 至 100 个 ``mediaKey``（必填）
            with_thumbnail: 是否返回缩略图，默认 True（可选）
            thumbnail_width: 缩略图宽度，单位为像素，默认 240（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含媒体资源列表 ``items``
        """
        body = build_body([
            ('queryId', query_id),
            ('mediaKeys', media_keys),
            ('withThumbnail', with_thumbnail),
            ('thumbnailWidth', thumbnail_width),
        ])
        return self._send_catalog_request(b'/retrieval/media/resolve', body=body, config=config)

    # ==================== 湖检索导出任务 ====================

    @required(engine_id=compat.string_types, export_format=compat.integer_types, target=dict)
    def create_retrieval_export(self, engine_id, export_format, target, query_id=None,
                                sql=None, name=None, columns=None, sign_media=None,
                                client_token=None, config=None):
        """使用已有检索任务的 SQL 或指定 SQL 创建导出任务。

        Args:
            engine_id: 检索引擎 ID（必填）
            export_format: 导出格式，见 :class:`RetrievalExportFormat`（必填）
            target: 目标字典，Parquet 使用 ``bucket`` 和可选的 ``prefix``，
                Lance 表使用 ``databaseId``、``tableName`` 和可选的 ``path``（必填）
            query_id: 源检索任务 ID，优先于 ``sql``（可选）
            sql: 只读 SQL 语句，省略 ``query_id`` 时必填
            name: 导出任务名称（可选）
            columns: 列名列表（可选）
            sign_media: 是否签发媒体链接（可选）
            client_token: 请求幂等标识（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``job`` 对象，可通过 ``job.job_id`` 跟踪任务

        Raises:
            ValueError: 当 ``query_id`` 与 ``sql`` 同时未传入时
        """
        if query_id is None and sql is None:
            raise ValueError('Either query_id or sql must be provided.')
        body = build_body([
            ('engineId', engine_id),
            ('format', export_format),
            ('target', target),
            ('queryId', query_id),
            ('sql', sql),
            ('name', name),
            ('columns', columns),
            ('signMedia', sign_media),
            ('clientToken', client_token),
        ])
        return self._send_catalog_request(b'/retrieval/export/create', body=body, config=config)

    @required(engine_id=compat.string_types)
    def list_retrieval_exports(self, engine_id, mine=None, keyword=None, marker=None,
                               page_size=None, config=None):
        """分页查询指定引擎的导出任务。

        Args:
            engine_id: 检索引擎 ID（必填）
            mine: 是否只查询自己的任务，默认 True（可选）
            keyword: 搜索关键字（可选）
            marker: 分页游标，传上一页返回的 ``next_marker``（可选）
            page_size: 每页条数（可选）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``items``、``has_more`` 和 ``next_marker``
        """
        body = build_body([
            ('engineId', engine_id),
            ('mine', mine),
            ('keyword', keyword),
            ('marker', marker),
            ('pageSize', page_size),
        ])
        return self._send_catalog_request(b'/retrieval/export/list', body=body, config=config)

    @required(job_id=compat.string_types)
    def get_retrieval_export(self, job_id, config=None):
        """查询导出任务详情。

        Args:
            job_id: 导出任务 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``job`` 对象
        """
        body = build_body([('jobId', job_id)])
        return self._send_catalog_request(b'/retrieval/export/get', body=body, config=config)

    @required(job_id=compat.string_types)
    def cancel_retrieval_export(self, job_id, config=None):
        """取消导出任务。

        Args:
            job_id: 导出任务 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``job`` 对象
        """
        body = build_body([('jobId', job_id)])
        return self._send_catalog_request(b'/retrieval/export/cancel', body=body, config=config)

    @required(job_id=compat.string_types)
    def retry_retrieval_export(self, job_id, config=None):
        """重试导出任务。

        Args:
            job_id: 导出任务 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含新建的 ``job`` 对象
        """
        body = build_body([('jobId', job_id)])
        return self._send_catalog_request(b'/retrieval/export/retry', body=body, config=config)

    @required(job_id=compat.string_types)
    def resign_retrieval_export(self, job_id, config=None):
        """为已成功且开启了 ``sign_media`` 的导出任务重新签发媒体下载链接。

        Args:
            job_id: 导出任务 ID（必填）
            config: 单次请求配置覆盖项（可选）

        Returns:
            baidubce.bce_response.BceResponse: 包含 ``sign_list_uri``、``signed_count``、
                ``unsigned_count`` 和 ``expire_time_ms``
        """
        body = build_body([('jobId', job_id)])
        return self._send_catalog_request(b'/retrieval/export/resign', body=body, config=config)
