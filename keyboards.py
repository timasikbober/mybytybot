import calendar
from datetime import datetime, timedelta

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from config import ADMIN_ID, SUB_CHANNEL_LINK

DAYS_RU = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
MONTHS_RU = [
    "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
]


def main_menu(user_id: int) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text="📅 Записаться", callback_data="book")],
        [InlineKeyboardButton(text="❌ Отменить запись", callback_data="my_cancel")],
        [InlineKeyboardButton(text="💅 Прайсы", callback_data="prices")],
        [InlineKeyboardButton(text="📸 Портфолио", callback_data="portfolio")],
    ]
    if user_id == ADMIN_ID:
        buttons.append([
            InlineKeyboardButton(text="👑 Админ-панель", callback_data="admin")
        ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def subscription_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Подписаться", url=SUB_CHANNEL_LINK)],
        [InlineKeyboardButton(text="✅ Проверить подписку", callback_data="check_sub")],
    ])


def cancel_fsm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_flow")]
    ])


# ── Календарь ──

def calendar_kb(year: int, month: int,
                available_dates: set[str]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []

    rows.append([
        InlineKeyboardButton(text="◀️", callback_data=f"cal_prev:{year}:{month}"),
        InlineKeyboardButton(text=f"{MONTHS_RU[month]} {year}", callback_data="ignore"),
        InlineKeyboardButton(text="▶️", callback_data=f"cal_next:{year}:{month}"),
    ])

    rows.append([
        InlineKeyboardButton(text=d, callback_data="ignore") for d in DAYS_RU
    ])

    cal = calendar.monthcalendar(year, month)
    today = datetime.now().date()
    max_date = today + timedelta(days=31)

    for week in cal:
        row = []
        for day in week:
            if day == 0:
                row.append(InlineKeyboardButton(text=" ", callback_data="ignore"))
                continue
            date_str = f"{year}-{month:02d}-{day:02d}"
            d = datetime(year, month, day).date()
            if d < today or d > max_date:
                row.append(InlineKeyboardButton(text=f"{day}", callback_data="ignore"))
            elif date_str in available_dates:
                row.append(InlineKeyboardButton(
                    text=f"✅ {day}",
                    callback_data=f"cal_day:{date_str}"
                ))
            else:
                row.append(InlineKeyboardButton(text=f"{day}", callback_data="ignore"))
        rows.append(row)

    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def time_slots_kb(slots: list[dict], date_str: str) -> InlineKeyboardMarkup:
    rows = []
    for i in range(0, len(slots), 2):
        row = [InlineKeyboardButton(
            text=f"🕐 {slots[i]['time']}",
            callback_data=f"slot:{slots[i]['id']}"
        )]
        if i + 1 < len(slots):
            row.append(InlineKeyboardButton(
                text=f"🕐 {slots[i+1]['time']}",
                callback_data=f"slot:{slots[i+1]['id']}"
            ))
        rows.append(row)
    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="back_calendar")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def confirm_booking_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_booking"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_flow"),
        ]
    ])


def cancel_confirm_kb(booking_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Да, отменить",
                callback_data=f"cancel_yes:{booking_id}"
            ),
            InlineKeyboardButton(text="❌ Нет", callback_data="back_main"),
        ]
    ])


# ── Админ-панель ──

def admin_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📅 Добавить рабочий день", callback_data="adm_add_day")],
        [InlineKeyboardButton(text="🕐 Добавить слоты", callback_data="adm_add_slots")],
        [InlineKeyboardButton(text="🚫 Закрыть день", callback_data="adm_close_day")],
        [InlineKeyboardButton(text="📋 Расписание на дату", callback_data="adm_view")],
        [InlineKeyboardButton(text="❌ Отменить запись клиента", callback_data="adm_cancel")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")],
    ])


def admin_dates_kb(dates: list[dict],
                   action: str) -> InlineKeyboardMarkup:
    rows = []
    for d in dates:
        status = "🔴 Закрыт" if d["is_closed"] else "🟢"
        rows.append([InlineKeyboardButton(
            text=f"{status} {d['date']}",
            callback_data=f"{action}:{d['date']}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_slots_kb(slots: list[dict],
                   date_str: str) -> InlineKeyboardMarkup:
    rows = []
    for s in slots:
        status = "🔴" if s["is_booked"] else "🟢"
        rows.append([
            InlineKeyboardButton(
                text=f"{status} {s['time']}",
                callback_data="ignore"
            ),
            InlineKeyboardButton(
                text="🗑",
                callback_data=f"adm_del_slot:{s['id']}"
            ),
        ])
    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_bookings_kb(bookings: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for b in bookings:
        rows.append([InlineKeyboardButton(
            text=f"❌ {b['date']} {b['time']} — {b['name']}",
            callback_data=f"adm_cancel_confirm:{b['id']}"
        )])
    rows.append([InlineKeyboardButton(text="🔙 Назад", callback_data="admin")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Назад", callback_data="admin")]
    ])
