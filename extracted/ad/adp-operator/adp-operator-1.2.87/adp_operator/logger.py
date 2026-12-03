import os
import logging

# ---------- 1) 自定义 SUCCESS 等级 ----------
SUCCESS_LEVEL_NUM = 25
logging.addLevelName(SUCCESS_LEVEL_NUM, "SUCCESS")

def success(self, message, *args, **kwargs):
    if self.isEnabledFor(SUCCESS_LEVEL_NUM):
        self._log(SUCCESS_LEVEL_NUM, message, args, **kwargs)

logging.Logger.success = success

# ---------- 2) 获取项目 logger ----------
def get_logger(level: str = None) -> logging.Logger:
    """返回 DataFlow logger，输出配置统一沿用进程 root logger。"""
    if level is None:
        level = os.getenv("DF_LOGGING_LEVEL", "INFO")

    logger = logging.getLogger("DataFlow")
    logger.setLevel(level)
    logger.propagate = True
    return logger
