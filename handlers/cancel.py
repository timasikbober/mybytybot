from aiogram import Router, F, Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from config import ADMIN_ID, CHANNEL_ID
from database import get_user_booking, cancel_booking
from keyboards import cancel_confirm_kb, main_menu
from scheduler import remove_reminder

router = Router()


async def safe_edit(message, text: str, reply_markup=None):
    try:
        await message.edit_text(text, parse_mode="HTML", reply_markup=reply_markup)
    except TelegramBadRequest:
        await message.answer(text, parse_mode="HTML", reply_markup=reply_markup)


@router.callback_query(F.data == "my_cancel")
async def my_cancel(callback: CallbackQuery):
    booking = await get_user_booking(callback.from_user.id)
    if not booking:
        await callback.answer("У вас нет активных записей.", show_alert=True)
        return

    await safe_edit(
        callback.message,
        "❓ <b>Отменить запись?</b>\n\n"
        f"📅 Дата: <b>{booking['date']}</b>\n"
        f"🕐 Время: <b>{booking['time']}</b>\n"
        f"👤 Имя: <b>{booking['name']}</b>",
        cancel_confirm_kb(booking["id"]),
    )


@router.callback_query(F.data.startswith("cancel_yes:"))
async def cancel_yes(callback: CallbackQuery, bot: Bot):
    booking_id = int(callback.data.split(":")[1])
    booking = await cancel_booking(booking_id)

    if not booking:
        await callback.answer("Запись не найдена.", show_alert=True)
        return

    remove_reminder(booking_id)

    await safe_edit(
        callback.message,
        "✅ <b>Запись успешно отменена!</b>\n\n"
        f"📅 {booking['date']} в {booking['time']}\n\n"
        "Слот снова доступен для записи.",
        main_menu(callback.from_user.id),
    )

    admin_text = (
        "🔴 <b>Отмена записи</b>\n\n"
        f"👤 {booking['name']}\n"
        f"📱 {booking['phone']}\n"
        f"📅 {booking['date']} в {booking['time']}"
    )
    try:
        await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")
    except Exception:
        pass

    channel_text = (
        "📅 <b>Обновление расписания</b>\n\n"
        f"Слот <b>{booking['date']} {booking['time']}</b> снова свободен!"
    )
    try:
        await bot.send_message(CHANNEL_ID, channel_text, parse_mode="HTML")
    except Exception:
        pass
