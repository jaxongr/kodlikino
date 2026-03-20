import aiosqlite
import os
from config import DB_PATH
from datetime import datetime


async def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                full_name TEXT,
                username TEXT,
                joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
                is_banned INTEGER DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                file_id TEXT,
                file_type TEXT DEFAULT 'video',
                caption TEXT,
                added_by INTEGER,
                added_at TEXT DEFAULT CURRENT_TIMESTAMP,
                views INTEGER DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                plan TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                requested_at TEXT DEFAULT CURRENT_TIMESTAMP,
                approved_at TEXT,
                expires_at TEXT,
                approved_by INTEGER,
                receipt_file_id TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id INTEGER NOT NULL,
                channel_url TEXT NOT NULL,
                title TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                movie_code TEXT,
                watched_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


# ===== USERS =====

async def add_user(user_id: int, full_name: str, username: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, full_name, username) VALUES (?, ?, ?)",
            (user_id, full_name, username)
        )
        await db.commit()


async def get_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return await cursor.fetchone()


async def get_all_users():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM users ORDER BY joined_at DESC")
        return await cursor.fetchall()


async def get_users_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        row = await cursor.fetchone()
        return row[0]


async def ban_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_banned = 1 WHERE user_id = ?", (user_id,))
        await db.commit()


async def unban_user(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_banned = 0 WHERE user_id = ?", (user_id,))
        await db.commit()


async def is_banned(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT is_banned FROM users WHERE user_id = ?", (user_id,))
        row = await cursor.fetchone()
        return row[0] == 1 if row else False


# ===== MOVIES =====

async def add_movie(code: str, title: str, file_id: str, file_type: str, caption: str, added_by: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO movies (code, title, file_id, file_type, caption, added_by) VALUES (?, ?, ?, ?, ?, ?)",
            (code, title, file_id, file_type, caption, added_by)
        )
        await db.commit()


async def get_movie(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM movies WHERE code = ?", (code,))
        return await cursor.fetchone()


async def get_all_movies():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM movies ORDER BY added_at DESC")
        return await cursor.fetchall()


async def get_movies_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM movies")
        row = await cursor.fetchone()
        return row[0]


async def delete_movie(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM movies WHERE code = ?", (code,))
        await db.commit()


async def search_movies(query: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM movies WHERE title LIKE ? OR code LIKE ? ORDER BY added_at DESC",
            (f"%{query}%", f"%{query}%")
        )
        return await cursor.fetchall()


async def increment_views(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE movies SET views = views + 1 WHERE code = ?", (code,))
        await db.commit()


async def get_top_movies(limit: int = 10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM movies ORDER BY views DESC LIMIT ?", (limit,))
        return await cursor.fetchall()


# ===== SUBSCRIPTIONS =====

async def create_subscription(user_id: int, plan: str, receipt_file_id: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO subscriptions (user_id, plan, receipt_file_id) VALUES (?, ?, ?)",
            (user_id, plan, receipt_file_id)
        )
        await db.commit()


async def get_pending_subscriptions():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM subscriptions WHERE status = 'pending' ORDER BY requested_at DESC"
        )
        return await cursor.fetchall()


async def approve_subscription(sub_id: int, admin_id: int, days: int = 30):
    expires = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    from datetime import timedelta
    expires_at = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE subscriptions SET status = 'approved', approved_at = ?, expires_at = ?, approved_by = ? WHERE id = ?",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), expires_at, admin_id, sub_id)
        )
        await db.commit()


async def reject_subscription(sub_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE subscriptions SET status = 'rejected' WHERE id = ?", (sub_id,)
        )
        await db.commit()


async def get_user_subscription(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM subscriptions WHERE user_id = ? AND status = 'approved' AND expires_at > ? ORDER BY expires_at DESC LIMIT 1",
            (user_id, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        return await cursor.fetchone()


async def get_subscription_by_id(sub_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM subscriptions WHERE id = ?", (sub_id,))
        return await cursor.fetchone()


async def get_active_subs_count():
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "SELECT COUNT(*) FROM subscriptions WHERE status = 'approved' AND expires_at > ?",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),)
        )
        row = await cursor.fetchone()
        return row[0]


# ===== CHANNELS =====

async def add_channel(channel_id: int, channel_url: str, title: str = None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO channels (channel_id, channel_url, title) VALUES (?, ?, ?)",
            (channel_id, channel_url, title)
        )
        await db.commit()


async def get_channels():
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM channels")
        return await cursor.fetchall()


async def remove_channel(channel_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM channels WHERE channel_id = ?", (channel_id,))
        await db.commit()


# ===== STATS =====

async def add_stat(user_id: int, movie_code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO stats (user_id, movie_code) VALUES (?, ?)",
            (user_id, movie_code)
        )
        await db.commit()


async def get_today_views():
    async with aiosqlite.connect(DB_PATH) as db:
        today = datetime.now().strftime("%Y-%m-%d")
        cursor = await db.execute(
            "SELECT COUNT(*) FROM stats WHERE watched_at LIKE ?", (f"{today}%",)
        )
        row = await cursor.fetchone()
        return row[0]
