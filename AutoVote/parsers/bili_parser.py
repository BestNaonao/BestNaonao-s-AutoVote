"""B站特殊格式解析器"""

import os
import re
from typing import List, Tuple
from models.account import GameAccount
from parsers.base_parser import AccountParser


class BiliSpecialFormatParser(AccountParser):
    """B站特殊格式解析器（账号----密码----其他信息）"""

    def __init__(self, delimiter: str = "----"):
        """
        初始化解析器

        Args:
            delimiter: 分隔符，默认为"----"
        """
        self.delimiter = delimiter

    def parse(self, file_path: str) -> List[GameAccount]:
        """
        解析B站特殊格式账号文件

        格式示例：
        账号bili_123456789011----qq123456----夏威夷----区----1500红钻----578----LV.33级
        """
        accounts = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line:
                        continue  # 跳过空行

                    try:
                        # 使用指定分隔符分割行
                        parts = [part.strip() for part in line.split(self.delimiter)]

                        if len(parts) < 2:
                            print(f"第{line_num}行格式错误，字段数量不足: {line}")
                            continue

                        # 第一个字段是账号（可能包含"账号"前缀）
                        account_field = parts[0]
                        # 提取账号：去掉可能的"账号"前缀
                        if account_field.startswith("账号"):
                            account = account_field[2:].strip()  # 去掉"账号"两个字
                        else:
                            account = account_field

                        # 第二个字段是密码（可能包含"密码"前缀）
                        password_field = parts[1]
                        # 提取密码：去掉可能的"密码"前缀
                        if password_field.startswith("密码"):
                            password = password_field[2:].strip()  # 去掉"密码"两个字
                        else:
                            password = password_field

                        # 验证账号和密码不为空
                        if not account or not password:
                            print(f"第{line_num}行账号或密码为空: {line}")
                            continue

                        accounts.append(GameAccount(account, password))

                    except Exception as e:
                        print(f"解析第{line_num}行时出错: {e}，行内容: {line}")
                        continue

            print(f"从 {file_path} 加载了 {len(accounts)} 个账号（B站特殊格式，分隔符: '{self.delimiter}'）")

            # 如果有成功解析的账号，显示前几个示例
            if accounts:
                print("成功解析的账号示例:")
                for i, acc in enumerate(accounts[:3]):
                    print(f"  账号{i + 1}: {acc.card_number[:15]}... -> {acc.password[:10]}...")
                if len(accounts) > 3:
                    print(f"  ... 还有{len(accounts) - 3}个账号")

            return accounts

        except FileNotFoundError:
            print(f"账号文件 {file_path} 不存在")
            return []
        except Exception as e:
            print(f"加载账号文件时出错: {e}")
            return []

    def get_description(self) -> str:
        return f"B站特殊格式（分隔符: '{self.delimiter}'）"


class BiliAdvancedFormatParser(AccountParser):
    """B站高级格式解析器（更灵活，支持多种变体）"""

    def __init__(self):
        # 支持多种可能的格式变体
        self.possible_delimiters = ["----", "---", "--", "|", "||", ":", "："]
        self.account_prefixes = ["账号", "账号:", "账号：", "用户", "用户:", "用户：", "帐号", "帐号:", "帐号："]
        self.password_prefixes = ["密码", "密码:", "密码：", "pass", "pass:", "pwd", "pwd:"]

    def parse(self, file_path: str) -> List[GameAccount]:
        """
        解析B站格式账号文件，支持多种变体

        支持的格式示例：
        1. 账号bili_123456789011----qq123456----夏威夷----区----1500红钻----578----LV.33级
        2. bili_123456789011----qq123456
        3. 账号:bili_123456789011----密码:qq123456----其他信息
        """
        accounts = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]

            for line_num, line in enumerate(lines, 1):
                account, password = self._parse_line(line, line_num)
                if account and password:
                    accounts.append(GameAccount(account, password))

            print(f"从 {file_path} 加载了 {len(accounts)} 个账号（B站高级格式）")

            # 如果有成功解析的账号，显示前几个示例
            if accounts:
                print("成功解析的账号示例:")
                for i, acc in enumerate(accounts[:3]):
                    print(f"  账号{i + 1}: {acc.card_number[:15]}... -> {acc.password[:10]}...")
                if len(accounts) > 3:
                    print(f"  ... 还有{len(accounts) - 3}个账号")

            return accounts

        except FileNotFoundError:
            print(f"账号文件 {file_path} 不存在")
            return []
        except Exception as e:
            print(f"加载账号文件时出错: {e}")
            return []

    def _parse_line(self, line: str, line_num: int) -> Tuple[str, str]:
        """
        解析单行文本，提取账号和密码

        Returns:
            (账号, 密码) 元组，如果解析失败则返回(None, None)
        """
        # 尝试不同的分隔符
        for delimiter in self.possible_delimiters:
            if delimiter in line:
                parts = [part.strip() for part in line.split(delimiter)]

                # 至少需要两个字段
                if len(parts) < 2:
                    continue

                # 处理第一个字段（账号字段）
                account_field = parts[0]
                account = self._extract_account(account_field)

                # 处理第二个字段（密码字段）
                password_field = parts[1]
                password = self._extract_password(password_field)

                if account and password:
                    return account, password

        # 如果上述方法都失败，尝试其他方法
        return self._parse_with_regex(line, line_num)

    def _extract_account(self, account_field: str) -> str:
        """从账号字段中提取纯净的账号"""
        # 去掉可能的账号前缀
        for prefix in self.account_prefixes:
            if account_field.startswith(prefix):
                account_field = account_field[len(prefix):].strip()
                break

        # 如果字段中包含"bili_"或其他平台标识，保留它们
        return account_field

    def _extract_password(self, password_field: str) -> str:
        """从密码字段中提取纯净的密码"""
        # 去掉可能的密码前缀
        for prefix in self.password_prefixes:
            if password_field.startswith(prefix):
                password_field = password_field[len(prefix):].strip()
                break

        return password_field

    def _parse_with_regex(self, line: str, line_num: int) -> Tuple[str, str]:
        """
        使用正则表达式解析（备选方案）

        匹配模式：
        1. bili_开头的一串数字（账号）
        2. 然后是分隔符
        3. 然后是密码（字母数字组合）
        """
        try:
            # 尝试匹配 bili_数字----字母数字 模式
            pattern1 = r'(账号)?(bili_\d+)\s*[-:|]+\s*(\w+)'
            match1 = re.search(pattern1, line)
            if match1:
                account = match1.group(2)  # bili_数字部分
                password = match1.group(3)  # 密码部分
                return account, password

            # 尝试匹配 任意账号----任意密码 模式
            pattern2 = r'([^\s-]+?)\s*[-:|]+\s*([^\s-]+)'
            match2 = re.search(pattern2, line)
            if match2:
                account = match2.group(1)
                password = match2.group(2)

                # 进一步清理账号（去掉可能的"账号"前缀）
                if account.startswith("账号"):
                    account = account[2:]

                return account, password

        except Exception as e:
            print(f"第{line_num}行正则解析失败: {e}，行内容: {line}")

        print(f"第{line_num}行无法解析: {line}")
        return None, None

    def get_description(self) -> str:
        return "B站高级格式（支持多种变体）"