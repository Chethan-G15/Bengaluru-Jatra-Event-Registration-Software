import sqlite3
import os
# database connection code 
# def get__db_connection():
#     conn = sqlite3.connect("events.db")
#     # Allows us to access database rows using column names instead of index numbers.
#      # Without row_factory: student[0]
#      # With row_factory: student["name"]
#     conn.row_factory = sqlite3.Row
#     return conn

def get__db_connection():

    print("Database location:", os.path.abspath("events.db"))

    conn = sqlite3.connect("events.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn

def create_tables():
    conn = get__db_connection()

    # Users Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            password TEXT NOT NULL,
            role TEXT DEFAULT 'user'
        )
    """)

     # Events Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            date TEXT NOT NULL,
            location TEXT NOT NULL,
            time_from TEXT NOT NULL,
            time_to TEXT NOT NULL
        )
    """)
    # Registrations Table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            event_id INTEGER,
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (event_id) REFERENCES events(id),
            UNIQUE(user_id, event_id)
        )
    """)
    conn.commit()
    conn.close()
