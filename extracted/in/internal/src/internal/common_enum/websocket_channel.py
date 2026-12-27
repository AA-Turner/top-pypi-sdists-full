from enum import Enum


class WebsocketChannelEnum(str, Enum):
    OVER_ALL = "over_all"  # 儀表板
    RECEPTION_CENTER = "reception_center"  # 接待中心
    CAR_MOVEMENT = "car_movement"  # 車輛動態
    USER_BELL_NOTIFICATION = "user_bell_notification"  # 個人小鈴噹
    DAILY_DELIVERY_SUMMARY = "daily_delivery_summary"  # 當日交車統計
    DAILY_OVERDUE_SUMMARY = "daily_overdue_summary"  # 當日超時報表
    WALK_IN_CAR_ORDER = "walk_in_car_order"  # 自來車預開單
    CAR_TRANSFER_CONFIG = "car_transfer_config"  # 取送車量能設置
    BOOKING = "booking"  # 預約
    CUSTOMER_STATUS = "customer_status"  # 來賓動態
    TITLE = "title"  # 稱謂
    CANCEL_REASON = "cancel_reason"  # 取消原因
    CATEGORY = "category"  # 種類
    APPOINTMENT_SOURCE = "appointment_source"  # 預約來源
    INDUSTRY = "industry"  # 產業
    INCOME = "income"  # 收入
    MARRIAGE = "marriage"  # 緍姻
    INTEREST = "interest"  # 興趣
    MUSIC = "music"  # 音樂
    WARRANTY_FINAL_CHECK = "warranty_final_check"  # 保固終檢
    NEW_CAR_CHECK = "new_car_check"  # 新車檢查
    SP = "sp"  # SP
    WARRANTY_RECALL_CHECK = "warranty_recall_check"  # 保固召回
    AP = "ap"  # AP
