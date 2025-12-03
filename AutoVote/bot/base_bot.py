"""BOT基类（简化版）"""

from typing import Optional
from models.account import GameAccount
from models.account_status import AccountStatus
from bot.bot_context import BotContext


class BaseBot:
    """BOT基类 - 主要负责账号管理"""

    def __init__(self, context: BotContext):
        """
        初始化BOT基类

        Args:
            context: BOT共享上下文
        """
        self.context = context

        # 当前处理的账号
        self.current_account: Optional[GameAccount] = None

        print(f"BOT基类初始化完成")

    def get_account(self, timeout: float = 30.0) -> Optional[GameAccount]:
        """
        从账号管理器获取一个账号

        Args:
            timeout: 超时时间（秒）

        Returns:
            获取到的账号，如果超时则返回None
        """
        if not self.context.accounts_manager:
            print("错误: 账号管理器未设置")
            return None

        try:
            account = self.context.accounts_manager.get_next_account(timeout)
            if account:
                self.current_account = account
                self.context.current_account = account  # 更新上下文
                print(f"获取到账号: {account.card_number[:8]}***")
            else:
                print(f"获取账号超时 ({timeout}秒)")

            return account

        except Exception as e:
            print(f"获取账号时出错: {e}")
            return None

    def release_account(self, status: AccountStatus = AccountStatus.LOGGED_OUT) -> bool:
        """
        释放当前账号

        Args:
            status: 账号的新状态

        Returns:
            是否成功释放
        """
        if not self.current_account:
            print("没有当前账号可以释放")
            return False

        if not self.context.accounts_manager:
            print("错误: 账号管理器未设置")
            return False

        success = self.context.accounts_manager.release_account(self.current_account, status)
        if success:
            print(f"释放账号: {self.current_account.card_number[:8]}*** [{status.name}]")
            self.current_account = None
            self.context.current_account = None  # 清除上下文

        return success

    def update_account_status(self, status: AccountStatus) -> bool:
        """
        更新当前账号状态

        Args:
            status: 新的状态

        Returns:
            是否成功更新
        """
        if not self.current_account:
            print("没有当前账号可以更新")
            return False

        if not self.context.accounts_manager:
            print("错误: 账号管理器未设置")
            return False

        success = self.context.accounts_manager.update_account_status(self.current_account, status)
        if success:
            print(f"更新账号状态: {self.current_account.card_number[:8]}*** [{status.name}]")

        return success

    def run(self):
        """运行BOT（子类必须实现）"""
        raise NotImplementedError("子类必须实现run方法")