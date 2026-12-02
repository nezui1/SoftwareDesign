"""Постоянное хранение исходных данных и последнего расписания в SQLite."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path


def database_path() -> Path:
    return Path(os.environ.get("SCHEDULER_DB", "scheduler.sqlite3")).resolve()


def connect() -> sqlite3.Connection:
    path = database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS lessons (
            position INTEGER PRIMARY KEY, group_name TEXT NOT NULL,
            teacher TEXT NOT NULL, subject TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS slots (
            position INTEGER PRIMARY KEY, day TEXT NOT NULL,
            period INTEGER NOT NULL, room TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS schedule (
            position INTEGER PRIMARY KEY, day TEXT NOT NULL,
            period INTEGER NOT NULL, group_name TEXT NOT NULL,
            subject TEXT NOT NULL, teacher TEXT NOT NULL, room TEXT NOT NULL
        );
        """
    )
    return connection


def load() -> dict:
    with closing(connect()) as db:
        lessons = [
            {
                "group": row["group_name"],
                "teacher": row["teacher"],
                "subject": row["subject"],
            }
            for row in db.execute("SELECT * FROM lessons ORDER BY position")
        ]
        slots = [
            {"day": row["day"], "period": row["period"], "room": row["room"]}
            for row in db.execute("SELECT * FROM slots ORDER BY position")
        ]
        schedule = [
            {
                key: row[key]
                for key in ("day", "period", "group", "subject", "teacher", "room")
            }
            for row in db.execute(
                "SELECT day, period, group_name AS 'group', subject, teacher, room "
                "FROM schedule ORDER BY position"
            )
        ]
    return {"lessons": lessons, "slots": slots, "schedule": schedule}


def save(lessons: list[dict], slots: list[dict], schedule: list[dict]) -> None:
    with closing(connect()) as db, db:
        db.execute("DELETE FROM lessons")
        db.execute("DELETE FROM slots")
        db.execute("DELETE FROM schedule")
        db.executemany(
            "INSERT INTO lessons VALUES (?, ?, ?, ?)",
            [
                (i, item["group"], item["teacher"], item["subject"])
                for i, item in enumerate(lessons)
            ],
        )
        db.executemany(
            "INSERT INTO slots VALUES (?, ?, ?, ?)",
            [
                (i, item["day"], item["period"], item["room"])
                for i, item in enumerate(slots)
            ],
        )
        db.executemany(
            "INSERT INTO schedule VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    i,
                    item["day"],
                    item["period"],
                    item["group"],
                    item["subject"],
                    item["teacher"],
                    item["room"],
                )
                for i, item in enumerate(schedule)
            ],
        )
