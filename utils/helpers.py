from config import ADMIN_IDS
from aiogram import Bot
from database.db import get_channels


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def check_channel_subscription(bot: Bot, user_id: int) -> bool:
    channels = await get_channels()
    if not channels:
        return True
    for ch in channels:
        try:
            member = await bot.get_chat_member(ch['channel_id'], user_id)
            if member.status in ['left', 'kicked']:
                return False
        except Exception:
            continue
    return True


def format_number(num: int) -> str:
    if num >= 1000000:
        return f"{num / 1000000:.1f}M"
    elif num >= 1000:
        return f"{num / 1000:.1f}K"
    return str(num)
