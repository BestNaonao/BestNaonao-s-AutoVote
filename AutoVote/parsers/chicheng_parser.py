"""赤城格式账号解析器"""

import os
import re
from typing import List, Optional
from models.account import GameAccount
from parsers.base_parser import AccountParser


class ChiChengAccountParser(AccountParser):
    """赤城格式账号解析器"""

    def __init__(self):
        # 定义可能的区服别名映射
        self.region_aliases = {
            '夏威夷': ['夏威夷', 'hawaii', 'xiaweiyi']
        }

    def parse(self, file_path: str) -> List[GameAccount]:
        """
        解析赤城格式账号文件

        格式示例：
        • 赤城账号
        • 1.账号：bili_44980584066  密码：qq123456  大区：夏威夷    黑暗红茶
        • 2.账号：bili_33626052430 密码：qq123456    大区：夏威夷  黑暗白茶
        """
        accounts = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                lines = [line.strip() for line in f.readlines() if line.strip()]

            for line_num, line in enumerate(lines, 1):
                # 跳过标题行
                if line.startswith("•") and "赤城账号" in line:
                    print(f"第{line_num}行: 检测到赤城账号文件标题")
                    continue

                # 解析账号行
                account = self._parse_line(line, line_num)
                if account:
                    accounts.append(account)

            print(f"从 {file_path} 加载了 {len(accounts)} 个账号（赤城格式）")

            # 如果有成功解析的账号，显示前几个示例
            if accounts:
                print("成功解析的账号示例:")
                for i, acc in enumerate(accounts[:3]):
                    region_info = f"，区服: {acc.region}" if acc.region else ""
                    print(f"  账号{i + 1}: {acc.card_number[:15]}...{region_info}")
                if len(accounts) > 3:
                    print(f"  ... 还有{len(accounts) - 3}个账号")

            return accounts

        except FileNotFoundError:
            print(f"账号文件 {file_path} 不存在")
            return []
        except Exception as e:
            print(f"加载账号文件时出错: {e}")
            return []

    def _parse_line(self, line: str, line_num: int) -> Optional[GameAccount]:
        """
        解析单行文本，提取账号、密码和区服

        Returns:
            GameAccount对象，如果解析失败则返回None
        """
        try:
            # 清理行内容：移除项目符号和序号
            clean_line = line.strip()
            if clean_line.startswith("•"):
                clean_line = clean_line[1:].strip()

            # 移除行首的序号（如"1."、"2."等）
            clean_line = re.sub(r'^\d+\.\s*', '', clean_line)

            print(f"解析第{line_num}行: {clean_line[:50]}...")

            # 使用正则表达式提取信息
            # 匹配模式：账号：xxx 密码：yyy 大区：zzz 其他信息
            patterns = [
                # 模式1: 账号：xxx 密码：yyy 大区：zzz
                r'账号\s*[：:]\s*([^\s]+)\s+密码\s*[：:]\s*([^\s]+)\s+大区\s*[：:]\s*([^\\s]+)',
                # 模式2: 账号：xxx 密码：yyy
                r'账号\s*[：:]\s*([^\s]+)\s+密码\s*[：:]\s*([^\s]+)',
                # 模式3: bili_xxx 密码：yyy 大区：zzz
                r'(bili_\d+)\s+密码\s*[：:]\s*([^\s]+)\s+大区\s*[：:]\s*([^\\s]+)',
                # 模式4: bili_xxx 密码：yyy
                r'(bili_\d+)\s+密码\s*[：:]\s*([^\s]+)',
            ]

            for pattern in patterns:
                match = re.search(pattern, clean_line, re.IGNORECASE)
                if match:
                    groups = match.groups()

                    if len(groups) >= 2:
                        card_number = groups[0].strip()
                        password = groups[1].strip()

                        # 提取区服（如果有）
                        region = None
                        if len(groups) >= 3:
                            region_raw = groups[2].strip()
                            region = self._normalize_region(region_raw)

                        # 验证账号和密码
                        if not card_number or not password:
                            print(f"第{line_num}行账号或密码为空")
                            return None

                        # 创建账号对象
                        account = GameAccount(
                            card_number=card_number,
                            password=password,
                            region=region
                        )

                        # 提取其他元数据（备注信息）
                        metadata = self._extract_metadata(clean_line, match)
                        account.metadata.update(metadata)

                        print(
                            f"  成功解析: 账号={card_number[:15]}..., 区服={region}, 备注={metadata.get('note', '无')}")

                        return account

            print(f"第{line_num}行无法解析: {clean_line[:50]}...")
            return None

        except Exception as e:
            print(f"解析第{line_num}行时出错: {e}")
            return None

    def _normalize_region(self, region_raw: str) -> str:
        """
        标准化区服名称

        Args:
            region_raw: 原始区服名称

        Returns:
            标准化后的区服名称
        """
        # 清理区服名称
        region = region_raw.strip()

        # 移除可能的空格和特殊字符
        region = re.sub(r'\s+', '', region)

        # 如果区服名称以"区"结尾，去掉"区"
        if region.endswith('区'):
            region = region[:-1]

        # 如果区服名称以"服"结尾，去掉"服"
        if region.endswith('服'):
            region = region[:-1]

        return region

    def _extract_metadata(self, line: str, match: re.Match) -> dict:
        """
        从行中提取元数据

        Returns:
            元数据字典
        """
        metadata = {}

        try:
            # 提取匹配后的剩余文本作为备注
            match_end = match.end()
            if match_end < len(line):
                note = line[match_end:].strip()
                if note:
                    # 清理备注文本
                    note = re.sub(r'\s+', ' ', note).strip()
                    metadata['note'] = note[:100]  # 限制长度

            # 提取账号类型
            if 'bili_' in match.group(0).lower():
                metadata['account_type'] = 'bilibili'

        except Exception as e:
            print(f"提取元数据时出错: {e}")

        return metadata

    def get_description(self) -> str:
        return "赤城格式（支持备注信息）"