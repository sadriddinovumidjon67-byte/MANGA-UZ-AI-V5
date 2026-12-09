import sqlite3
from pathlib import Path
from contextlib import contextmanager

from config import DATABASE_PATH


DB_PATH = Path(DATABASE_PATH)


def init_db():
    """Ma'lumotlar bazasini yaratish."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                language TEXT DEFAULT 'uz',
                balance INTEGER DEFAULT 0,
                is_admin INTEGER DEFAULT 0,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                cleanup_quality TEXT DEFAULT 'medium',
                font_family TEXT DEFAULT 'default',
                extra_settings TEXT DEFAULT '{}',
                FOREIGN KEY(user_id)
                    REFERENCES users(user_id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS works (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                work_type TEXT NOT NULL,
                cover_url TEXT DEFAULT '',
                rating REAL DEFAULT 0,
                is_published INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS chapters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                content_url TEXT DEFAULT '',
                chapter_number REAL DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(work_id)
                    REFERENCES works(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                description TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id)
                    REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS required_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT NOT NULL UNIQUE,
                title TEXT DEFAULT '',
                invite_link TEXT DEFAULT '',
                is_active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                setting_key TEXT PRIMARY KEY,
                setting_value TEXT DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_chapters_work
            ON chapters(work_id);

            CREATE INDEX IF NOT EXISTS idx_transactions_user
            ON transactions(user_id);
        """)

    print("Database tayyor.")


@contextmanager
def get_connection():
    """SQLite ulanishini boshqarish."""

    conn = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_user(user_id: int):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()


def create_user(
    user_id: int,
    username: str = "",
    full_name: str = ""
):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO users (
                user_id,
                username,
                full_name
            )
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name
        """, (user_id, username, full_name))

        conn.execute("""
            INSERT OR IGNORE INTO user_settings (user_id)
            VALUES (?)
        """, (user_id,))


def get_balance(user_id: int) -> int:
    user = get_user(user_id)

    if user is None:
        return 0

    return int(user["balance"])


def change_balance(
    user_id: int,
    amount: int,
    description: str = ""
):
    with get_connection() as conn:
        user = conn.execute(
            "SELECT user_id FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()

        if user is None:
            raise ValueError("Foydalanuvchi topilmadi.")

        if amount < 0:
            current = conn.execute(
                "SELECT balance FROM users WHERE user_id = ?",
                (user_id,)
            ).fetchone()["balance"]

            if current + amount < 0:
                raise ValueError("Balans yetarli emas.")

        conn.execute("""
            UPDATE users
            SET balance = balance + ?
            WHERE user_id = ?
        """, (amount, user_id))

        conn.execute("""
            INSERT INTO transactions (
                user_id,
                amount,
                description
            )
            VALUES (?, ?, ?)
        """, (user_id, amount, description))


def get_user_count() -> int:
    with get_connection() as conn:
        result = conn.execute(
            "SELECT COUNT(*) AS total FROM users"
        ).fetchone()

        return int(result["total"])
