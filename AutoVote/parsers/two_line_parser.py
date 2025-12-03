"""两行格式解析器"""

import os
from typing import List
from models.account import GameAccount
from parsers.base_parser import AccountParser


class TwoLineFormatParser(AccountParser):
    """两行格式解析器（原格式：卡号行 + 密码行）"""

    def parse(self, file_path: str) -> List[GameAccount]:
        accounts = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]

            # 每两行一个账号：卡号、密码
            for i in range(0, len(lines), 2):
                if i + 1 < len(lines):
                    card_line = lines[i]
                    password_line = lines[i + 1]

                    # 提取卡号和密码
                    card_number = self._extract_value(card_line)
                    password = self._extract_value(password_line)

                    if card_number and password:
                        accounts.append(GameAccount(card_number, password))

            print(f"从 {file_path} 加载了 {len(accounts)} 个账号（两行格式）")
            return accounts

        except FileNotFoundError:
            print(f"账号文件 {file_path} 不存在")
            return []
        except Exception as e:
            print(f"加载账号文件时出错: {e}")
            return []

    def _extract_value(self, line: str) -> str:
        """提取行中的值"""
        if "：" in line:
            return line.split("：", 1)[1].strip()
        elif ":" in line:
            return line.split(":", 1)[1].strip()
        else:
            return line.strip()

    def get_description(self) -> str:
        return "两行格式：卡号行 + 密码行"