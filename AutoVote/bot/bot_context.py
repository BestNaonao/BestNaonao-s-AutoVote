"""BOT共享上下文"""

import pyautogui
from typing import Dict, Any, Optional, Tuple
from paddleocr import PaddleOCR
from models.account import GameAccount
from managers.game_accounts_manager import GameAccountsManager
import config as config_module


class BotContext:
    """BOT共享上下文，管理所有共享资源"""

    _instance = None

    def __new__(cls, *args, **kwargs):
        """单例模式，确保全局只有一个上下文实例"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, config_path: str = "config.json"):
        """
        初始化BOT上下文

        Args:
            config_path: 配置文件路径
        """
        # 避免重复初始化
        if hasattr(self, '_initialized'):
            return

        # 加载配置（只加载一次）
        self.config = config_module.load_config(config_path)

        # 初始化OCR（全局唯一，非常耗时）
        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang='ch',
            use_gpu=False,
            show_log=False  # 减少日志输出
        )

        # 设置pyautogui安全参数
        pyautogui.FAILSAFE = True
        pyautogui.PAUSE = 0.1

        # 按钮位置共享缓存
        self.button_cache: Dict[str, Tuple[int, int]] = {}

        # 屏幕尺寸
        self.screen_width, self.screen_height = pyautogui.size()

        # 账号管理器（外部设置）
        self.accounts_manager: Optional[GameAccountsManager] = None

        # 当前处理的账号（流水线BOT使用）
        self.current_account: Optional[GameAccount] = None

        # 流水线状态
        self.pipeline_status = {
            'is_running': False,
            'current_stage': 'idle',  # idle, logging_in, selecting_region
            'processed_count': 0
        }

        self._initialized = True

        print("BOT上下文初始化完成")
        print(f"屏幕尺寸: {self.screen_width}x{self.screen_height}")
        print(f"OCR实例已创建")

    def set_accounts_manager(self, accounts_manager: GameAccountsManager):
        """设置账号管理器"""
        self.accounts_manager = accounts_manager
        print("账号管理器已设置到BOT上下文")

    def get_cached_button(self, button_text: str) -> Optional[Tuple[int, int]]:
        """获取缓存的按钮位置"""
        return self.button_cache.get(button_text)

    def cache_button(self, button_text: str, position: Tuple[int, int]):
        """缓存按钮位置"""
        self.button_cache[button_text] = position

    def clear_button_cache(self):
        """清除按钮缓存"""
        self.button_cache.clear()
        print("按钮缓存已清除")

    def update_pipeline_status(self, stage: str, is_running: Optional[bool] = None):
        """更新流水线状态"""
        if is_running is not None:
            self.pipeline_status['is_running'] = is_running
        self.pipeline_status['current_stage'] = stage

    def increment_processed_count(self):
        """增加已处理账号计数"""
        self.pipeline_status['processed_count'] += 1

    def get_pipeline_stats(self) -> Dict[str, Any]:
        """获取流水线统计信息"""
        return self.pipeline_status.copy()