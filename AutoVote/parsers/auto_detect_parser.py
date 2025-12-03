"""自动检测格式解析器"""

import os
from typing import List
from models.account import GameAccount
from parsers.base_parser import AccountParser
from parsers.bili_parser import BiliSpecialFormatParser, BiliAdvancedFormatParser
from parsers.two_line_parser import TwoLineFormatParser
from parsers.chicheng_parser import ChiChengAccountParser


class AutoDetectParser(AccountParser):
    """自动检测格式解析器（组合策略）"""

    def __init__(self):
        # 初始化多个解析器，按优先级排序
        self.parsers = [
            ChiChengAccountParser(),          # 优先尝试赤城格式
            BiliSpecialFormatParser("----"),  # 然后尝试B站特殊格式
            BiliAdvancedFormatParser(),       # 然后尝试B站高级格式
            TwoLineFormatParser(),
        ]

    def parse(self, file_path: str) -> List[GameAccount]:
        # 首先根据文件扩展名和内容猜测格式
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()

        # 按优先级尝试不同的解析器
        if ext == ".txt":
            # 对于txt文件，先检查文件内容
            if self._is_chicheng_format(file_path):
                print(f"检测到赤城格式文件: {file_path}")
                parser_order = [ChiChengAccountParser()] + self.parsers
            elif self._is_bili_format(file_path):
                print(f"检测到B站格式文件: {file_path}")
                parser_order = [BiliSpecialFormatParser("----"), BiliAdvancedFormatParser()] + self.parsers
            else:
                # 普通txt文件，尝试所有解析器
                parser_order = self.parsers
        else:
            parser_order = self.parsers

        # 尝试每个解析器直到成功
        for parser in parser_order:
            accounts = parser.parse(file_path)
            if accounts:
                print(f"使用解析器: {parser.get_description()}")
                return accounts

        print(f"无法解析文件 {file_path}，没有匹配的格式")
        return []

    def _is_chicheng_format(self, file_path: str) -> bool:
        """检查是否是赤城格式"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                first_lines = [f.readline().strip() for _ in range(3) if f]

            # 检查是否包含赤城格式的特征
            for line in first_lines:
                if "赤城账号" in line or ("账号：" in line and "密码：" in line and "大区：" in line):
                    return True

            return False
        except:
            return False

    def _is_bili_format(self, file_path: str) -> bool:
        """检查是否是B站格式"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                first_line = f.readline().strip()

            # 检查是否包含B站格式的特征
            if "----" in first_line and ("bili_" in first_line or "账号" in first_line):
                return True

            return False
        except:
            return False

    def get_description(self) -> str:
        return "自动检测格式（包含赤城格式）"