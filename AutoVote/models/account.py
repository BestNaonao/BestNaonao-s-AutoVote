"""账号数据模型"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime
from models.account_status import AccountStatus


@dataclass
class GameAccount:
    """游戏账号类"""

    # 基础信息
    card_number: str
    password: str
    region: Optional[str] = None  # 区服

    # 元数据
    source_file: Optional[str] = None  # 来源文件
    line_number: Optional[int] = None  # 行号
    metadata: Dict[str, Any] = field(default_factory=dict)  # 其他元数据

    # 状态信息
    status: AccountStatus = AccountStatus.UNLOGGED
    last_updated: datetime = field(default_factory=datetime.now)
    login_attempts: int = 0
    last_login_time: Optional[datetime] = None
    last_logout_time: Optional[datetime] = None

    # 性能统计
    total_login_time: float = 0.0  # 总登录时长（秒）

    def __repr__(self):
        region_info = f", region={self.region}" if self.region else ""
        status_info = f", status={self.status.name}"
        return f"GameAccount(card={self.card_number[:8]}***{region_info}{status_info})"

    def update_status(self, new_status: AccountStatus):
        """更新账号状态"""
        old_status = self.status
        self.status = new_status
        self.last_updated = datetime.now()

        if new_status == AccountStatus.LOGGED_IN:
            self.last_login_time = datetime.now()
            self.login_attempts += 1
        elif new_status in {AccountStatus.LOGGED_OUT, AccountStatus.COMPLETED}:
            self.last_logout_time = datetime.now()
            if self.last_login_time:
                self.total_login_time += (self.last_logout_time - self.last_login_time).total_seconds()

        return old_status, new_status

    def is_available(self) -> bool:
        """检查账号是否可用（可被BOT读取）"""
        return self.status in AccountStatus.get_available_statuses()

    def is_active(self) -> bool:
        """检查账号是否活跃（正在被操作）"""
        return self.status in AccountStatus.get_active_statuses()

    def is_completed(self) -> bool:
        """检查账号是否已完成"""
        return self.status in AccountStatus.get_completed_statuses()

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'card_number': self.card_number,
            'password': self.password,
            'region': self.region,
            'status': self.status.name,
            'login_attempts': self.login_attempts,
            'last_login_time': self.last_login_time.isoformat() if self.last_login_time else None,
            'total_login_time': self.total_login_time,
            'source_file': self.source_file,
            'line_number': self.line_number,
            'metadata': self.metadata
        }