from typing import Dict, Any, List, Optional, Union

from pydantic import BaseModel


# import paho.mqtt.client as mqtt

# 定义API模型
class TemplateParameters(BaseModel):
    template_id: str
    parameters: Dict[str, Any] = {}


class MinioConfig(BaseModel):
    bucket_name: str
    object_paths: List[Union[str, Dict[str, str]]]  # 支持字符串或 {path: str, file_id: str} 结构
    access_key: str
    access_secret: str
    host: str
    ttype: str


class DatasetConfig(BaseModel):
    id: str
    name: str
    minio_config: MinioConfig
    parent_dataset_id: Optional[str] = None


class WorkflowDefinition(BaseModel):
    name: str
    task_type: str
    description: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    node_task_mapping: Optional[Dict[str, int]] = None
    dependency_mapping: Optional[Dict[str, Dict[str, List[int]]]] = None


class PipelineRequest(BaseModel):
    pipeline_config: WorkflowDefinition
    datasets_config: List[DatasetConfig]
    pipeline_id: Optional[str] = None
    parent_pipeline_id: Optional[str] = None  # 父流水线ID，用于表征流水线的层级关系
    total_tasks: Optional[int] = None  # 父流水线的总任务数，仅在首次创建时设置
    call_by_cron: Optional[bool] = False
    api_key: Optional[str] = ''
    output_dir: Optional[str] = None  # 流水线执行成功后，结果文件上传到S3的目标目录


class SubTask(BaseModel):
    name: str
    state: str
    msg: str = ""
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration: Optional[float] = None  # Duration in seconds
    sub_progress: Optional[float] = None  # Progress percentage


class WorkflowStatus(BaseModel):
    id: str
    name: str
    status: str
    sub_tasks: List[SubTask] = []
    parent_pipeline_id: Optional[str] = None


class WorkflowResult(BaseModel):
    id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    sub_tasks: List[SubTask] = []
    nodes_info: Optional[List[Dict[str, Any]]] = None  # Add new field for node info
    pipeline_config: Optional[Dict[str, Any]] = None  # Add pipeline_config for accurate progress calculation
    progress: Optional[float] = None  # Add progress field
    parent_pipeline_id: Optional[str] = None
    file_id: Optional[str] = None


class SimplePipelineInfo(BaseModel):
    """精简的 pipeline 信息，用于父 pipeline 的子 pipeline 列表"""
    pipeline_id: str
    filename: str  # 精简后的文件名
    file_id: Optional[str] = None  # 关联的文件ID


class ParentPipelineResult(BaseModel):
    """父流水线的响应模型，包含所有子pipeline的信息"""
    is_parent: bool = True
    id: str  # parent_pipeline_id
    pipelines: List[SimplePipelineInfo]  # 精简后的子pipeline列表，只包含 pipeline_id 和 filename
    status: str = "UNKNOWN"  # 父流水线的聚合状态
    progress: float = 0.0  # 父流水线的聚合进度（0-100）


class QueryResultRequest(BaseModel):
    parent_pipeline_id: str  # 父流水线ID
    pipeline_id: str  # 子流水线ID
    task_id: int  # 任务ID，-1 表示查询最新任务
    page: int = 1
    page_size: int = 10
    file_id: Optional[str] = None  # 可选的文件ID过滤参数


class QueryResultResponse(BaseModel):
    """查询结果响应"""
    pipeline_id: str  # 子流水线ID
    task_id: int  # 实际查询的任务ID
    results: List[Dict[str, Any]]  # 结果列表
    total_count: int  # 总记录数
    page: int
    page_size: int


class OperatorInfo(BaseModel):
    id: str
    name: str
    type1: str = "unknown"  # 第一级类型，默认为unknown
    type2: str = "unknown"  # 第二级类型，默认为unknown
    type: str  # 第三级类型（保持原有字段）
    description: str
    parameters: Dict[str, Any]
    config: Dict[str, Any]
    configrable_fields: List[Dict[str, Any]]


class OperatorInfoSimple(BaseModel):
    """简化版算子信息，用于/all-operators接口"""
    id: str
    name: str
    type: str  # 算子类型
    description: str
    parameters: Dict[str, Any]  # 只保留parameters，移除config字段


class ResultDownloadRequest(BaseModel):
    workflow_id: str
    task_name: str
    minio_config: MinioConfig
    task_id: Optional[int] = -1  # Add task_id parameter, default to -1 for final result
    task_type: Optional[str] = 'reasoning'
    export_type: Optional[str] = 'pdf'  # 新增导出类型，默认pdf


# Define the response model for the download URL
class ResultDownloadResponse(BaseModel):
    workflow_id: str
    object_name: str
    download_url: str