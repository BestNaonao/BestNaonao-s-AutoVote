"""自动选区服功能模块"""

import time
import pyautogui
from typing import Optional, Tuple
from bot.bot_context import BotContext
from bot.bot_utils import take_screenshot, find_text_positions, click_button_by_text


class RegionSelectionModule:
    """区服选择功能模块"""

    def __init__(self, context: BotContext):
        """
        初始化区服选择模块

        Args:
            context: BOT共享上下文
        """
        self.context = context
        self.config = context.config
        print("区服选择模块初始化完成")

    def find_region(self, region_name: str) -> Optional[Tuple[int, int]]:
        """在屏幕上查找区服名称"""
        image = take_screenshot()
        positions = find_text_positions(self.context, image, region_name, confidence_threshold=0.4)

        if positions:
            positions.sort(key=lambda x: x[3], reverse=True)
            x, y, text, confidence = positions[0]
            print(f"找到区服 '{region_name}' 在 ({x}, {y})，置信度: {confidence:.2f}")
            return (x, y)

        return None

    def scroll_for_region(self, region_name: str, scroll_count: int = 4) -> Optional[Tuple[int, int]]:
        """滑动屏幕查找区服"""
        scroll_x = self.context.screen_width // 6
        start_y = self.context.screen_height * 4 // 5
        end_y = self.context.screen_height // 5

        print(f"开始滑动查找区服 '{region_name}'")
        print(f"滑动区域: x={scroll_x}, y={start_y}->{end_y}")

        for i in range(scroll_count):
            print(f"第{i+1}次滑动查找...")

            # 滑动屏幕
            pyautogui.moveTo(scroll_x, start_y)
            pyautogui.mouseDown()
            pyautogui.moveTo(scroll_x, end_y, duration=0.5)
            pyautogui.mouseUp()
            time.sleep(1)

            # 查找区服
            region_pos = self.find_region(region_name)
            if region_pos:
                return region_pos

        print(f"滑动{scroll_count}次后仍未找到区服 '{region_name}'")
        return None

    def click_region(self, region_pos: Tuple[int, int]) -> bool:
        """点击区服"""
        try:
            x, y = region_pos
            pyautogui.click(x, y)
            print(f"成功点击区服在 ({x}, {y})")
            time.sleep(self.config.get("min_interval", 0.5))
            return True
        except Exception as e:
            print(f"点击区服失败: {e}")
            return False

    def click_center_screen(self) -> bool:
        """点击屏幕中央区域"""
        try:
            center_x = self.context.screen_width // 2
            center_y = self.context.screen_height // 2
            pyautogui.click(center_x, center_y)
            print(f"点击屏幕中央区域 ({center_x}, {center_y})")
            time.sleep(self.config.get("min_interval", 0.5))
            return True
        except Exception as e:
            print(f"点击屏幕中央区域失败: {e}")
            return False

    def select_region(self, region_name: str) -> bool:
        """选择区服的主流程"""
        print(f"=== 开始选择区服: {region_name} ===")

        # 点击"点击更换"按钮
        if not click_button_by_text(self.context, "点击更换", use_cache=True):
            print("无法找到'点击更换'按钮")
            return False

        time.sleep(self.config.get("min_interval", 0.5) * 2)

        # 查找区服
        region_pos = self.find_region(region_name)

        # 如果没找到，滑动查找
        if not region_pos:
            print("首次查找未找到区服，开始滑动查找...")
            region_pos = self.scroll_for_region(region_name, scroll_count=4)

        # 如果滑动后还没找到，点击"更换服务器"再试
        if not region_pos:
            print("\n滑动查找未找到区服，尝试点击'更换服务器'")

            # 点击"更换服务器"按钮
            if not click_button_by_text(self.context, "更换服务器", use_cache=True):
                print("无法找到'更换服务器'按钮")
                return False

            time.sleep(self.config.get("min_interval", 0.5) * 2)

            # 再次点击"点击更换"
            if not click_button_by_text(self.context, "点击更换", use_cache=True):
                print("无法再次找到'点击更换'按钮")
                return False

            time.sleep(self.config.get("min_interval", 0.5) * 2)

            # 再次查找区服
            region_pos = self.find_region(region_name)

            # 如果还没找到，再次滑动查找
            if not region_pos:
                region_pos = self.scroll_for_region(region_name, scroll_count=4)

        # 如果最终找到了区服
        if region_pos:
            print(f"点击区服 '{region_name}'")
            if self.click_region(region_pos):
                print(f"成功选择区服: {region_name}")

                # 点击屏幕中央区域
                if self.click_center_screen():
                    print("区服选择流程完成")
                    return True
                else:
                    print("点击屏幕中央区域失败")
                    return False
            else:
                print("点击区服失败")
                return False
        else:
            print(f"最终未能找到区服: {region_name}")
            return False

    def execute_region_selection(self, account) -> bool:
        """执行区服选择流程"""
        if not account or not account.region:
            print("账号没有区服信息，跳过区服选择")
            return True

        print(f"开始为账号选择区服: {account.region}")
        return self.select_region(account.region)