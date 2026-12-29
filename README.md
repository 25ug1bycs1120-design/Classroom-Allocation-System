# Classroom Allocation System

A complete Streamlit application for creating, viewing, searching, filtering, editing, deleting, and monitoring classroom allocations.

## Features

- SQLite persistence using the exact database filename `classrooms.db`
- Dashboard metrics and allocation status chart
- Add, edit, and delete allocation records
- Search by faculty, room, subject, and time slot
- Filter by allocation status
- Conflict prevention for overlapping room and faculty bookings
- Released allocations do not block future bookings
- Input validation and clear success/error messages
- Automatic database and table creation

## Time Slot Format

Use 24-hour `HH:MM-HH:MM` format, for example `09:00-10:30`. Start time must be earlier than end time. Endpoints do not overlap: `09:00-10:00` and `10:00-11:00` are valid together.

## Setup

1. Install Python 3.10 or newer.
2. Open this project in VS Code.
3. Open a terminal in the project folder.
4. Install dependencies:

   ```powershell
   py -m pip install -r requirements.txt
   ```

5. Run the application:

   ```powershell
   py -m streamlit run app.py
   ```

6. Open the local URL shown in the terminal, normally `http://localhost:8501`.

The database is created automatically in the project folder as `classrooms.db`.

## Project Files

- `app.py` - Streamlit user interface
- `database.py` - SQLite schema, CRUD, validation support, and conflict checks
- `classrooms.db` - persistent SQLite database
- `requirements.txt` - Python dependencies
- `prompts_used.txt` - assessment prompt record
- `screenshots/` - application screenshots

## Conflict Rules

An allocation is considered active only while its status is `Allocated`. The system rejects a new or edited active allocation when either:

- the selected room is already allocated at an overlapping time, or
- the faculty is already assigned elsewhere at an overlapping time.

Changing an allocation to `Released` removes it from conflict checks. Releasing a record also permits a later booking in the same room/time.

