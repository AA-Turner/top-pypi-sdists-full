import json

from datasketch import MinHash
from adp_operator.core.constants import USER_PREFIX, SYS_PREFIX
from clickhouse_driver.client import Client

from adp_operator.utils.myscale_utils import DB_NAME, TABLE_NAME
from adp_operator.operators.adp_redis import ADPRedis


def compute_min_hashes(item: dict, num_hashes: int = 3) -> list:
    """
    对item的所有user:字段分词后，生成num_hashes个minhash值
    """
    concat = ''.join(str(v) for k, v in item.items() if k.startswith(USER_PREFIX))
    # 简单分词（可替换为更复杂的分词器）
    tokens = concat.split()
    m = MinHash(num_perm=num_hashes)
    for token in tokens:
        m.update(token.encode('utf8'))
    return list(m.hashvalues)


def get_distributed_unique_id(key: str = f"{SYS_PREFIX}raw_data_id") -> int:
    """
    使用Redis自增生成全局唯一ID
    :param key: Redis中自增的key
    :return: 全局唯一的自增ID
    """
    return ADPRedis.get_client().incr(key)


# 插入数据到myscale
def insert_processing_data_ch(
        client: Client,
        pipeline_id: str,
        task_id: str,
        data_list: list,
        min_hashes_list: list = None,
        file_id: str = "",
        parent_pipeline_id: str = "",
        filename: str = ""
):
    """
    Insert a batch of records into dataflow_table.
    Each item in data_list should be a dict with the final JSON structure (including sys:raw_data_id).
    min_hashes_list should be a list of arrays (or empty arrays) of the same length as data_list.
    file_id: 原始文件的唯一标识符，用于追踪数据来源
    parent_pipeline_id: 父流水线ID，用于表征流水线的层级关系
    filename: 从文件路径中提取的不带路径和扩展名的文件名
    """
    if min_hashes_list is None:
        min_hashes_list = [[] for _ in data_list]
    records = []
    for i, (data, min_hashes) in enumerate(zip(data_list, min_hashes_list)):
        if isinstance(data, dict):
            # 自动填充 pipeline_id, task_id, raw_data_id, min_hashes, file_id, filename 字段
            data_with_sys = dict(data)
            if file_id:
                data_with_sys.setdefault(f"{SYS_PREFIX}file_id", file_id)
            if filename:
                data_with_sys.setdefault(f"{SYS_PREFIX}filename", filename)
            raw_data_id = data_with_sys.get(f"{SYS_PREFIX}raw_data_id", i)
            data_json = json.dumps(data_with_sys, ensure_ascii=False)
        else:
            raw_data_id = get_distributed_unique_id()
            data_obj = {f"{USER_PREFIX}raw": data}
            if file_id:
                data_obj[f"{SYS_PREFIX}file_id"] = file_id
            if filename:
                data_obj[f"{SYS_PREFIX}filename"] = filename
            data_json = json.dumps(data_obj, ensure_ascii=False)
        records.append((
            pipeline_id,
            parent_pipeline_id,
            task_id,
            raw_data_id,
            filename,
            min_hashes,
            data_json,
            file_id
        ))
    client.execute(
        f'''
        INSERT INTO {DB_NAME}.{TABLE_NAME}
        (pipeline_id, parent_pipeline_id, task_id, raw_data_id, filename, min_hashes, data, file_id)
        VALUES
        ''',
        records
    )
