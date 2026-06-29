from datetime import datetime

from aiogram import Router, F, Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMIN_ID, CHANNEL_ID
from database import (
    get_available_dates, get_available_slots, get_user_booking,
    create_booking,
)
from keyboards import (
    calendar_kb, time_slots_kb, confirm_booking_kb, main_menu,
    subscription_kb, cancel_fsm_kb,
)
from middlewares import check_subscription
from scheduler import schedule_reminder
from states import BookingStates

router = Router()


async def safe_edit(message, text: str, reply_markup=None):
    try:
        await message.edit_text(text, parse_mode="HTML", reply_markup=reply_markup)
    except TelegramBadRequest:
        await message.answer(text, parse_mode="HTML", reply_markup=reply_markup)


@router.callback_query(F.data == "book")
async def start_booking(callback: CallbackQuery, state: FSMContext, bot: Bot):
    if not await check_subscription(bot, callback.from_user.id):
        await callback.message.edit_text(
            "📢 <b>Для записи необходимо подписаться на канал</b>",
            parse_mode="HTML",
            reply_markup=subscription_kb(),
        )
        return

    existing = await get_user_booking(callback.from_user.id)
    if existing:
        await callback.answer(
            "У вас уже есть запись! Сначала отмените её.", show_alert=True
        )
        return

    await state.set_state(BookingStates.choosing_date)
    now = datetime.now()
    dates = await get_available_dates()
    await callback.message.edit_text(
        "📅 <b>Выберите дату</b>\n\n"
        "✅ — доступные даты",
        parse_mode="HTML",
        reply_markup=calendar_kb(now.year, now.month, set(dates)),
    )


@router.callback_query(F.data == "check_sub")
async def check_sub_callback(callback: CallbackQuery, bot: Bot):
    if await check_subscription(bot, callback.from_user.id):
        await callback.message.edit_text(
            "✅ <b>Подписка подтверждена!</b>\n\nВыберите действие:",
            parse_mode="HTML",
            reply_markup=main_menu(callback.from_user.id),
        )
    else:
        await callback.answer("Вы ещё не подписались на канал!", show_alert=True)


@router.callback_query(F.data.startswith("cal_prev:"))
async def cal_prev(callback: CallbackQuery):
    _, year, month = callback.data.split(":")
    year, month = int(year), int(month)
    month -= 1
    if month < 1:
        month = 12
        year -= 1
    dates = await get_available_dates()
    try:
        await callback.message.edit_reply_markup(
            reply_markup=calendar_kb(year, month, set(dates))
        )
    except TelegramBadRequest:
        pass


@router.callback_query(F.data.startswith("cal_next:"))
async def cal_next(callback: CallbackQuery):
    _, year, month = callback.data.split(":")
    year, month = int(year), int(month)
    month += 1
    if month > 12:
        month = 1
        year += 1
    dates = await get_available_dates()
    try:
        await callback.message.edit_reply_markup(
            reply_markup=calendar_kb(year, month, set(dates))
        )
    except TelegramBadRequest:
        pass


@router.callback_query(F.data.startswith("cal_day:"))
async def select_date(callback: CallbackQuery, state: FSMContext):
    date_str = callback.data.split(":")[1]
    slots = await get_available_slots(date_str)
    if not slots:
        await callback.answer("Нет доступных слотов на эту дату", show_alert=True)
        return

    await state.update_data(selected_date=date_str)
    await state.set_state(BookingStates.choosing_time)
    await callback.message.edit_text(
        f"🕐 <b>Доступное время на {date_str}</b>\n\n"
        f"Выберите удобное время:",
        parse_mode="HTML",
        reply_markup=time_slots_kb(slots, date_str),
    )


@router.callback_query(F.data == "back_calendar")
async def back_to_calendar(callback: CallbackQuery, state: FSMContext):
    await state.set_state(BookingStates.choosing_date)
    now = datetime.now()
    dates = await get_available_dates()
    await callback.message.edit_text(
        "📅 <b>Выберите дату</b>\n\n✅ — доступные даты",
        parse_mode="HTML",
        reply_markup=calendar_kb(now.year, now.month, set(dates)),
    )


@router.callback_query(F.data.startswith("slot:"))
async def select_slot(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    selected_date = data.get("selected_date")
    if not selected_date:
        await callback.answer("Сначала выберите дату", show_alert=True)
        return

    slot_id = int(callback.data.split(":")[1])
    slots = await get_available_slots(selected_date)
    slot = next((s for s in slots if s["id"] == slot_id), None)
    if not slot:
        await callback.answer("Этот слот уже занят!", show_alert=True)
        return

    await state.update_data(selected_slot_id=slot_id, selected_time=slot["time"])
    await state.set_state(BookingStates.entering_name)
    await callback.message.edit_text(
        "✏️ <b>Введите ваше имя:</b>",
        parse_mode="HTML",
        reply_markup=cancel_fsm_kb(),
    )


@router.message(BookingStates.entering_name)
async def enter_name(message: Message, state: FSMContext):
    if not message.text or len(message.text) < 2 or len(message.text) > 50:
        await message.answer(
            "Введите корректное имя (2-50 символов):",
            reply_markup=cancel_fsm_kb(),
        )
        return
    await state.update_data(client_name=message.text.strip())
    await state.set_state(BookingStates.entering_phone)
    await message.answer(
        "📱 <b>Введите номер телефона:</b>\n"
        "Формат: +7XXXXXXXXXX",
        parse_mode="HTML",
        reply_markup=cancel_fsm_kb(),
    )


@router.message(BookingStates.entering_phone)
async def enter_phone(message: Message, state: FSMContext):
    if not message.text:
        await message.answer(
            "Введите корректный номер телефона:",
            reply_markup=cancel_fsm_kb(),
        )
        return
    phone = message.text.strip()
    digits = phone.replace("+", "").replace("-", "").replace(" ", "")
    if not digits.isdigit() or len(digits) < 10:
        await message.answer(
            "Введите корректный номер телефона:",
            reply_markup=cancel_fsm_kb(),
        )
        return

    await state.update_data(client_phone=phone)
    await state.set_state(BookingStates.confirming)
    data = await state.get_data()
    await message.answer(
        "📋 <b>Подтвердите запись:</b>\n\n"
        f"📅 Дата: <b>{data['selected_date']}</b>\n"
        f"🕐 Время: <b>{data['selected_time']}</b>\n"
        f"👤 Имя: <b>{data['client_name']}</b>\n"
        f"📱 Телефон: <b>{data['client_phone']}</b>",
        parse_mode="HTML",
        reply_markup=confirm_booking_kb(),
    )


@router.callback_query(F.data == "confirm_booking")
async def confirm_booking(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    if not data.get("selected_slot_id"):
        await callback.answer("Данные записи устарели. Начните заново.", show_alert=True)
        await state.clear()
        return

    existing = await get_user_booking(callback.from_user.id)
    if existing:
        await state.clear()
        await callback.message.edit_text(
            "❌ У вас уже есть активная запись!",
            reply_markup=main_menu(callback.from_user.id),
        )
        return

    booking_id = await create_booking(
        user_id=callback.from_user.id,
        slot_id=data["selected_slot_id"],
        name=data["client_name"],
        phone=data["client_phone"],
        date_str=data["selected_date"],
        time_str=data["selected_time"],
    )

    await state.clear()

    schedule_reminder(
        bot, booking_id, callback.from_user.id,
        data["selected_date"], data["selected_time"]
    )

    await callback.message.edit_text(
        "✅ <b>Вы успешно записаны!</b>\n\n"
        f"📅 Дата: <b>{data['selected_date']}</b>\n"
        f"🕐 Время: <b>{data['selected_time']}</b>\n\n"
        "Мы ждём вас! 💅",
        parse_mode="HTML",
        reply_markup=main_menu(callback.from_user.id),
    )

    admin_text = (
        "🔔 <b>Новая запись!</b>\n\n"
        f"👤 Имя: {data['client_name']}\n"
        f"📱 Телефон: {data['client_phone']}\n"
        f"📅 Дата: {data['selected_date']}\n"
        f"🕐 Время: {data['selected_time']}\n"
        f"🆔 Telegram ID: {callback.from_user.id}"
    )
    try:
        await bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")
    except Exception:
        pass

    channel_text = (
        "📅 <b>Обновление расписания</b>\n\n"
        f"Слот <b>{data['selected_date']} {data['selected_time']}</b> забронирован.\n"
        f"Клиент: {data['client_name']}"
    )
    try:
        await bot.send_message(CHANNEL_ID, channel_text, parse_mode="HTML")
    except Exception:
        pass


@router.callback_query(F.data == "cancel_flow")
async def cancel_flow(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "❌ Запись отменена.\n\n💅 <b>Главное меню</b>",
        parse_mode="HTML",
        reply_markup=main_menu(callback.from_user.id),
    )
