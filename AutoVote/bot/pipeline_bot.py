"""流水线BOT（主BOT）"""

import time
from typing import Optional, Dict, Any
from datetime import datetime
from models.account import GameAccount
from models.account_status import AccountStatus
from managers.game_accounts_manager import GameAccountsManager
from bot.bot_context import BotContext
from bot.auto_login_bot import LoginModule
from bot.auto_region_bot import RegionSelectionModule


class PipelineBot:
    """流水线BOT（集成登录和选区服功能）"""

    def __init__(self,
                 accounts_manager: GameAccountsManager,
                 config_path: str = "config.json",
                 bot_id: int = 1):
        """
        初始化流水线BOT

        Args:
            accounts_manager: 账号管理器
            config_path: 配置文件路径
            bot_id: BOT ID
        """
        self.bot_id = bot_id

        # 创建或获取共享上下文
        self.context = BotContext(config_path)
        self.context.set_accounts_manager(accounts_manager)

        # 创建功能模块
        self.login_module = LoginModule(self.context)
        self.region_module = RegionSelectionModule(self.context)

        # BOT状态
        self.is_running = False
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None

        # 统计信息
        self.stats = {
            'total_processed': 0,
            'login_success': 0,
            'login_failed': 0,
            'region_success': 0,
            'region_failed': 0,
            'total_time': 0.0
        }

        print(f"流水线BOT-{bot_id} 初始化完成")

    def _process_account(self, account: GameAccount) -> bool:
        """
        处理单个账号

        Args:
            account: 要处理的账号

        Returns:
            是否成功处理
        """
        start_time = time.time()
        login_success = False
        region_success = False

        print(f"\n{'#'*60}")
        print(f"处理账号: {account.card_number[:8]}***")
        if account.region:
            print(f"目标区服: {account.region}")
        print(f"{'#'*60}")

        try:
            # 更新上下文当前账号
            self.context.current_account = account
            self.context.update_pipeline_status("logging_in", True)

            # 步骤1: 执行登录
            print("\n[步骤1] 执行登录...")
            login_success = self.login_module.execute_login(account)

            if not login_success:
                print("登录失败")
                self.stats['login_failed'] += 1
                return False

            self.stats['login_success'] += 1
            print("登录成功")

            # 等待登录完成
            print("\n[步骤2] 等待登录完成...")
            time.sleep(8)

            # 步骤3: 执行区服选择
            self.context.update_pipeline_status("selecting_region", True)

            if account.region:
                print(f"\n[步骤3] 执行区服选择...")
                region_success = self.region_module.execute_region_selection(account)

                if region_success:
                    self.stats['region_success'] += 1
                    print(f"区服选择成功: {account.region}")
                else:
                    self.stats['region_failed'] += 1
                    print(f"区服选择失败: {account.region}")
            else:
                print(f"\n[步骤3] 跳过区服选择（无区服信息）")
                region_success = True  # 没有区服信息，不视为失败

            # 步骤4: 完成处理
            print(f"\n[步骤4] 完成处理...")

            # 确定最终状态
            final_status = AccountStatus.COMPLETED if (login_success and region_success) else AccountStatus.LOGGED_IN

            # 释放账号
            if self.context.accounts_manager:
                self.context.accounts_manager.release_account(account, final_status)

            process_time = time.time() - start_time
            self.stats['total_time'] += process_time

            print(f"账号处理完成，耗时: {process_time:.1f}秒")
            print(f"登录: {'成功' if login_success else '失败'}")
            print(f"区服选择: {'成功' if region_success else '失败' if account.region else '跳过'}")
            print(f"{'#'*60}")

            return login_success and (region_success or not account.region)

        except Exception as e:
            print(f"处理账号时发生异常: {e}")
            import traceback
            traceback.print_exc()

            # 异常情况下释放账号
            if self.context.accounts_manager:
                self.context.accounts_manager.release_account(account, AccountStatus.UNLOGGED)

            self.stats['login_failed'] += 1
            return False

        finally:
            # 清理上下文
            self.context.current_account = None
            self.context.update_pipeline_status("idle", True)

    def _get_next_account(self) -> Optional[GameAccount]:
        """获取下一个要处理的账号"""
        if not self.context.accounts_manager:
            print("错误: 账号管理器未设置")
            return None

        return self.context.accounts_manager.get_next_account(timeout=30.0)

    def run(self, max_accounts: Optional[int] = None, timeout: float = 3600):
        """
        运行流水线BOT

        Args:
            max_accounts: 最大处理账号数
            timeout: 超时时间（秒）
        """
        print(f"\n{'='*60}")
        print(f"启动流水线BOT-{self.bot_id}")
        print(f"{'='*60}")

        if max_accounts:
            print(f"最大处理账号数: {max_accounts}")
        print(f"超时时间: {timeout}秒")
        print("请确保游戏窗口在前台...")
        time.sleep(3)

        self.is_running = True
        self.start_time = datetime.now()
        self.context.update_pipeline_status("running", True)

        processed_count = 0
        start_time = time.time()

        try:
            while self.is_running and (max_accounts is None or processed_count < max_accounts):
                # 检查超时
                if time.time() - start_time > timeout:
                    print(f"流水线BOT-{self.bot_id} 超时（{timeout}秒）")
                    break

                # 获取账号
                account = self._get_next_account()
                if not account:
                    print("没有可用账号，等待...")

                    # 检查是否还有活跃账号
                    if self.context.accounts_manager:
                        active_accounts = self.context.accounts_manager.get_active_accounts()
                        if not active_accounts:
                            print("所有账号处理完成或正在处理中")
                            break

                    time.sleep(5)
                    continue

                # 处理账号
                success = self._process_account(account)
                if success:
                    processed_count += 1
                    self.context.increment_processed_count()

                # 短暂休息
                time.sleep(2)

        except KeyboardInterrupt:
            print(f"\n流水线BOT-{self.bot_id} 被用户中断")

        except Exception as e:
            print(f"\n流水线BOT-{self.bot_id} 发生异常: {e}")
            import traceback
            traceback.print_exc()

        finally:
            self.is_running = False
            self.end_time = datetime.now()
            self.context.update_pipeline_status("stopped", False)

            # 打印统计信息
            self._print_statistics()

            print(f"\n{'='*60}")
            print(f"流水线BOT-{self.bot_id} 完成")
            print(f"{'='*60}")

    def _print_statistics(self):
        """打印统计信息"""
        print(f"\n{'='*60}")
        print(f"流水线BOT-{self.bot_id} 统计信息:")
        print(f"{'='*60}")
        print(f"总处理账号数: {self.stats['total_processed']}")
        print(f"登录成功: {self.stats['login_success']}")
        print(f"登录失败: {self.stats['login_failed']}")
        print(f"选区服成功: {self.stats['region_success']}")
        print(f"选区服失败: {self.stats['region_failed']}")

        if self.stats['total_processed'] > 0:
            success_rate = (self.stats['login_success'] / self.stats['total_processed']) * 100
            avg_time = self.stats['total_time'] / self.stats['total_processed']
            print(f"成功率: {success_rate:.1f}%")
            print(f"平均耗时: {avg_time:.1f}秒")

        if self.start_time and self.end_time:
            total_duration = (self.end_time - self.start_time).total_seconds()
            print(f"总运行时间: {total_duration:.1f}秒")

        print(f"{'='*60}")

    def stop(self):
        """停止流水线BOT"""
        print(f"停止流水线BOT-{self.bot_id}")
        self.is_running = False
        self.context.update_pipeline_status("stopped", False)