import logging
import os
from adp_operator.core.my_scale_db_storeage import SuperMyScaleDBStorage
from adp_operator.core.operator_init_config import configure_operator_init
from adp_operator.core.constants import USER_PREFIX, DEFAULT_PAGE_SIZE, DEFAULT_PAGE_NUM


logger = logging.getLogger()


def update_storage_task_id(storage, pipeline_id, node_id):
    from adp_operator.cache_utils import get_node_input_output_task_ids
    task_ids = get_node_input_output_task_ids(pipeline_id, node_id)
    input_task_id_list = task_ids.get("input_task_id", [])
    output_task_id_list = task_ids.get("output_task_id", [])

    # 根据数组长度决定处理方式
    # 如果长度为1，取第0个元素；如果>1，转换为|分隔的字符串
    if len(input_task_id_list) == 0:
        # 注意：避免使用0，因为外部dataflow包的validate_required_params会将0判定为False
        input_task_id = int(getattr(storage, 'input_task_id', 1))
    elif len(input_task_id_list) == 1:
        input_task_id = input_task_id_list[0]
    else:
        # 多个input_task_id，转换为|分隔的字符串
        input_task_id = "|".join(str(tid) for tid in input_task_id_list)

    if len(output_task_id_list) == 0:
        output_task_id = int(getattr(storage, 'output_task_id', 2))
    elif len(output_task_id_list) == 1:
        output_task_id = output_task_id_list[0]
    else:
        # 多个output_task_id，转换为|分隔的字符串
        output_task_id = "|".join(str(tid) for tid in output_task_id_list)

    if input_task_id == 0:
        input_task_id = 1
    # 重新赋值input_task_id和output_task_id到storage对象
    storage.input_task_id = input_task_id
    storage.output_task_id = output_task_id
    return storage


def run_and_load_node_info(parent_pipeline_id, pipeline_id, node,
                           storage_config=None):
    run_config = node['config'].setdefault('run', {})
    init = node['config'].setdefault('init', {})
    configure_operator_init(init)

    # 对init字段中的input_qa_key字段加user:前缀（仅处理str或list[str]）
    # 目的：让算子在__init__中使用默认字段名（如 "QA_pairs"）时，也能与用户侧字段命名体系对齐
    init_config = node.get("config", {}).get("init", {})
    if isinstance(init_config, dict):
        # 精准匹配需要加前缀的字段
        if "input_qa_key" in init_config:
            v = init_config.get("input_qa_key")
            if isinstance(v, str):
                # 特殊处理：如果字符串包含|分隔符，分割成列表并分别加前缀
                if '|' in v:
                    parts = v.split('|')
                    init_config["input_qa_key"] = [
                        f"{USER_PREFIX}{part.strip()}" if part.strip() and not part.strip().startswith(
                            USER_PREFIX) else part.strip()
                        for part in parts
                    ]
                else:
                    if v and not v.startswith(USER_PREFIX):
                        init_config["input_qa_key"] = f"{USER_PREFIX}{v}"
            elif isinstance(v, list):
                # 对列表中的每个元素加前缀
                init_config["input_qa_key"] = [
                    f"{USER_PREFIX}{item}" if isinstance(item, str) and item and not item.startswith(
                        USER_PREFIX) else item
                    for item in v
                ]

    # Inject storage for all nodes
    storage_args = storage_config or {
        'pipeline_id': pipeline_id,
        'parent_pipeline_id': parent_pipeline_id,
        'input_task_id': 1,
        'output_task_id': 2,
        'page_size': DEFAULT_PAGE_SIZE,
        'page_num': DEFAULT_PAGE_NUM,
    }
    storage = SuperMyScaleDBStorage(
        db_config={"table": os.getenv("MYSCALE_TABLE", "processing_data")},
        **storage_args,
    )
    logger.debug("[数据库] 已创建任务存储 pipeline_id=%s", pipeline_id)
    node['config']['run']['storage'] = storage
    # 文件路径和 storage 不参与字段名前缀处理
    for k in list(run_config.keys()):
        if k in ('storage', 'input_paths'):
            continue
        v = run_config[k]
        if isinstance(v, str):
            # 特殊处理：如果字符串包含|分隔符，分割成列表并分别加前缀
            # 这样算子接收到的就是list[str]类型，符合算子签名
            if '|' in v:
                parts = v.split('|')
                run_config[k] = [
                    f"{USER_PREFIX}{part.strip()}" if not part.strip().startswith(USER_PREFIX) else part.strip()
                    for part in parts
                ]
            else:
                if not v.startswith(USER_PREFIX):
                    run_config[k] = f"{USER_PREFIX}{v}"
        elif isinstance(v, list):
            # 对列表中的每个元素加前缀
            run_config[k] = [
                f"{USER_PREFIX}{item}" if isinstance(item, str) and not item.startswith(
                    USER_PREFIX) else item
                for item in v
            ]
