"""Request models for the workflow HTTP API."""

from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel


class MinioConnectionConfig(BaseModel):
    bucket_name: str
    access_key: str
    access_secret: str
    host: str
    ttype: str


class MinioConfig(MinioConnectionConfig):
    object_paths: List[Union[str, Dict[str, str]]]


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
    pipeline_id: str
    parent_pipeline_id: Optional[str] = None
    total_tasks: Optional[int] = None
    call_by_cron: bool = False
    output_dir: Optional[str] = None


class PipelineKillRequest(BaseModel):
    pipeline_id: str
