import sqlite3
from pathlib import Path
from contextlib import contextmanager

from config import DATABASE_PATH


DB_PATH = Path(DATABASE_PATH)


@contextmanager
def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                language TEXT DEFAULT 'uz',
                balance INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_settings (
                user_id INTEGER PRIMARY KEY,
                target_lang TEXT DEFAULT 'uz',
                font_family TEXT DEFAULT 'WildWords',
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS works (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                type TEXT,
                description TEXT,
                cover_url TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS chapters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_id INTEGER,
                title TEXT,
                file_url TEXT,
                FOREIGN KEY (work_id) REFERENCES works(id)
            );

            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                amount INTEGER NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            );

            CREATE TABLE IF NOT EXISTS required_channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT NOT NULL,
                channel_url TEXT
            );

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
        """)


def get_user(user_id: int):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()


def create_user(user_id: int, username=None, full_name=None):
    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO users
            (user_id, username, full_name)
            VALUES (?, ?, ?)
        """, (user_id, username, full_name))

        conn.execute("""
            INSERT OR IGNORE INTO user_settings (user_id)
            VALUES (?)
        """, (user_id,))


def get_balance(user_id: int) -> int:
    user = get_user(user_id)
    return int(user["balance"]) if user else 0


def change_balance(user_id: int, amount: int, description=""):
    with get_connection() as conn:
        user = conn.execute(
            "SELECT balance FROM users WHERE user_id = ?",
            (user_id,)
        ).fetchone()

        if not user:
            return False

        new_balance = int(user["balance"]) + amount

        if new_balance < 0:
            return False

        conn.execute(
            "UPDATE users SET balance = ? WHERE user_id = ?",
            (new_balance, user_id)
        )

        conn.execute("""
            INSERT INTO transactions (user_id, amount, description)
            VALUES (?, ?, ?)
        """, (user_id, amount, description))

        return True


def get_user_count() -> int:
    with get_connection() as conn:
        result = conn.execute(
            "SELECT COUNT(*) AS total FROM users"
        ).fetchone()

        return int(result["total"])
