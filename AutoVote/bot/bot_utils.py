"""BOT工具函数"""

import time
import pyautogui
import cv2
import numpy as np
from typing import List, Tuple, Optional, Callable
from bot.bot_context import BotContext


def take_screenshot() -> np.ndarray:
    """截图函数"""
    screenshot = pyautogui.screenshot()
    return cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)


def find_text_positions(context: BotContext, image: np.ndarray,
                       target_text: str, confidence_threshold: float = 0.5) -> List[Tuple[int, int, str, float]]:
    """
    在图像中查找所有匹配的文本位置

    Args:
        context: BOT上下文
        image: 图像
        target_text: 目标文本
        confidence_threshold: 置信度阈值

    Returns:
        包含(x, y, text, confidence)的元组列表
    """
    positions = []
    try:
        result = context.ocr.ocr(image, cls=True)
        if result is None:
            return positions

        for line in result:
            if line and len(line) > 0:
                for obj in line:
                    if len(obj) >= 2:
                        points = obj[0]
                        text = obj[1][0]
                        confidence = obj[1][1]
                        if target_text in text and confidence > confidence_threshold:
                            x_coords = [p[0] for p in points]
                            y_coords = [p[1] for p in points]
                            positions.append((
                                int(sum(x_coords) / len(x_coords)),
                                int(sum(y_coords) / len(y_coords)),
                                text,
                                confidence
                            ))
        return positions
    except Exception as e:
        print(f"OCR识别错误: {e}")
        return positions


def click_button_by_text(context: BotContext, button_text: str,
                        position_filter: Optional[Callable] = None,
                        use_cache: bool = True,
                        timeout: float = 5.0,
                        max_retries: int = 3) -> bool:
    """
    通过OCR识别文本并点击按钮

    Args:
        context: BOT上下文
        button_text: 按钮文本
        position_filter: 位置过滤函数
        use_cache: 是否使用缓存
        timeout: 超时时间(秒)
        max_retries: 最大重试次数

    Returns:
        是否成功点击
    """
    # 如果启用缓存且缓存中有该按钮，直接使用缓存
    if use_cache:
        pos = context.get_cached_button(button_text)
        if pos:
            try:
                x, y = pos
                pyautogui.click(x, y)
                time.sleep(context.config.get("min_interval", 0.5))
                return True
            except Exception as e:
                print(f"点击缓存的按钮失败: {e}，重新识别")

    for attempt in range(max_retries):
        image = take_screenshot()
        positions = find_text_positions(context, image, button_text)

        if positions:
            # 应用位置过滤
            filtered_positions = positions
            if position_filter:
                filtered_positions = [pos for pos in positions if position_filter(pos[0], pos[1])]

            if filtered_positions:
                # 选择置信度最高的位置
                filtered_positions.sort(key=lambda x: x[3], reverse=True)
                x, y, text, confidence = filtered_positions[0]
                print(f"找到按钮 '{button_text}' 在 ({x}, {y})，置信度: {confidence:.2f}")

                # 缓存位置
                if use_cache:
                    context.cache_button(button_text, (x, y))

                pyautogui.click(x, y)
                time.sleep(context.config.get("min_interval", 0.5))
                return True
        else:
            print(f"未找到按钮 '{button_text}'，第{attempt + 1}次重试")
            time.sleep(1)

    print(f"在{timeout}秒内未找到按钮 '{button_text}'")
    return False


def input_with_keyboard(text: str, delay: float = 0.05):
    """使用键盘输入文本"""
    print(f"使用键盘输入文本: {text[:10]}...")
    try:
        # 逐个字符输入
        for char in text:
            pyautogui.write(char, interval=delay)
            time.sleep(delay * 0.5)

        return True
    except Exception as e:
        print(f"键盘输入失败: {e}")
        return False


def wait_for_text(context: BotContext, target_text: str,
                 max_attempts: int = 10, check_interval: float = 1.0) -> bool:
    """
    等待直到识别到目标文本

    Args:
        context: BOT上下文
        target_text: 目标文本
        max_attempts: 最大尝试次数
        check_interval: 检查间隔

    Returns:
        是否成功识别
    """
    for attempt in range(max_attempts):
        image = take_screenshot()
        positions = find_text_positions(context, image, target_text)

        if positions:
            print(f"第{attempt + 1}次尝试: 成功识别到 '{target_text}'")
            return True
        else:
            print(f"第{attempt + 1}次尝试: 未识别到 '{target_text}'")
            time.sleep(check_interval)

    print(f"在{max_attempts}次尝试后仍未识别到 '{target_text}'")
    return False