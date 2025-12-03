"""自动登录功能模块"""

import time
import pyautogui
from typing import Optional
from models.account_status import AccountStatus
from bot.bot_context import BotContext
from bot.bot_utils import take_screenshot, find_text_positions, click_button_by_text, input_with_keyboard


class LoginModule:
    """登录功能模块"""

    def __init__(self, context: BotContext):
        """
        初始化登录模块

        Args:
            context: BOT共享上下文
        """
        self.context = context
        self.config = context.config

        # 登录特定配置
        self.setting_button_pos = tuple(self.config.get("setting_button_pos", [100, 100]))
        self.account_input_offset = self.config.get("account_input_offset", 50)
        self.login_button_search_region = self.config.get("login_button_search_region", "bottom")
        self.input_method = self.config.get("input_method", "keyboard")

        print("登录模块初始化完成")

    def click_setting_button(self) -> bool:
        """点击设置按钮"""
        print(f"点击设置按钮在 {self.setting_button_pos}")
        try:
            pyautogui.click(self.setting_button_pos[0], self.setting_button_pos[1])
            time.sleep(self.config.get("min_interval", 0.5))
            return True
        except Exception as e:
            print(f"点击设置按钮失败: {e}")
            return False

    def check_logout_button_exists(self) -> bool:
        """检查屏幕上是否有注销按钮"""
        image = take_screenshot()
        positions = find_text_positions(self.context, image, "注销")
        return len(positions) > 0

    def logout_and_switch_account(self) -> bool:
        """执行注销并切换到其他账号的流程"""
        print("开始注销并切换账号流程...")

        # 点击注销按钮
        if not click_button_by_text(self.context, "注销", use_cache=True):
            print("无法找到注销按钮")
            return False
        time.sleep(self.config.get("min_interval", 0.5))

        # 点击确定按钮
        if not click_button_by_text(self.context, "确定", use_cache=True):
            print("无法找到确定按钮，尝试其他确认词")
            for confirm_text in ["确认", "确定", "是", "OK", "Yes"]:
                if click_button_by_text(self.context, confirm_text, use_cache=True):
                    break
        time.sleep(self.config.get("min_interval", 0.5))

        # 点击切换其他账号按钮
        if not click_button_by_text(self.context, "切换其他账号", use_cache=True):
            print("无法找到'切换其他账号'按钮，尝试其他表述")
            for switch_text in ["切换账号", "更换账号", "账号切换", "重新登录"]:
                if click_button_by_text(self.context, switch_text, use_cache=True):
                    break
        time.sleep(self.config.get("min_interval", 0.5))

        # 点击账号密码输入区域（向上偏移）
        image = take_screenshot()
        positions = find_text_positions(self.context, image, "账号密码")

        if positions:
            positions.sort(key=lambda x: x[3], reverse=True)
            x, y, text, confidence = positions[0]
            click_y = y - self.account_input_offset
            print(f"找到'账号密码'在 ({x}, {y})，点击偏上位置 ({x}, {click_y})")
            pyautogui.click(x, click_y)
        else:
            print("未找到'账号密码'文本，尝试寻找其他标识")
            for text_to_find in ["账号", "密码", "登录", "请输入"]:
                positions = find_text_positions(self.context, image, text_to_find)
                if positions:
                    positions.sort(key=lambda x: x[3], reverse=True)
                    x, y, text, confidence = positions[0]
                    click_y = y - self.account_input_offset
                    print(f"找到'{text_to_find}'在 ({x}, {y})，点击偏上位置 ({x}, {click_y})")
                    pyautogui.click(x, click_y)
                    break
        time.sleep(self.config.get("min_interval", 0.5))

        # 点击同意并继续按钮
        if not click_button_by_text(self.context, "同意并继续", use_cache=True):
            print("无法找到'同意并继续'按钮，尝试其他表述")
            for agree_text in ["同意", "继续", "确认", "我同意"]:
                if click_button_by_text(self.context, agree_text, use_cache=True):
                    break

        time.sleep(self.config.get("min_interval", 0.5) * 2)
        print("注销并切换账号流程完成")
        return True

    def input_account_info(self, account) -> bool:
        """输入账号和密码"""
        if not account:
            print("没有账号信息，无法输入")
            return False

        print(f"输入账号信息: 卡号={account.card_number[:4]}***")

        # 点击账号输入框
        account_input_success = False
        for account_text in ["输入账号", "账号", "用户名", "卡号", "请输入账号"]:
            if click_button_by_text(self.context, account_text, use_cache=True):
                account_input_success = True
                time.sleep(self.config.get("min_interval", 0.5))
                input_with_keyboard(account.card_number)
                break

        if not account_input_success:
            print("未找到账号输入框，可能已经处于激活状态")
            input_with_keyboard(account.card_number)

        time.sleep(self.config.get("min_interval", 0.5))

        # 点击密码输入框
        password_input_success = False
        for password_text in ["输入密码", "密码", "请输入密码"]:
            if click_button_by_text(self.context, password_text, use_cache=True):
                password_input_success = True
                time.sleep(self.config.get("min_interval", 0.5))
                input_with_keyboard(account.password)
                break

        if not password_input_success:
            print("未找到密码输入框，尝试Tab键切换或直接输入")
            pyautogui.press('tab')
            time.sleep(self.config.get("min_interval", 0.5))
            input_with_keyboard(account.password)

        time.sleep(self.config.get("min_interval", 0.5))
        return True

    def click_login_button(self) -> bool:
        """点击登录按钮"""
        print("查找登录按钮...")

        # 根据配置决定位置过滤条件
        if self.login_button_search_region == "bottom":
            position_filter = lambda x, y: y > self.context.screen_height // 2
        else:
            position_filter = None

        # 尝试不同表述的登录按钮
        login_texts = ["登录", "登入", "登陆", "确定登录", "开始游戏", "进入游戏"]

        for login_text in login_texts:
            print(f"尝试查找 '{login_text}' 按钮...")
            if click_button_by_text(self.context, login_text, position_filter=position_filter, use_cache=True):
                print(f"成功点击 '{login_text}' 按钮")
                time.sleep(self.config.get("min_interval", 0.5) * 3)
                return True

        print("无法找到登录按钮")
        return False

    def wait_for_logout_button(self, max_attempts: int = 10) -> bool:
        """等待直到识别到注销按钮"""
        for attempt in range(max_attempts):
            if self.check_logout_button_exists():
                print(f"第{attempt + 1}次尝试: 成功识别到注销按钮")
                return True
            else:
                print(f"第{attempt + 1}次尝试: 未识别到注销按钮，点击设置按钮")
                self.click_setting_button()
                time.sleep(self.config.get("min_interval", 0.5))

        print(f"在{max_attempts}次尝试后仍未识别到注销按钮")
        return False

    def execute_login(self, account) -> bool:
        """执行完整的登录流程"""
        print("开始执行登录流程...")

        # 等待并识别注销按钮
        if not self.wait_for_logout_button():
            print("无法识别到注销按钮")
            return False

        # 注销并切换到其他账号
        if not self.logout_and_switch_account():
            print("注销流程失败")
            return False

        # 输入账号信息
        if not self.input_account_info(account):
            print("输入账号信息失败")
            return False

        # 点击登录
        if not self.click_login_button():
            print("登录失败")
            return False

        print("登录流程完成")
        return True