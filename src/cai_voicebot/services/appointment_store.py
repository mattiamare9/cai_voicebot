import json
import os
import uuid

import psycopg2
import psycopg2.extras

from cai_voicebot.models.appointment import Appointment

_DSN = os.environ.get(
    "DATABASE_URL",
    "postgresql://voicebot:voicebot@db:5432/voicebot",
)


def _conn() -> psycopg2.extensions.connection:
    conn = psycopg2.connect(_DSN, cursor_factory=psycopg2.extras.RealDictCursor)
    with conn.cursor() as cur:
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                booking_id   TEXT PRIMARY KEY,
                office       TEXT NOT NULL,
                citizen_name TEXT NOT NULL,
                date         TEXT NOT NULL,
                time         TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS call_logs (
                call_id    TEXT PRIMARY KEY,
                updated_at TIMESTAMP DEFAULT NOW(),
                messages   TEXT NOT NULL DEFAULT '[]'
            )
            """
        )
    conn.commit()
    return conn


def _row_to_appt(row: dict) -> Appointment:
    return Appointment(
        booking_id=row["booking_id"],
        office=row["office"],
        citizen_name=row["citizen_name"],
        date=row["date"],
        time=row["time"],
    )


def book(office: str, citizen_name: str, date: str, time: str) -> Appointment:
    booking_id = str(uuid.uuid4())[:8].upper()
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO appointments (booking_id, office, citizen_name, date, time) VALUES (%s, %s, %s, %s, %s)",
                (booking_id, office, citizen_name, date, time),
            )
    return Appointment(booking_id=booking_id, office=office, citizen_name=citizen_name, date=date, time=time)


def get(booking_id: str) -> Appointment | None:
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM appointments WHERE booking_id = %s", (booking_id.upper(),)
            )
            row = cur.fetchone()
    return _row_to_appt(row) if row else None


def all_appointments() -> list[Appointment]:
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM appointments ORDER BY date, time")
            rows = cur.fetchall()
    return [_row_to_appt(r) for r in rows]


def upsert_call_log(call_id: str, messages: list[dict]) -> None:
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO call_logs (call_id, updated_at, messages)
                VALUES (%s, NOW(), %s)
                ON CONFLICT (call_id) DO UPDATE
                    SET updated_at = NOW(), messages = EXCLUDED.messages
                """,
                (call_id, json.dumps(messages, ensure_ascii=False)),
            )


def wipe_appointments() -> None:
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM appointments")


def wipe_call_logs() -> None:
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM call_logs")


def list_call_logs() -> list[dict]:
    with _conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT call_id, updated_at, messages FROM call_logs ORDER BY updated_at DESC"
            )
            rows = cur.fetchall()
    return [
        {
            "call_id": r["call_id"],
            "updated_at": r["updated_at"].isoformat() if r["updated_at"] else None,
            "messages": json.loads(r["messages"]),
        }
        for r in rows
    ]
