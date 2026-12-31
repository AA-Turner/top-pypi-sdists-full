from enum import Enum


class LineConfigTypeEnum(str, Enum):
    AUTH = "auth"  # 員工 LINE 登入驗證用
    MESSAGE = "message"  # 訊息推播用
