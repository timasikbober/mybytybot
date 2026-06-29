from aiogram import Bot

from config import SUB_CHANNEL_ID
from keyboards import subscription_kb


async def check_subscription(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(SUB_CHANNEL_ID, user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        # Канал не найден / бот не админ — пропускаем проверку
        return True
