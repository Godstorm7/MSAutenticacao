import sqlite3


def get_db():
    conn = sqlite3.connect('auth.db')
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            "doc-number" TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            username TEXT NOT NULL,
            "full-name" TEXT NOT NULL,
            loggedin BOOLEAN NOT NULL,
            "created-at" TEXT NOT NULL,
            "updated-at" TEXT NOT NULL,

            failed_attempts INTEGER DEFAULT 0,
            last_failed_at TEXT,
            locked_until TEXT
        )
    """)
    conn.commit()
    conn.close()