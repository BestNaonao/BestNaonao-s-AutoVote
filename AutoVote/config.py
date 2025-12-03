"""配置管理"""

import json
import os
from typing import Dict


def load_config(config_path: str = "config.json") -> Dict:
    """加载配置文件"""
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        print(f"成功加载配置文件: {config_path}")
        return config
    except FileNotFoundError:
        print(f"配置文件 {config_path} 不存在，使用默认配置")
        return get_default_config()
    except json.JSONDecodeError:
        print(f"配置文件 {config_path} 格式错误，使用默认配置")
        return get_default_config()


def get_default_config() -> Dict:
    """获取默认配置"""
    return {
        "setting_button_pos": [1800, 50],  # 右上角设置按钮坐标
        "min_interval": 0.5,  # 操作最小间隔(秒)
        "account_input_offset": 50,  # 账号密码输入框向上偏移
        "max_retries": 10,  # 最大重试次数
        "login_button_search_region": "bottom",  # "bottom": 仅下半区, "full": 全屏
        "input_method": "keyboard"  # "keyboard": 键盘输入, "clipboard": 剪贴板, "both": 两者都尝试
    }


def create_default_config_file(config_path: str = "config.json"):
    """创建默认配置文件"""
    if not os.path.exists(config_path):
        print(f"创建默认配置文件: {config_path}")
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(get_default_config(), f, ensure_ascii=False, indent=4)