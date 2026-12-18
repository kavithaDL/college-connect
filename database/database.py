
import sqlite3
from pathlib import Path

# Get the correct database location
DATABASE_PATH = Path(__file__).resolve().parent / "database.db"


def get_db_connection():
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=10
    )
    connection.row_factory = sqlite3.Row
    return connection


def create_tables():
    connection = get_db_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                usn TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT,
                date TEXT,
                venue TEXT,
                description TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS internships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT,
                duration TEXT,
                skills TEXT,
                stipend TEXT,
                application_link TEXT,
                description TEXT
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS event_registrations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_name TEXT NOT NULL,
                student_name TEXT NOT NULL,
                usn TEXT NOT NULL,
                email TEXT NOT NULL
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                message TEXT,
                date TEXT
            )
        """)

        connection.commit()

    finally:
        connection.close()
