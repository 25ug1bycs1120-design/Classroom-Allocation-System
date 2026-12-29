import os
import sqlite3
from datetime import datetime
from typing import Optional

DATABASE_NAME = "classrooms.db"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, DATABASE_NAME)


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS allocations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                faculty_name TEXT NOT NULL,
                room_number TEXT NOT NULL,
                subject TEXT NOT NULL,
                time_slot TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Allocated', 'Released')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_allocations_status ON allocations(status)"
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_allocations_room ON allocations(room_number)"
        )


def parse_time_slot(time_slot: str) -> tuple[str, str]:
    parts = [part.strip() for part in time_slot.split("-")]
    if len(parts) != 2:
        raise ValueError("Time slot must use the format HH:MM-HH:MM.")
    try:
        start = datetime.strptime(parts[0], "%H:%M")
        end = datetime.strptime(parts[1], "%H:%M")
    except ValueError as exc:
        raise ValueError("Time slot must contain valid 24-hour times.") from exc
    if start >= end:
        raise ValueError("End time must be later than start time.")
    return parts[0], parts[1]


def time_slots_overlap(first: str, second: str) -> bool:
    first_start, first_end = parse_time_slot(first)
    second_start, second_end = parse_time_slot(second)
    first_start_dt = datetime.strptime(first_start, "%H:%M")
    first_end_dt = datetime.strptime(first_end, "%H:%M")
    second_start_dt = datetime.strptime(second_start, "%H:%M")
    second_end_dt = datetime.strptime(second_end, "%H:%M")
    return first_start_dt < second_end_dt and second_start_dt < first_end_dt


def find_conflict(
    room_number: str,
    faculty_name: str,
    time_slot: str,
    exclude_id: Optional[int] = None,
) -> Optional[str]:
    query = """
        SELECT id, faculty_name, room_number, time_slot
        FROM allocations
        WHERE status = 'Allocated'
    """
    params: list[object] = []
    if exclude_id is not None:
        query += " AND id != ?"
        params.append(exclude_id)

    with get_connection() as connection:
        rows = connection.execute(query, params).fetchall()

    normalized_room = room_number.strip().upper()
    normalized_faculty = faculty_name.strip().casefold()
    for row in rows:
        if not time_slots_overlap(time_slot, row["time_slot"]):
            continue
        if row["room_number"].strip().upper() == normalized_room:
            return (
                f"Room {room_number} is already allocated during {time_slot} "
                f"(allocation #{row['id']})."
            )
        if row["faculty_name"].strip().casefold() == normalized_faculty:
            return (
                f"{faculty_name} is already assigned to room {row['room_number']} "
                f"during {time_slot} (allocation #{row['id']})."
            )
    return None


def add_allocation(
    faculty_name: str,
    room_number: str,
    subject: str,
    time_slot: str,
    status: str = "Allocated",
) -> int:
    parse_time_slot(time_slot)
    conflict = find_conflict(room_number, faculty_name, time_slot)
    if conflict:
        raise ValueError(conflict)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        cursor = connection.execute(
            """
            INSERT INTO allocations
                (faculty_name, room_number, subject, time_slot, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                faculty_name.strip(),
                room_number.strip().upper(),
                subject.strip(),
                time_slot.strip(),
                status,
                now,
                now,
            ),
        )
        return int(cursor.lastrowid)


def get_allocation(allocation_id: int) -> Optional[sqlite3.Row]:
    with get_connection() as connection:
        return connection.execute(
            "SELECT * FROM allocations WHERE id = ?", (allocation_id,)
        ).fetchone()


def get_allocations() -> list[sqlite3.Row]:
    with get_connection() as connection:
        return connection.execute(
            "SELECT * FROM allocations ORDER BY created_at DESC, id DESC"
        ).fetchall()


def update_allocation(
    allocation_id: int,
    faculty_name: str,
    room_number: str,
    subject: str,
    time_slot: str,
    status: str,
) -> None:
    parse_time_slot(time_slot)
    conflict = find_conflict(
        room_number, faculty_name, time_slot, exclude_id=allocation_id
    )
    if status == "Allocated" and conflict:
        raise ValueError(conflict)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        cursor = connection.execute(
            """
            UPDATE allocations
            SET faculty_name = ?, room_number = ?, subject = ?, time_slot = ?,
                status = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                faculty_name.strip(),
                room_number.strip().upper(),
                subject.strip(),
                time_slot.strip(),
                status,
                now,
                allocation_id,
            ),
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Allocation #{allocation_id} does not exist.")


def delete_allocation(allocation_id: int) -> None:
    with get_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM allocations WHERE id = ?", (allocation_id,)
        )
        if cursor.rowcount == 0:
            raise LookupError(f"Allocation #{allocation_id} does not exist.")


def get_dashboard_counts() -> dict[str, int]:
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'Allocated' THEN 1 ELSE 0 END) AS allocated,
                SUM(CASE WHEN status = 'Released' THEN 1 ELSE 0 END) AS released
            FROM allocations
            """
        ).fetchone()
    return {
        "total": int(row["total"] or 0),
        "allocated": int(row["allocated"] or 0),
        "released": int(row["released"] or 0),
    }

