import aiosqlite
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "bot.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS work_days (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE,
                is_closed INTEGER DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS time_slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_day_id INTEGER NOT NULL,
                time TEXT NOT NULL,
                is_booked INTEGER DEFAULT 0,
                FOREIGN KEY (work_day_id) REFERENCES work_days(id) ON DELETE CASCADE
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                slot_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (slot_id) REFERENCES time_slots(id) ON DELETE CASCADE
            )
        """)
        await db.commit()


# ── Рабочие дни ──

async def add_work_day(date_str: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute("INSERT INTO work_days (date) VALUES (?)", (date_str,))
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def close_work_day(date_str: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE work_days SET is_closed = 1 WHERE date = ?", (date_str,))
        await db.execute("""
            UPDATE time_slots SET is_booked = 1
            WHERE work_day_id = (SELECT id FROM work_days WHERE date = ?)
        """, (date_str,))
        await db.commit()


async def get_available_dates() -> list[str]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT wd.date FROM work_days wd
            WHERE wd.is_closed = 0
            AND EXISTS (
                SELECT 1 FROM time_slots ts
                WHERE ts.work_day_id = wd.id AND ts.is_booked = 0
            )
            ORDER BY wd.date
        """)
        rows = await cursor.fetchall()
        return [row["date"] for row in rows]


async def get_all_work_days() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM work_days ORDER BY date"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


# ── Временные слоты ──

async def add_time_slot(date_str: str, time_str: str) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id FROM work_days WHERE date = ?", (date_str,)
        )
        row = await cursor.fetchone()
        if not row:
            return False
        existing = await db.execute(
            "SELECT id FROM time_slots WHERE work_day_id = ? AND time = ?",
            (row["id"], time_str)
        )
        if await existing.fetchone():
            return False
        await db.execute(
            "INSERT INTO time_slots (work_day_id, time) VALUES (?, ?)",
            (row["id"], time_str)
        )
        await db.commit()
        return True


async def get_available_slots(date_str: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT ts.id, ts.time FROM time_slots ts
            JOIN work_days wd ON ts.work_day_id = wd.id
            WHERE wd.date = ? AND ts.is_booked = 0 AND wd.is_closed = 0
            ORDER BY ts.time
        """, (date_str,))
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_all_slots(date_str: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT ts.id, ts.time, ts.is_booked FROM time_slots ts
            JOIN work_days wd ON ts.work_day_id = wd.id
            WHERE wd.date = ?
            ORDER BY ts.time
        """, (date_str,))
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def delete_time_slot(slot_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM time_slots WHERE id = ?", (slot_id,))
        await db.commit()


async def book_slot(slot_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE time_slots SET is_booked = 1 WHERE id = ?", (slot_id,)
        )
        await db.commit()


async def unbook_slot(slot_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE time_slots SET is_booked = 0 WHERE id = ?", (slot_id,)
        )
        await db.commit()


# ── Бронирования ──

async def create_booking(user_id: int, slot_id: int, name: str,
                         phone: str, date_str: str, time_str: str) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        await book_slot(slot_id)
        cursor = await db.execute("""
            INSERT INTO bookings (user_id, slot_id, name, phone, date, time)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, slot_id, name, phone, date_str, time_str))
        await db.commit()
        return cursor.lastrowid


async def get_user_booking(user_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT * FROM bookings WHERE user_id = ?
            ORDER BY date, time LIMIT 1
        """, (user_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def cancel_booking(booking_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM bookings WHERE id = ?", (booking_id,)
        )
        booking = await cursor.fetchone()
        if not booking:
            return None
        booking = dict(booking)
        await unbook_slot(booking["slot_id"])
        await db.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        await db.commit()
        return booking


async def get_bookings_by_date(date_str: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM bookings WHERE date = ? ORDER BY time",
            (date_str,)
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_all_active_bookings() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM bookings ORDER BY date, time"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
