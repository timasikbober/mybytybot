from aiogram import Router, F
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

router = Router()


@router.callback_query(F.data == "portfolio")
async def show_portfolio(callback: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📸 Смотреть портфолио",
            url="https://ru.pinterest.com/crystalwithluv/_created/"
        )],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")],
    ])
    await callback.message.edit_text(
        "📸 <b>Портфолио</b>\n\n"
        "Нажмите кнопку ниже, чтобы посмотреть мои работы:",
        parse_mode="HTML",
        reply_markup=kb,
    )
