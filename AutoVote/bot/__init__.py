"""BOT包"""

from bot.bot_context import BotContext
from bot.base_bot import BaseBot
from bot.pipeline_bot import PipelineBot
from bot.auto_login_bot import LoginModule
from bot.auto_region_bot import RegionSelectionModule

__all__ = [
    'BotContext',
    'BaseBot',
    'PipelineBot',
    'LoginModule',
    'RegionSelectionModule'
]