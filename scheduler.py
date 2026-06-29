from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from database import get_all_active_bookings

scheduler = AsyncIOScheduler()


async def send_reminder(bot, user_id: int, time_str: str):
    try:
        await bot.send_message(
            user_id,
            f"💅 <b>Напоминание!</b>\n\n"
            f"Напоминаем, что вы записаны на наращивание ресниц "
            f"завтра в <b>{time_str}</b>.\n"
            f"Ждём вас ❤️",
            parse_mode="HTML"
        )
    except Exception:
        pass


def schedule_reminder(bot, booking_id: int, user_id: int,
                      date_str: str, time_str: str):
    dt = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    remind_at = dt - timedelta(hours=24)

    if remind_at <= datetime.now():
        return

    job_id = f"reminder_{booking_id}"
    scheduler.add_job(
        send_reminder,
        "date",
        run_date=remind_at,
        args=[bot, user_id, time_str],
        id=job_id,
        replace_existing=True,
    )


def remove_reminder(booking_id: int):
    job_id = f"reminder_{booking_id}"
    try:
        scheduler.remove_job(job_id)
    except Exception:
        pass


async def restore_reminders(bot):
    bookings = await get_all_active_bookings()
    for b in bookings:
        schedule_reminder(bot, b["id"], b["user_id"], b["date"], b["time"])
