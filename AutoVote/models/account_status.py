"""账号状态枚举"""

from enum import Enum, auto
from typing import Set


class AccountStatus(Enum):
    """账号状态枚举"""

    UNLOGGED = auto()  # 未登录
    LOGGING_IN = auto()  # 登录中
    LOGGED_IN = auto()  # 已登录
    LOGGING_OUT = auto()  # 登出中
    LOGGED_OUT = auto()  # 已登出
    COMPLETED = auto()  # 已完成

    @classmethod
    def get_active_statuses(cls) -> Set['AccountStatus']:
        """获取活跃状态（这些状态的账号不能被其他BOT读取）"""
        return {cls.LOGGING_IN, cls.LOGGED_IN, cls.LOGGING_OUT}

    @classmethod
    def get_available_statuses(cls) -> Set['AccountStatus']:
        """获取可用状态（这些状态的账号可以被BOT读取）"""
        return {cls.UNLOGGED}

    @classmethod
    def get_completed_statuses(cls) -> Set['AccountStatus']:
        """获取已完成状态"""
        return {cls.COMPLETED, cls.LOGGED_OUT}