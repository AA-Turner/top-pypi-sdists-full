"""
Cache utilities for pipeline metadata
"""
import os
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


def get_dependency_mapping(pipeline_id: str) -> Optional[Dict[str, Dict[str, List[int]]]]:
    import requests
    resp = requests.get(f'{os.environ["BACKEND_PRIVATE_URI"]}/api/v2/pipelines/{pipeline_id}/dependency_mapping/')
    resp.raise_for_status()
    return resp.json()['data']


def get_node_input_output_task_ids(pipeline_id: str, node_id: str) -> Dict[str, List[int]]:
    """
    从dependency_mapping缓存中获取指定node的input_task_id和output_task_id列表

    Args:
        pipeline_id: 流水线ID
        node_id: 节点ID

    Returns:
        包含input_task_id和output_task_id列表的字典，格式为 {"input_task_id": [1,2], "output_task_id": [3,4]}
        如果未找到则返回空列表
    """
    dependency_mapping = get_dependency_mapping(pipeline_id)
    if dependency_mapping and node_id in dependency_mapping:
        return dependency_mapping[node_id]
    else:
        logger.warning(f"No dependency mapping found for pipeline {pipeline_id}, node {node_id}")
        return {"input_task_id": [], "output_task_id": []}
