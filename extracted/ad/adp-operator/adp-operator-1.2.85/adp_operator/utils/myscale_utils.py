# pg/myscale 查询工具
import os
import time
from datetime import datetime

from psycopg2 import pool
import psycopg2
from contextlib import contextmanager

# 节点执行状态
NODE_STATUS_PENDING = "PENDING"
NODE_STATUS_RUNNING = "RUNNING"
NODE_STATUS_COMPLETED = "COMPLETED"
NODE_STATUS_FAILED = "FAILED"

# 数据库和表名称
DB_NAME = os.getenv("MYSCALE_DATABASE", "dataflow")
TABLE_NAME = os.getenv("MYSCALE_TABLE", "processing_data")

import logging
logger = logging.getLogger(__name__)
# 修改为 INFO 级别，以便在高并发时看到关键日志
logger.setLevel(logging.INFO)

@contextmanager
def pg_connection():
    """
    PostgreSQL连接的上下文管理器，确保连接一定会被释放。
    
    使用示例:
        with pg_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM table")
            result = cur.fetchall()
            cur.close()
    """
    from workflow.pg_utils import db_connection_with_retry
    with db_connection_with_retry() as (conn, cur):
        try:
            yield conn
            conn.commit()  # 自动提交
        except Exception as e:
            if conn:
                try:
                    conn.rollback()  # 出错回滚
                except:
                    pass
            raise


# 更新节点执行状态
def upsert_node_status(
    pipeline_id,
    task_id,
    status,
    cur_page_size=None,
    cur_page_num=None,
    cur_operator_name=None,
    error_message=None
):
    """
    更新或插入pipeline运行时状态。
    使用pg_connection上下文管理器确保连接正确管理。
    """
    try:
        with pg_connection() as conn:
            logger.info("++++++获取PostgreSQL数据库连接。")
            cur = conn.cursor()
            try:
                sql = """
INSERT INTO pipeline_runtime
    (pipeline_id, task_id, status, cur_page_size, cur_page_num, cur_operator_name, last_update_time, error_message)
VALUES
    (%s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (pipeline_id)
DO UPDATE SET
    task_id = EXCLUDED.task_id,
    status = EXCLUDED.status,
    cur_page_size = EXCLUDED.cur_page_size,
    cur_page_num = EXCLUDED.cur_page_num,
    cur_operator_name = EXCLUDED.cur_operator_name,
    last_update_time = EXCLUDED.last_update_time,
    error_message = EXCLUDED.error_message;
"""
                cur.execute(sql, (
                    pipeline_id, task_id, status, cur_page_size, cur_page_num, cur_operator_name,
                    datetime.now(), error_message
                ))
            finally:
                cur.close()
    except Exception as e:
        logger.error(f"Failed to upsert node status: {e}")
        raise

def delete_processing_data(pipeline_id, task_id):
    """清理之前的数据"""
    logger.info(f"清理之前的数据 (task_id={task_id}, pipeline_id={pipeline_id})")
    from adp_operator.operators.adp_myscale import ADPMyScale
    with ADPMyScale.get_client() as client:
        if isinstance(task_id, str) and '|' in task_id:
            task_ids = [int(tid.strip()) for tid in task_id.split('|')]

            placeholders = ','.join(['%(task_id_{})s'.format(i) for i in range(len(task_ids))])
            query = (
                f"DELETE FROM {DB_NAME}.{TABLE_NAME} "
                f"WHERE pipeline_id = %(pipeline_id)s AND task_id IN ({placeholders})"
            )
            query_params = {'pipeline_id': pipeline_id}
            client.execute(query, query_params)
            return True

# 查询processing_data表中指定pipeline_id和task_id的数据总数
def query_processing_data_count(pipeline_id, task_id):
    """
    查询processing_data表中指定pipeline_id和task_id的数据总数。
    Args:
        pipeline_id: 流水线ID
        task_id: 任务ID (支持单个整数或管道分隔的字符串，如 "3|4")
    Returns:
        int: 数据总数
    """
    query_start = time.time()
    logger.info(f"开始查询 MyScale: pipeline_id={pipeline_id}, task_id={task_id}")
    
    try:
        from adp_operator.operators.adp_myscale import ADPMyScale
        with ADPMyScale.get_client() as client:
            # 处理管道分隔的task_id（如 "3|4"）
            if isinstance(task_id, str) and '|' in task_id:
                # 分解管道分隔的task_id列表
                task_ids = [int(tid.strip()) for tid in task_id.split('|')]

                # 使用IN子句进行单次查询优化
                placeholders = ','.join(['%(task_id_{})s'.format(i) for i in range(len(task_ids))])
                query = (
                    f"SELECT count(*) FROM {DB_NAME}.{TABLE_NAME} "
                    f"WHERE pipeline_id = %(pipeline_id)s AND task_id IN ({placeholders})"
                )

                # 构建查询参数
                query_params = {'pipeline_id': pipeline_id}
                for i, tid in enumerate(task_ids):
                    query_params[f'task_id_{i}'] = tid

                result = client.execute(query, query_params)
                total_count = result[0][0] if result else 0

                query_time = time.time() - query_start
                logger.info(
                    f"查询完成: task_id ({task_id}) 的数据总数: {total_count}, "
                    f"耗时: {query_time:.2f}秒"
                )
                return total_count
            else:
                # 处理单个task_id
                if isinstance(task_id, str):
                    task_id = int(task_id)

                query = (
                    f"SELECT count(*) FROM {DB_NAME}.{TABLE_NAME} "
                    "WHERE pipeline_id = %(pipeline_id)s AND task_id = %(task_id)s"
                )
                result = client.execute(query, {'pipeline_id': pipeline_id, 'task_id': task_id})
                total_count = result[0][0] if result else 0
                
                query_time = time.time() - query_start
                logger.info(
                    f"查询完成: task_id={task_id} 的数据总数: {total_count}, "
                    f"耗时: {query_time:.2f}秒"
                )
                return total_count
    except Exception as e:
        query_time = time.time() - query_start
        logger.error(
            f"ClickHouse查询失败: {e}, pipeline_id={pipeline_id}, task_id={task_id}, "
            f"耗时: {query_time:.2f}秒"
        )
        raise


# =============================================================================
# parent_pipeline_runtime 表的辅助函数
# =============================================================================

def init_or_update_parent_pipeline_runtime(parent_pipeline_id: str, total_task_num: int):
    """
    初始化parent_pipeline_runtime记录
    仅在首次创建时设置total_task_num，后续不更新该字段
    
    Args:
        parent_pipeline_id: 父流水线ID
        total_task_num: 总任务数（从Kafka消息的total_tasks字段获取）
    """
    if not parent_pipeline_id:
        logger.warning("parent_pipeline_id为空，跳过parent_pipeline_runtime初始化")
        return
    
    if not total_task_num or total_task_num <= 0:
        logger.warning(f"total_task_num无效({total_task_num})，跳过parent_pipeline_runtime初始化")
        return
    
    try:
        with pg_connection() as conn:
            cur = conn.cursor()
            try:
                # 使用UPSERT语法：首次插入设置total_task_num，后续冲突只更新updated_at
                cur.execute("""
                    INSERT INTO parent_pipeline_runtime 
                        (parent_pipeline_id, total_task_num, updated_at)
                    VALUES 
                        (%s, %s, CURRENT_TIMESTAMP)
                    ON CONFLICT (parent_pipeline_id) 
                    DO UPDATE SET
                        updated_at = CURRENT_TIMESTAMP
                """, (parent_pipeline_id, total_task_num))
                
                logger.info(f"✅ parent_pipeline_runtime已初始化: parent_pipeline_id={parent_pipeline_id}, total_task_num={total_task_num}")
            finally:
                cur.close()
    except Exception as e:
        logger.error(f"Failed to init parent_pipeline_runtime: {e}")
        # 不抛出异常，避免影响主流程


def update_parent_pipeline_runtime_stats(parent_pipeline_id: str, run_task_num: int, failed_task_num: int):
    """
    更新parent_pipeline_runtime的统计信息
    由PipelineStatusUpdater定期调用
    
    注意: 此函数只更新run_task_num和failed_task_num，不更新total_task_num
         （total_task_num在首次插入时从Kafka消息设置，后续不修改）
    
    Args:
        parent_pipeline_id: 父流水线ID
        run_task_num: 成功的任务数 + 运行中的任务数 (COMPLETED + RUNNING)
        failed_task_num: 失败的任务数 (FAILED + CRASHED)
    """
    if not parent_pipeline_id:
        return
    
    try:
        with pg_connection() as conn:
            cur = conn.cursor()
            try:
                # 只更新run_task_num和failed_task_num，不更新total_task_num
                cur.execute("""
                    UPDATE parent_pipeline_runtime 
                    SET 
                        run_task_num = %s,
                        failed_task_num = %s,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE parent_pipeline_id = %s
                """, (run_task_num, failed_task_num, parent_pipeline_id))
                
                if cur.rowcount > 0:
                    logger.debug(
                        f"✅ parent_pipeline_runtime统计已更新: "
                        f"parent_pipeline_id={parent_pipeline_id}, "
                        f"run_task_num={run_task_num}, failed_task_num={failed_task_num}"
                    )
                else:
                    # 如果记录不存在，自动创建一条（防御性编程）
                    logger.warning(
                        f"⚠️ parent_pipeline_id={parent_pipeline_id} 记录不存在，自动创建（total_task_num将从子pipeline数量推算）"
                    )
                    # 推算total_task_num：查询该parent_pipeline_id下所有的子pipeline数量
                    cur.execute("""
                        SELECT COUNT(DISTINCT pipeline_id) 
                        FROM pipeline_runtime 
                        WHERE parent_pipeline_id = %s
                    """, (parent_pipeline_id,))
                    inferred_total_tasks = cur.fetchone()[0] or 0
                    
                    # 插入记录，使用推算的total_task_num
                    cur.execute("""
                        INSERT INTO parent_pipeline_runtime 
                            (parent_pipeline_id, run_task_num, failed_task_num, total_task_num, priority)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (parent_pipeline_id) DO UPDATE SET
                            run_task_num = EXCLUDED.run_task_num,
                            failed_task_num = EXCLUDED.failed_task_num,
                            updated_at = CURRENT_TIMESTAMP
                    """, (parent_pipeline_id, run_task_num, failed_task_num, inferred_total_tasks, 0.0))
                    
                    logger.info(
                        f"✅ 已自动创建parent_pipeline_runtime记录: "
                        f"parent_pipeline_id={parent_pipeline_id}, "
                        f"run_task_num={run_task_num}, failed_task_num={failed_task_num}, "
                        f"total_task_num={inferred_total_tasks}（从子pipeline数量推算）"
                    )
            finally:
                cur.close()
    except Exception as e:
        logger.error(f"Failed to update parent_pipeline_runtime stats: {e}")


def get_parent_pipeline_stats(parent_pipeline_id: str) -> dict:
    """
    查询parent_pipeline的统计信息
    
    Args:
        parent_pipeline_id: 父流水线ID
        
    Returns:
        包含统计信息的字典，如果不存在则返回None
    """
    if not parent_pipeline_id:
        return None
    
    try:
        with pg_connection() as conn:
            cur = conn.cursor()
            try:
                cur.execute("""
                    SELECT 
                        parent_pipeline_id,
                        run_task_num,
                        failed_task_num,
                        total_task_num,
                        priority,
                        created_at,
                        updated_at
                    FROM parent_pipeline_runtime
                    WHERE parent_pipeline_id = %s
                """, (parent_pipeline_id,))
                
                row = cur.fetchone()
                if row:
                    return {
                        "parent_pipeline_id": str(row[0]),
                        "run_task_num": row[1],
                        "failed_task_num": row[2],
                        "total_task_num": row[3],
                        "priority": row[4],
                        "created_at": row[5].isoformat() if row[5] else None,
                        "updated_at": row[6].isoformat() if row[6] else None
                    }
                return None
            finally:
                cur.close()
    except Exception as e:
        logger.error(f"Failed to get parent_pipeline stats: {e}")
        return None


def compute_parent_pipeline_stats_from_children(parent_pipeline_id: str) -> tuple:
    """
    从子pipeline统计计算parent_pipeline的run_task_num和failed_task_num
    
    注意: total_task_num不从这里统计（因为只能统计到已收到的任务），
         而是在首次插入时从Kafka消息的total_tasks字段设置
    
    Args:
        parent_pipeline_id: 父流水线ID
        
    Returns:
        (run_task_num, failed_task_num) 元组
        - run_task_num: 成功的任务数 + 运行中的任务数 (COMPLETED + RUNNING)
        - failed_task_num: 失败的任务数 (FAILED + CRASHED)
    """
    if not parent_pipeline_id:
        return (0, 0)
    
    try:
        with pg_connection() as conn:
            cur = conn.cursor()
            try:
                # 统计所有子pipeline的状态
                # run_task_num: COMPLETED + RUNNING
                # failed_task_num: FAILED + CRASHED
                cur.execute("""
                    SELECT 
                        COUNT(*) FILTER (WHERE status IN ('COMPLETED', 'RUNNING')) as run_task_num,
                        COUNT(*) FILTER (WHERE status IN ('FAILED', 'CRASHED')) as failed_task_num
                    FROM pipeline_runtime
                    WHERE parent_pipeline_id = %s
                """, (parent_pipeline_id,))
                
                row = cur.fetchone()
                if row:
                    run_task_num = row[0] or 0
                    failed_task_num = row[1] or 0
                    return (run_task_num, failed_task_num)
                return (0, 0)
            finally:
                cur.close()
    except Exception as e:
        logger.error(f"Failed to compute parent_pipeline stats: {e}")
        return (0, 0)
