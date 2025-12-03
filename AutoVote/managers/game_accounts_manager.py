"""游戏账号管理器"""

import threading
import time
import json
import os
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from queue import Queue, Empty
import heapq

from models.account import GameAccount
from models.account_status import AccountStatus
from parsers import AccountParser, AutoDetectParser


class GameAccountsManager:
    """游戏账号管理器（支持并发控制）"""

    def __init__(self, parser: Optional[AccountParser] = None):
        """
        初始化游戏账号管理器

        Args:
            parser: 账号文件解析器，如果为None则使用自动检测解析器
        """
        # 账号存储
        self._accounts: List[GameAccount] = []  # 所有账号
        self._available_accounts: List[GameAccount] = []  # 可用账号（未登录）
        self._active_accounts: List[GameAccount] = []  # 活跃账号（登录中/已登录）
        self._completed_accounts: List[GameAccount] = []  # 已完成账号

        # 并发控制
        self._lock = threading.RLock()  # 可重入锁
        self._condition = threading.Condition(self._lock)  # 条件变量
        self._account_queue = Queue()  # 账号队列（用于顺序获取）

        # 解析器
        self.parser = parser or AutoDetectParser()

        # 统计信息
        self._total_loaded = 0
        self._stats = {
            'total_accounts': 0,
            'available_accounts': 0,
            'active_accounts': 0,
            'completed_accounts': 0,
            'total_logins': 0,
            'total_login_time': 0.0,
            'last_updated': datetime.now().isoformat()
        }

        print(f"游戏账号管理器初始化完成，使用解析器: {self.parser.get_description()}")

    def load_accounts(self, file_paths: List[str]) -> int:
        """
        从多个文件加载账号

        Args:
            file_paths: 文件路径列表

        Returns:
            加载的账号数量
        """
        with self._lock:
            total_loaded = 0

            for file_path in file_paths:
                if not os.path.exists(file_path):
                    print(f"警告: 文件不存在: {file_path}")
                    continue

                print(f"正在加载账号文件: {file_path}")
                accounts = self.parser.parse(file_path)

                # 设置账号来源信息
                for i, account in enumerate(accounts):
                    account.source_file = file_path
                    account.line_number = i + 1

                self._accounts.extend(accounts)
                total_loaded += len(accounts)

                print(f"从 {file_path} 加载了 {len(accounts)} 个账号")

            # 初始化可用账号列表
            self._available_accounts = [acc for acc in self._accounts if acc.status == AccountStatus.UNLOGGED]

            # 初始化账号队列（按顺序添加）
            for account in self._available_accounts:
                self._account_queue.put(account)

            # 更新统计信息
            self._update_stats()

            print(f"账号加载完成: 共加载 {total_loaded} 个账号")
            print(f"可用账号: {len(self._available_accounts)} 个")

            return total_loaded

    def get_next_account(self, timeout: float = 10.0) -> Optional[GameAccount]:
        """
        获取下一个可用账号（阻塞直到有可用账号或超时）

        Args:
            timeout: 超时时间（秒）

        Returns:
            可用账号，如果超时则返回None
        """
        with self._condition:
            # 检查是否有可用账号
            if not self._available_accounts:
                # 等待直到有可用账号或超时
                print("没有可用账号，等待中...")
                self._condition.wait(timeout=timeout)

                if not self._available_accounts:
                    print(f"等待超时 ({timeout}秒)，没有可用账号")
                    return None

            try:
                # 从队列中获取账号
                account = self._account_queue.get(timeout=0.5)

                # 更新账号状态
                old_status, new_status = account.update_status(AccountStatus.LOGGING_IN)

                # 从可用列表移除，添加到活跃列表
                if account in self._available_accounts:
                    self._available_accounts.remove(account)
                self._active_accounts.append(account)

                # 更新统计信息
                self._update_stats()

                print(f"获取账号: {account.card_number}*** [{old_status.name} -> {new_status.name}]")
                print(f"剩余可用账号: {len(self._available_accounts)} 个")

                return account

            except Empty:
                print("账号队列为空")
                return None

    def release_account(self, account: GameAccount, new_status: AccountStatus = AccountStatus.LOGGED_OUT):
        """
        释放账号（更新状态并重新入队或移动到完成列表）

        Args:
            account: 要释放的账号
            new_status: 新的状态

        Returns:
            是否成功释放
        """
        with self._lock:
            if account not in self._accounts:
                print(f"错误: 账号不存在: {account.card_number[:8]}***")
                return False

            # 更新状态
            old_status, updated_status = account.update_status(new_status)

            # 从活跃列表移除
            if account in self._active_accounts:
                self._active_accounts.remove(account)

            # 根据新状态处理账号
            if new_status in AccountStatus.get_available_statuses():
                # 重新变为可用，重新入队
                self._available_accounts.append(account)
                self._account_queue.put(account)
                print(f"账号重新入队: {account.card_number[:8]}*** [{old_status.name} -> {updated_status.name}]")

            elif new_status in AccountStatus.get_completed_statuses():
                # 移动到完成列表
                self._completed_accounts.append(account)
                print(f"账号完成: {account.card_number[:8]}*** [{old_status.name} -> {updated_status.name}]")

            # 更新统计信息并通知等待的线程
            self._update_stats()

            with self._condition:
                self._condition.notify_all()

            return True

    def update_account_status(self, account: GameAccount, new_status: AccountStatus) -> bool:
        """
        更新账号状态

        Args:
            account: 要更新的账号
            new_status: 新的状态

        Returns:
            是否成功更新
        """
        with self._lock:
            if account not in self._accounts:
                print(f"错误: 账号不存在: {account.card_number[:8]}***")
                return False

            old_status, updated_status = account.update_status(new_status)
            print(f"更新账号状态: {account.card_number[:8]}*** [{old_status.name} -> {updated_status.name}]")

            # 根据新状态重新分类
            self._reclassify_account(account)

            # 更新统计信息
            self._update_stats()

            return True

    def _reclassify_account(self, account: GameAccount):
        """根据状态重新分类账号"""
        # 从所有列表中移除
        if account in self._available_accounts:
            self._available_accounts.remove(account)
        if account in self._active_accounts:
            self._active_accounts.remove(account)
        if account in self._completed_accounts:
            self._completed_accounts.remove(account)

        # 根据新状态添加到相应列表
        if account.status in AccountStatus.get_available_statuses():
            self._available_accounts.append(account)
            # 如果变为可用，重新入队
            self._account_queue.put(account)

        elif account.status in AccountStatus.get_active_statuses():
            self._active_accounts.append(account)

        elif account.status in AccountStatus.get_completed_statuses():
            self._completed_accounts.append(account)

    def get_account_by_card(self, card_number: str) -> Optional[GameAccount]:
        """根据卡号获取账号"""
        with self._lock:
            for account in self._accounts:
                if account.card_number == card_number:
                    return account
            return None

    def get_available_accounts(self) -> List[GameAccount]:
        """获取所有可用账号（副本）"""
        with self._lock:
            return self._available_accounts.copy()

    def get_active_accounts(self) -> List[GameAccount]:
        """获取所有活跃账号（副本）"""
        with self._lock:
            return self._active_accounts.copy()

    def get_completed_accounts(self) -> List[GameAccount]:
        """获取所有已完成账号（副本）"""
        with self._lock:
            return self._completed_accounts.copy()

    def get_all_accounts(self) -> List[GameAccount]:
        """获取所有账号（副本）"""
        with self._lock:
            return self._accounts.copy()

    def _update_stats(self):
        """更新统计信息"""
        self._stats = {
            'total_accounts': len(self._accounts),
            'available_accounts': len(self._available_accounts),
            'active_accounts': len(self._active_accounts),
            'completed_accounts': len(self._completed_accounts),
            'total_logins': sum(acc.login_attempts for acc in self._accounts),
            'total_login_time': sum(acc.total_login_time for acc in self._accounts),
            'last_updated': datetime.now().isoformat()
        }

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        with self._lock:
            return self._stats.copy()

    def print_stats(self):
        """打印统计信息"""
        stats = self.get_stats()
        print("\n" + "=" * 50)
        print("账号管理器统计信息:")
        print("=" * 50)
        print(f"总账号数: {stats['total_accounts']}")
        print(f"可用账号: {stats['available_accounts']}")
        print(f"活跃账号: {stats['active_accounts']}")
        print(f"已完成账号: {stats['completed_accounts']}")
        print(f"总登录次数: {stats['total_logins']}")
        print(f"总登录时长: {stats['total_login_time']:.1f}秒")
        print(f"最后更新: {stats['last_updated']}")
        print("=" * 50)

    def save_state(self, file_path: str):
        """保存状态到文件"""
        with self._lock:
            state = {
                'accounts': [acc.to_dict() for acc in self._accounts],
                'stats': self._stats,
                'saved_at': datetime.now().isoformat()
            }

            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)

            print(f"状态已保存到: {file_path}")

    def load_state(self, file_path: str) -> bool:
        """从文件加载状态"""
        if not os.path.exists(file_path):
            print(f"状态文件不存在: {file_path}")
            return False

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                state = json.load(f)

            with self._lock:
                # 清空当前状态
                self._accounts.clear()
                self._available_accounts.clear()
                self._active_accounts.clear()
                self._completed_accounts.clear()

                # 清空队列
                while not self._account_queue.empty():
                    try:
                        self._account_queue.get_nowait()
                    except Empty:
                        break

                # 加载账号
                for acc_data in state['accounts']:
                    account = GameAccount(
                        card_number=acc_data['card_number'],
                        password=acc_data['password'],
                        region=acc_data.get('region'),
                        source_file=acc_data.get('source_file'),
                        line_number=acc_data.get('line_number'),
                        metadata=acc_data.get('metadata', {}),
                    )

                    # 恢复状态
                    account.status = AccountStatus[acc_data['status']]
                    account.login_attempts = acc_data.get('login_attempts', 0)
                    account.total_login_time = acc_data.get('total_login_time', 0.0)

                    # 恢复时间戳
                    if acc_data.get('last_login_time'):
                        account.last_login_time = datetime.fromisoformat(acc_data['last_login_time'])
                    if acc_data.get('last_logout_time'):
                        account.last_logout_time = datetime.fromisoformat(acc_data['last_logout_time'])

                    self._accounts.append(account)

                # 重新分类账号
                for account in self._accounts:
                    self._reclassify_account(account)

                # 恢复统计信息
                self._stats = state.get('stats', self._stats)

                print(f"状态已从 {file_path} 加载")
                print(f"恢复了 {len(self._accounts)} 个账号")

                return True

        except Exception as e:
            print(f"加载状态失败: {e}")
            return False

    def reset_account_status(self, status_filter: Optional[AccountStatus] = None):
        """
        重置账号状态

        Args:
            status_filter: 只重置指定状态的账号，如果为None则重置所有
        """
        with self._lock:
            reset_count = 0

            for account in self._accounts:
                if status_filter is None or account.status == status_filter:
                    old_status, new_status = account.update_status(AccountStatus.UNLOGGED)
                    reset_count += 1
                    print(f"重置账号状态: {account.card_number[:8]}*** [{old_status.name} -> {new_status.name}]")

            # 重新分类所有账号
            self._available_accounts.clear()
            self._active_accounts.clear()
            self._completed_accounts.clear()

            for account in self._accounts:
                self._reclassify_account(account)

            # 清空并重新填充队列
            while not self._account_queue.empty():
                try:
                    self._account_queue.get_nowait()
                except Empty:
                    break

            for account in self._available_accounts:
                self._account_queue.put(account)

            # 更新统计信息
            self._update_stats()

            print(f"重置了 {reset_count} 个账号的状态")

    def wait_for_completion(self, timeout: Optional[float] = None,
                            check_interval: float = 5.0) -> bool:
        """
        等待所有账号完成

        Args:
            timeout: 超时时间（秒），None表示无限等待
            check_interval: 检查间隔（秒）

        Returns:
            是否所有账号都已完成
        """
        start_time = time.time()

        while True:
            with self._lock:
                # 检查是否所有账号都已完成
                if len(self._available_accounts) == 0 and len(self._active_accounts) == 0:
                    print("所有账号都已完成！")
                    return True

            # 检查超时
            if timeout is not None and (time.time() - start_time) > timeout:
                print(f"等待超时 ({timeout}秒)")
                return False

            # 打印当前状态
            stats = self.get_stats()
            print(
                f"等待中... 可用: {stats['available_accounts']}, 活跃: {stats['active_accounts']}, 已完成: {stats['completed_accounts']}")

            # 等待一段时间
            time.sleep(check_interval)