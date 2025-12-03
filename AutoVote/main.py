"""主程序入口"""

import os
import json
import threading
import time
from typing import List, Optional

from managers.game_accounts_manager import GameAccountsManager
from bot import PipelineBot
from parsers import ChiChengAccountParser, AutoDetectParser
import config


def create_example_files():
    """创建示例文件"""

    # 创建配置文件
    config.create_default_config_file()

    # 创建赤城格式示例文件
    chicheng_file = "chicheng_accounts.txt"
    if not os.path.exists(chicheng_file):
        print("创建赤城格式示例账号文件...")
        content = """• 赤城账号

• 1.账号：bili_44980584066  密码：qq123456  大区：夏威夷    黑暗红茶

• 2.账号：bili_33626052430 密码：qq123456    大区：夏威夷  黑暗白茶

• 3.账号：bili_90445068540  密码：qq123456  大区：夏威夷   zelfkjc

• 4.账号：bili_14836848215  密码：qq123456  大区：夏威夷   wadljyy

• 5.账号：bili_99999999999  密码：test123   大区：北海道   测试账号"""

        with open(chicheng_file, 'w', encoding='utf-8') as f:
            f.write(content)

    # 创建其他格式示例文件
    accounts_files = {
        "accounts.txt": """卡号：abcdefg
密码：123456789
卡号：hijklmn
密码：987654321""",

        "bili_accounts.txt": """账号bili_123456789011----qq123456----夏威夷----区----1500红钻----578----LV.33级
账号bili_987654321098----abc123456----北京----区----3000红钻----123----LV.45级""",

        "single_line_accounts.txt": """user001:pass001
user002:pass002
user003:pass003"""
    }

    for filename, content in accounts_files.items():
        if not os.path.exists(filename):
            print(f"创建示例账号文件: {filename}")
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(content)

    print("示例文件创建完成！")


def run_pipeline_bot_demo():
    """流水线BOT演示"""
    print("\n=== 流水线BOT演示 ===")

    # 创建账号管理器
    accounts_manager = GameAccountsManager()

    # 加载账号文件
    file_paths = [
        "chicheng_accounts.txt",
        "bili_accounts.txt"
    ]

    # 检查文件是否存在
    existing_files = [fp for fp in file_paths if os.path.exists(fp)]
    if not existing_files:
        print("没有找到账号文件，请先创建示例文件")
        return

    accounts_manager.load_accounts(existing_files)
    accounts_manager.print_stats()

    # 创建流水线BOT
    pipeline_bot = PipelineBot(accounts_manager, bot_id=1)

    # 设置最大处理账号数（测试用）
    max_accounts = 3  # 只处理3个账号用于演示

    print(f"\n流水线BOT将处理最多 {max_accounts} 个账号")
    print("请确保游戏窗口在前台...")
    time.sleep(3)

    try:
        # 运行流水线BOT
        pipeline_bot.run(max_accounts=max_accounts, timeout=300)

    except KeyboardInterrupt:
        print("\n用户中断程序")
    except Exception as e:
        print(f"程序运行出错: {e}")
        import traceback
        traceback.print_exc()

    # 打印最终统计
    print("\n最终账号管理器统计:")
    accounts_manager.print_stats()


def run_multi_pipeline_demo():
    """多流水线BOT演示（模拟多线程）"""
    print("\n=== 多流水线BOT演示 ===")

    # 创建账号管理器
    accounts_manager = GameAccountsManager()

    # 加载账号文件
    file_paths = [
        "chicheng_accounts.txt",
        "bili_accounts.txt"
    ]

    # 检查文件是否存在
    existing_files = [fp for fp in file_paths if os.path.exists(fp)]
    if not existing_files:
        print("没有找到账号文件，请先创建示例文件")
        return

    accounts_manager.load_accounts(existing_files)
    accounts_manager.print_stats()

    # 创建多个流水线BOT
    pipeline_bots = []
    for i in range(2):  # 创建2个流水线BOT
        bot = PipelineBot(accounts_manager, bot_id=i+1)
        pipeline_bots.append(bot)

    print(f"创建了 {len(pipeline_bots)} 个流水线BOT")

    # 在实际多线程环境中，这里应该启动多个线程
    # 这里为了演示，我们顺序执行
    try:
        for i, bot in enumerate(pipeline_bots):
            print(f"\n启动流水线BOT-{i+1}...")

            # 在实际多线程中，这里应该是：
            # thread = threading.Thread(target=bot.run, kwargs={'max_accounts': 2})
            # thread.start()
            # threads.append(thread)

            # 这里我们顺序执行以演示
            bot.run(max_accounts=2, timeout=180)

            # 等待一下，模拟并发间隔
            time.sleep(2)

        # 等待所有账号完成
        print("\n等待所有账号完成...")
        accounts_manager.wait_for_completion(timeout=300)

    except KeyboardInterrupt:
        print("\n用户中断程序")
    except Exception as e:
        print(f"程序运行出错: {e}")
        import traceback
        traceback.print_exc()

    # 打印最终统计
    print("\n最终账号管理器统计:")
    accounts_manager.print_stats()


def main():
    """主函数"""

    print("=== 游戏账号管理系统（流水线BOT版） ===")
    print("功能说明:")
    print("1. 流水线BOT：在一个线程内顺序执行登录和选区服")
    print("2. 共享资源：登录BOT和选区服BOT共享OCR对象和账号信息")
    print("3. 状态管理：完整的账号状态流转控制")
    print("4. 统计信息：详细的处理统计和性能指标")
    print("5. 支持多BOT：可扩展为多线程并发")

    # 创建示例文件
    create_example_files()

    # 运行选项
    print("\n=== 运行选项 ===")
    print("1. 单流水线BOT演示")
    print("2. 多流水线BOT演示（模拟并发）")
    print("3. 退出")

    choice = input("\n请选择 (1-3): ").strip()

    if choice == "1":
        run_pipeline_bot_demo()
    elif choice == "2":
        run_multi_pipeline_demo()
    elif choice == "3":
        print("退出程序")
        return
    else:
        print("无效选择，使用默认选项运行")
        run_pipeline_bot_demo()

    print("\n=== 程序执行结束 ===")


if __name__ == "__main__":
    main()