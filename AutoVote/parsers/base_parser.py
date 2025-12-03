"""解析器基类（策略模式接口）"""

from abc import ABC, abstractmethod
from typing import List
from models.account import GameAccount


class AccountParser(ABC):
    """账号文件解析器基类"""

    @abstractmethod
    def parse(self, file_path: str) -> List[GameAccount]:
        """解析账号文件，返回账号列表"""
        pass

    @abstractmethod
    def get_description(self) -> str:
        """返回解析器描述"""
        pass