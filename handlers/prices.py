from aiogram import Router, F
from aiogram.types import CallbackQuery

from keyboards import main_menu

router = Router()


@router.callback_query(F.data == "prices")
async def show_prices(callback: CallbackQuery):
    text = (
        "💅 <b>Прайс-лист</b>\n\n"
        "┌─────────────────────────┐\n"
        "│  Френч — <b>1000₽</b>\n"
        "│  Квадрат — <b>500₽</b>\n"
        "└─────────────────────────┘\n\n"
        "📅 Для записи нажмите кнопку ниже."
    )
    await callback.message.edit_text(
        text,
        parse_mode="HTML",
        reply_markup=main_menu(callback.from_user.id),
    )
