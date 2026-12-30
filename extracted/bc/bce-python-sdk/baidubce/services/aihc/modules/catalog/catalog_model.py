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
AIHC 数据湖目录服务（Catalog）枚举常量与请求参数模型。
"""
from __future__ import absolute_import


def build_body(fields):
    """构造请求体字典，跳过值为 None 的可选字段。

    保留 0、False、空字符串和空容器，确保调用方能区分"省略字段"与"显式传空/零值"
    （例如 ``expire_time=""`` 表示永久授权）。

    Args:
        fields: ``(json_key, value)`` 二元组序列

    Returns:
        dict: 过滤后的 JSON 请求体字典
    """
    body = {}
    for key, value in fields:
        if value is not None:
            body[key] = value
    return body


def serialize_model(item):
    """将模型对象或字典序列化为请求字典。

    Args:
        item: 实现 ``to_dict()`` 方法的模型实例，或普通 dict

    Returns:
        dict: 序列化后的字典

    Raises:
        TypeError: 当 ``item`` 既不是 dict 也未实现 ``to_dict()`` 时
    """
    if hasattr(item, 'to_dict'):
        return item.to_dict()
    if isinstance(item, dict):
        return item
    raise TypeError('Expected dict or model with to_dict(), got %s' % type(item).__name__)


def serialize_model_list(items):
    """将模型对象或字典列表序列化为字典列表。

    Args:
        items: 模型实例或字典组成的 list / tuple

    Returns:
        list: 序列化后的字典列表

    Raises:
        TypeError: 当 ``items`` 不是 list 或 tuple 时
    """
    if not isinstance(items, (list, tuple)):
        raise TypeError('Expected list or tuple, got %s' % type(items).__name__)
    return [serialize_model(item) for item in items]


class ResourceType(object):
    """权限接口使用的资源层级枚举。"""

    ALL = 0
    CATALOG = 1
    DATABASE = 2
    TABLE = 3
    ACCOUNT = 4


class PrincipalType(object):
    """授权支持的 IAM 主体类型枚举。"""

    IAM_USER = 1
    IAM_GROUP = 2
    IAM_ROLE = 3


class Role(object):
    """湖内 RBAC 角色枚举（数值越小权限越高）。"""

    NONE = 0
    ADMIN = 1
    DEVELOPER = 2
    VIEWER = 3


class DefaultRole(object):
    """目录的账号内其他成员默认角色枚举。"""

    FALLBACK_VIEWER = 0
    ADMIN = 1
    DEVELOPER = 2
    VIEWER = 3
    NONE = 9


class Effect(object):
    """权限生效方式枚举。"""

    ALLOW = 1
    DENY = 2


class TableFormat(object):
    """湖表存储格式枚举。"""

    LANCE = 1
    LEROBOT_LANCE = 2


class BranchState(object):
    """数据表分支状态枚举。"""

    NORMAL = 0
    CREATING = 1
    DELETING = 2
    ABNORMAL = 3
    DELETE_FAILED = 4


class BranchOpType(object):
    """数据表分支异步操作类型枚举。"""

    CREATE = 1
    DELETE = 2


class BranchOpState(object):
    """数据表分支异步操作状态枚举。"""

    PENDING = 0
    RUNNING = 1
    SUCCEEDED = 2
    FAILED = 3


class ManagedMode(object):
    """建表/托管方式枚举。"""

    IMPORT_FROM_BOS = 1
    IMPORT_FROM_DATASET = 2
    CREATE_EMPTY = 3


class OperationType(object):
    """Lance 表版本提交操作类型枚举。"""

    UNKNOWN = 0
    APPEND = 1
    OVERWRITE = 2
    DELETE = 3
    UPDATE = 4
    MERGE = 5
    RESTORE = 6
    REWRITE = 7
    CREATE_INDEX = 8
    PROJECT = 9


class ChangeType(object):
    """Schema 对比的列变更类型枚举。"""

    ADDED = 1
    REMOVED = 2
    TYPE_CHANGED = 3


class VersionMode(object):
    """数据集绑定湖表的读版策略枚举。"""

    LATEST = 1
    PINNED = 2
    TAG = 3


class DatasetBindingState(object):
    """数据集绑定状态枚举。"""

    BOUND = 1
    SOURCE_DELETED = 2
    UNBOUND = 3


class DatasetVisibilityScope(object):
    """生成百舸数据集时的可见性范围枚举。"""

    ONLY_OWNER = 'ONLY_OWNER'
    ALL_PEOPLE = 'ALL_PEOPLE'
    USER_GROUP = 'USER_GROUP'


class DatasetSyncState(object):
    """数据集与湖表同步绑定状态枚举。"""

    UNBOUND = 'UNBOUND'
    BOUND = 'BOUND'
    SOURCE_DELETED = 'SOURCE_DELETED'
    MULTIPLE_BINDINGS = 'MULTIPLE_BINDINGS'


class OptimizerType(object):
    """表治理任务类型枚举。"""

    COMPACTION = 1
    SNAPSHOT_CLEANUP = 2
    ORPHAN_CLEANUP = 3
    TIERING = 4
    EVICTION = 5
    CREATE_INDEX = 6


class OptimizerTaskState(object):
    """表治理任务执行状态枚举。"""

    PENDING = 0
    RUNNING = 1
    SUCCEEDED = 2
    FAILED = 3
    CANCELED = 4
    SKIPPED = 5


class ScheduleUnit(object):
    """表治理定时调度粒度枚举。"""

    HOUR = 3
    DAY = 4


class LineageSource(object):
    """逻辑血缘上报来源枚举。"""

    WORKFLOW = 1
    CUSTOMER = 2
    MANUAL = 3
    TRAINING = 4
    INFERENCE = 5
    SDK = 6


class LineageDirection(object):
    """血缘查询方向枚举。"""

    UPSTREAM = 0
    DOWNSTREAM = 1
    BOTH = 2


class EngineStatus(object):
    """检索引擎运行状态枚举。"""

    DEPLOYING = 1
    RUNNING = 2
    STOPPED = 3
    ABNORMAL = 4
    DELETING = 5
    DELETED = 6


class EngineOperation(object):
    """检索引擎当前变更操作枚举。"""

    NONE = 0
    CREATING = 1
    SCALING = 2
    UPGRADING = 3
    DELETING = 4


class EngineDataExit(object):
    """检索引擎数据出口类型枚举。"""

    PROXY = 1
    DIRECT = 2


class EngineResourcePoolType(object):
    """检索引擎资源池类型枚举。"""

    SERVERLESS = 'serverless'
    SELF_MANAGED = 'selfManaged'


class EnginePriority(object):
    """检索引擎调度优先级枚举。"""

    HIGH = 'high'
    NORMAL = 'normal'
    LOW = 'low'


class EngineMountType(object):
    """检索引擎存储挂载类型枚举。"""

    PFS = 1
    BOS = 2
    DATASET = 3


class EngineInstanceRole(object):
    """检索引擎实例角色枚举。"""

    UNKNOWN = 0
    FE_MASTER_BE = 1
    FE_FOLLOWER_BE = 2
    BE_ONLY = 3


class EngineInstanceStatus(object):
    """检索引擎实例状态枚举。"""

    STARTING = 1
    RUNNING = 2
    EXCEPTION = 3
    TERMINATING = 4


class EngineEventLevel(object):
    """检索引擎事件级别枚举。"""

    INFO = 1
    WARNING = 2
    ERROR = 3


class RetrievalQueryState(object):
    """湖检索查询任务状态枚举。"""

    PENDING = 1
    RUNNING = 2
    SUCCEEDED = 3
    FAILED = 4
    CANCELLED = 5
    EXPIRED = 6


class RetrievalQueryPhase(object):
    """湖检索查询执行阶段枚举。"""

    NONE = 0
    QUEUED = 1
    AUTHORIZING = 2
    EXECUTING = 3
    STREAMING = 4
    FINISHED = 5


class RetrievalQueryMode(object):
    """湖检索查询模式枚举。"""

    INTERACTIVE = 1
    BACKGROUND = 2


class RetrievalExportFormat(object):
    """湖检索导出格式枚举。"""

    PARQUET = 1
    LANCE_TABLE = 2


class RetrievalExportState(object):
    """湖检索导出任务状态枚举。"""

    QUEUED = 1
    RUNNING = 2
    SUCCEEDED = 3
    FAILED = 4
    CANCELLED = 5


class LineageEntity(object):
    """逻辑血缘与血缘图查询使用的实体节点模型。"""

    def __init__(self, entity_id, entity_type, entity_name=None):
        """初始化血缘实体节点。

        Args:
            entity_id: 实体唯一标识（如 ``tbl-xxx``、``dataset-xxx``、路径 URI 等，必填）
            entity_type: 实体类型开放字符串（如 ``table``、``dataset``、``process`` 等，必填）
            entity_name: 实体展示名称（可选）
        """
        self.entity_id = entity_id
        self.entity_type = entity_type
        self.entity_name = entity_name

    def to_dict(self):
        """转换为 OpenAPI 请求体字典。"""
        return build_body([
            ('entityId', self.entity_id),
            ('entityType', self.entity_type),
            ('entityName', self.entity_name),
        ])


class LogicalLineageEdge(object):
    """实体级逻辑血缘边模型。"""

    def __init__(self, src, dst, columns=None, run_id=None, workflow_id=None,
                 op=None, properties=None, properties_location=None,
                 step_id=None, job_id=None):
        """初始化逻辑血缘边。

        Args:
            src: 上游实体（LineageEntity 或 dict，必填）
            dst: 下游实体（LineageEntity 或 dict，必填）
            columns: 列级血缘 JSON 字符串（可选）
            run_id: 工作流运行 ID（可选）
            workflow_id: 工作流 ID（可选）
            op: 算子名称（可选）
            properties: 自定义属性 JSON 字符串，长度不超过 4096 字节（可选）
            properties_location: 超大属性预上传至 BOS 的路径指针（可选）
            step_id: 工作流步骤 ID（可选）
            job_id: 平台作业 ID（可选）
        """
        self.src = src
        self.dst = dst
        self.columns = columns
        self.run_id = run_id
        self.workflow_id = workflow_id
        self.op = op
        self.properties = properties
        self.properties_location = properties_location
        self.step_id = step_id
        self.job_id = job_id

    def to_dict(self):
        """转换为 OpenAPI 请求体字典。"""
        return build_body([
            ('src', serialize_model(self.src) if self.src is not None else None),
            ('dst', serialize_model(self.dst) if self.dst is not None else None),
            ('columns', self.columns),
            ('runId', self.run_id),
            ('workflowId', self.workflow_id),
            ('op', self.op),
            ('properties', self.properties),
            ('propertiesLocation', self.properties_location),
            ('stepId', self.step_id),
            ('jobId', self.job_id),
        ])


class LineageProcess(object):
    """血缘执行节点模型（工作流步骤 / 训练 / 推理 / 在线服务部署）。"""

    def __init__(self, process_key=None, process_type=None, system=None,
                 parent_key=None, workflow_id=None, run_id=None, step_id=None,
                 job_id=None, node_id=None, source_job_id=None,
                 parent_run_id=None, name=None, status=None, start_time=None,
                 end_time=None, console_url=None, properties=None, source=None,
                 workflow_name=None, step_name=None, run_name=None,
                 upstream_step_ids=None):
        """初始化血缘执行节点。

        Args:
            process_key: 执行节点唯一键；workflow_id/run_id/step_id 齐全时可省略由服务端推导（可选）
            process_type: 执行类型，如 ``workflow_step``、``training_job``、``custom``（可选）
            system: 上报系统名称，如 ``aihc-workflow``、``aihc-training``（可选）
            parent_key: 父级归属键，如 ``aihc-wf-run:{runId}``（可选）
            workflow_id: 工作流 ID（可选）
            run_id: 工作流运行 ID（可选）
            step_id: 工作流步骤 ID（可选）
            job_id: 平台作业 ID（可选）
            node_id: 节点 ID（可选）
            source_job_id: 重跑/重试的来源作业 ID（可选）
            parent_run_id: 全量重提时的来源运行 ID（可选）
            name: 执行节点展示名（可选）
            status: 执行状态，如 ``RUNNING``、``SUCCEEDED``、``FAILED``（可选）
            start_time: 开始时间，毫秒时间戳（可选）
            end_time: 结束时间，毫秒时间戳（可选）
            console_url: 控制台跳转链接（可选）
            properties: 自定义属性 JSON 字符串，长度不超过 4096 字节（可选）
            source: 上报来源枚举，见 :class:`LineageSource`（可选）
            workflow_name: 工作流展示名（可选）
            step_name: 步骤展示名（可选）
            run_name: 运行展示名（可选）
            upstream_step_ids: 同一次运行内的直接上游步骤 stepId 列表（可选）
        """
        self.process_key = process_key
        self.process_type = process_type
        self.system = system
        self.parent_key = parent_key
        self.workflow_id = workflow_id
        self.run_id = run_id
        self.step_id = step_id
        self.job_id = job_id
        self.node_id = node_id
        self.source_job_id = source_job_id
        self.parent_run_id = parent_run_id
        self.name = name
        self.status = status
        self.start_time = start_time
        self.end_time = end_time
        self.console_url = console_url
        self.properties = properties
        self.source = source
        self.workflow_name = workflow_name
        self.step_name = step_name
        self.run_name = run_name
        self.upstream_step_ids = upstream_step_ids

    def to_dict(self):
        """转换为 OpenAPI 请求体字典。"""
        return build_body([
            ('processKey', self.process_key),
            ('processType', self.process_type),
            ('system', self.system),
            ('parentKey', self.parent_key),
            ('workflowId', self.workflow_id),
            ('runId', self.run_id),
            ('stepId', self.step_id),
            ('jobId', self.job_id),
            ('nodeId', self.node_id),
            ('sourceJobId', self.source_job_id),
            ('parentRunId', self.parent_run_id),
            ('name', self.name),
            ('status', self.status),
            ('startTime', self.start_time),
            ('endTime', self.end_time),
            ('consoleUrl', self.console_url),
            ('properties', self.properties),
            ('source', self.source),
            ('workflowName', self.workflow_name),
            ('stepName', self.step_name),
            ('runName', self.run_name),
            ('upstreamStepIds', self.upstream_step_ids),
        ])


class LineageIO(object):
    """执行节点的输入或输出实体描述模型。"""

    def __init__(self, entity, role=None, observed_version=None, columns=None):
        """初始化执行节点输入/输出项。

        Args:
            entity: 输入或输出实体（LineageEntity 或 dict，必填）
            role: 业务角色，如 ``train_data``、``eval_data``、``model``（可选）
            observed_version: 实际观测到的读取版本号，未知传 0 或省略（可选）
            columns: 列映射 JSON 字符串（可选）
        """
        self.entity = entity
        self.role = role
        self.observed_version = observed_version
        self.columns = columns

    def to_dict(self):
        """转换为 OpenAPI 请求体字典。"""
        return build_body([
            ('entity', serialize_model(self.entity) if self.entity is not None else None),
            ('role', self.role),
            ('observedVersion', self.observed_version),
            ('columns', self.columns),
        ])


class LineageRead(object):
    """用于 NotifyLineageRead 上报的数据集读取记录模型。"""

    def __init__(self, uri, version=None):
        """初始化读取记录。

        Args:
            uri: 数据集存储路径 URI，如 ``bos://bucket/prefix`` 或 ``s3://...``（必填）
            version: 读取的数据集版本号（可选）
        """
        self.uri = uri
        self.version = version

    def to_dict(self):
        """转换为 OpenAPI 请求体字典。"""
        return build_body([
            ('uri', self.uri),
            ('version', self.version),
        ])


class DatasetPermissionEntry(object):
    """生成百舸数据集时的可见性用户/用户组授权项模型。"""

    def __init__(self, entry_id, permission, name=None):
        """初始化数据集可见性授权项。

        Args:
            entry_id: 用户 ID 或用户组 ID（必填）
            permission: 权限等级，``'r'`` 或 ``'rw'``（必填）
            name: 展示名称（可选）
        """
        self.entry_id = entry_id
        self.permission = permission
        self.name = name

    def to_dict(self):
        """转换为 OpenAPI 请求体字典。"""
        return build_body([
            ('id', self.entry_id),
            ('permission', self.permission),
            ('name', self.name),
        ])
