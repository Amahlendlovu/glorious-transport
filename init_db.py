from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "database.db"

conn = sqlite3.connect(DATABASE_PATH)
cursor = conn.cursor()

cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        visitor_type TEXT,
        payment_method TEXT,
        paid INTEGER NOT NULL DEFAULT 0,
        arrived INTEGER NOT NULL DEFAULT 0
    )
    """
)

existing_columns = {row[1] for row in cursor.execute("PRAGMA table_info(bookings)").fetchall()}

if "visitor_type" not in existing_columns:
    cursor.execute("ALTER TABLE bookings ADD COLUMN visitor_type TEXT")

if "payment_method" not in existing_columns:
    cursor.execute("ALTER TABLE bookings ADD COLUMN payment_method TEXT")

conn.commit()
conn.close()

print(f"Database ready at {DATABASE_PATH}")