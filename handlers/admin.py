import re
from datetime import datetime

from aiogram import Router, F, Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMIN_ID, CHANNEL_ID
from database import (
    add_work_day, close_work_day, get_all_work_days,
    add_time_slot, get_all_slots, delete_time_slot,
    get_bookings_by_date, cancel_booking, get_all_active_bookings,
)
from keyboards import (
    admin_menu_kb, admin_dates_kb, admin_slots_kb,
    admin_bookings_kb, back_admin_kb, main_menu,
)
from scheduler import remove_reminder
from states import AdminStates

router = Router()


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


async def safe_edit(message, text: str, reply_markup=None):
    try:
        await message.edit_text(text, parse_mode="HTML", reply_markup=reply_markup)
    except TelegramBadRequest:
        await message.answer(text, parse_mode="HTML", reply_markup=reply_markup)


# ── Главное меню админки ──

@router.callback_query(F.data == "admin")
async def admin_panel(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        await callback.answer("Доступ запрещён", show_alert=True)
        return
    await state.clear()
    await safe_edit(
        callback.message,
        "👑 <b>Админ-панель</b>\n\nВыберите действие:",
        admin_menu_kb(),
    )


# ── Добавить рабочий день ──

@router.callback_query(F.data == "adm_add_day")
async def adm_add_day(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await state.set_state(AdminStates.adding_day)
    await safe_edit(
        callback.message,
        "📅 <b>Добавление рабочего дня</b>\n\n"
        "Введите дату в формате <code>ГГГГ-ММ-ДД</code>\n"
        "Например: <code>2026-07-15</code>",
        back_admin_kb(),
    )


@router.message(AdminStates.adding_day)
async def adm_add_day_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if not message.text:
        return
    date_str = message.text.strip()
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
        await message.answer(
            "❌ Неверный формат. Используйте ГГГГ-ММ-ДД",
            reply_markup=back_admin_kb(),
        )
        return
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        await message.answer(
            "❌ Некорректная дата.",
            reply_markup=back_admin_kb(),
        )
        return

    ok = await add_work_day(date_str)
    if ok:
        await message.answer(
            f"✅ День <b>{date_str}</b> добавлен!\n\n"
            "Теперь добавьте временные слоты через админ-панель.",
            parse_mode="HTML",
            reply_markup=admin_menu_kb(),
        )
    else:
        await message.answer(
            f"⚠️ День {date_str} уже существует.",
            reply_markup=admin_menu_kb(),
        )
    await state.clear()


# ── Добавить слоты ──

@router.callback_query(F.data == "adm_add_slots")
async def adm_add_slots(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    days = await get_all_work_days()
    if not days:
        await callback.answer("Сначала добавьте рабочие дни!", show_alert=True)
        return
    await safe_edit(
        callback.message,
        "📅 <b>Выберите день для добавления слотов:</b>",
        admin_dates_kb(days, "adm_slots_for"),
    )


@router.callback_query(F.data.startswith("adm_slots_for:"))
async def adm_slots_for_date(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    date_str = callback.data.split(":")[1]
    await state.set_state(AdminStates.adding_slots)
    await state.update_data(admin_date=date_str)
    await safe_edit(
        callback.message,
        f"🕐 <b>Добавление слотов на {date_str}</b>\n\n"
        "Введите время через запятую:\n"
        "<code>09:00, 10:30, 12:00, 14:00</code>",
        back_admin_kb(),
    )


@router.message(AdminStates.adding_slots)
async def adm_add_slots_input(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    if not message.text:
        return
    data = await state.get_data()
    date_str = data.get("admin_date")
    if not date_str:
        await state.clear()
        await message.answer("⚠️ Ошибка. Начните заново.", reply_markup=admin_menu_kb())
        return

    times = [t.strip() for t in message.text.split(",")]
    added = []
    failed = []
    for t in times:
        if not re.match(r"^\d{2}:\d{2}$", t):
            failed.append(t)
            continue
        ok = await add_time_slot(date_str, t)
        if ok:
            added.append(t)
        else:
            failed.append(t)

    text = f"📋 <b>Результат для {date_str}:</b>\n\n"
    if added:
        text += f"✅ Добавлены: {', '.join(added)}\n"
    if failed:
        text += f"⚠️ Не добавлены: {', '.join(failed)}\n"

    await message.answer(text, parse_mode="HTML", reply_markup=admin_menu_kb())
    await state.clear()


# ── Удалить слот ──

@router.callback_query(F.data.startswith("adm_del_slot:"))
async def adm_del_slot(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    slot_id = int(callback.data.split(":")[1])
    await delete_time_slot(slot_id)
    await callback.answer("✅ Слот удалён")
    await safe_edit(callback.message, "✅ Слот удалён.", admin_menu_kb())


# ── Закрыть день ──

@router.callback_query(F.data == "adm_close_day")
async def adm_close_day(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    days = await get_all_work_days()
    open_days = [d for d in days if not d["is_closed"]]
    if not open_days:
        await callback.answer("Нет открытых дней", show_alert=True)
        return
    await safe_edit(
        callback.message,
        "🚫 <b>Выберите день для закрытия:</b>",
        admin_dates_kb(open_days, "adm_close_confirm"),
    )


@router.callback_query(F.data.startswith("adm_close_confirm:"))
async def adm_close_confirm(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id):
        return
    date_str = callback.data.split(":")[1]
    await close_work_day(date_str)
    await safe_edit(
        callback.message,
        f"🚫 День <b>{date_str}</b> закрыт!",
        admin_menu_kb(),
    )
    try:
        await bot.send_message(
            CHANNEL_ID,
            f"🚫 <b>День {date_str} закрыт для записи.</b>",
            parse_mode="HTML",
        )
    except Exception:
        pass


# ── Просмотр расписания ──

@router.callback_query(F.data == "adm_view")
async def adm_view(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    days = await get_all_work_days()
    if not days:
        await callback.answer("Нет рабочих дней", show_alert=True)
        return
    await safe_edit(
        callback.message,
        "📋 <b>Выберите дату для просмотра:</b>",
        admin_dates_kb(days, "adm_view_date"),
    )


@router.callback_query(F.data.startswith("adm_view_date:"))
async def adm_view_date(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    date_str = callback.data.split(":")[1]
    slots = await get_all_slots(date_str)
    bookings = await get_bookings_by_date(date_str)

    text = f"📋 <b>Расписание на {date_str}</b>\n\n"

    if not slots:
        text += "Слоты не добавлены.\n"
    else:
        for s in slots:
            status = "🔴 Занят" if s["is_booked"] else "🟢 Свободен"
            text += f"  {s['time']} — {status}\n"

    if bookings:
        text += "\n<b>Записи:</b>\n"
        for b in bookings:
            text += (
                f"  🕐 {b['time']} — {b['name']} "
                f"({b['phone']})\n"
            )

    await safe_edit(
        callback.message,
        text,
        admin_slots_kb(slots, date_str) if slots else back_admin_kb(),
    )


# ── Отмена записи клиента ──

@router.callback_query(F.data == "adm_cancel")
async def adm_cancel(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    bookings = await get_all_active_bookings()
    if not bookings:
        await callback.answer("Нет активных записей", show_alert=True)
        return
    await safe_edit(
        callback.message,
        "❌ <b>Выберите запись для отмены:</b>",
        admin_bookings_kb(bookings),
    )


@router.callback_query(F.data.startswith("adm_cancel_confirm:"))
async def adm_cancel_confirm(callback: CallbackQuery, bot: Bot):
    if not is_admin(callback.from_user.id):
        return
    booking_id = int(callback.data.split(":")[1])
    booking = await cancel_booking(booking_id)
    if not booking:
        await callback.answer("Запись не найдена", show_alert=True)
        return

    remove_reminder(booking_id)

    await safe_edit(
        callback.message,
        f"✅ <b>Запись отменена</b>\n\n"
        f"👤 {booking['name']}\n"
        f"📅 {booking['date']} в {booking['time']}",
        admin_menu_kb(),
    )

    try:
        await bot.send_message(
            booking["user_id"],
            f"❌ <b>Ваша запись отменена администратором</b>\n\n"
            f"📅 {booking['date']} в {booking['time']}\n\n"
            "Вы можете записаться на другое время.",
            parse_mode="HTML",
            reply_markup=main_menu(booking["user_id"]),
        )
    except Exception:
        pass

    try:
        await bot.send_message(
            CHANNEL_ID,
            f"📅 <b>Обновление расписания</b>\n\n"
            f"Слот <b>{booking['date']} {booking['time']}</b> снова свободен!",
            parse_mode="HTML",
        )
    except Exception:
        pass
