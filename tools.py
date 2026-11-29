import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "tasks.db"


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal TEXT,
                title TEXT NOT NULL,
                priority TEXT DEFAULT 'medium',
                day INTEGER,
                status TEXT DEFAULT 'pending'
            )
        """)


def create_task(title: str, priority: str = "medium", day: int = 1, goal: str = "") -> dict:
    """Create a new task and save it to the database.

    Args:
        title: Short description of the task.
        priority: One of 'high', 'medium', 'low'.
        day: Day number in the plan (1-based).
        goal: The overall goal this task belongs to.
    """
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (goal, title, priority, day) VALUES (?, ?, ?, ?)",
            (goal, title, priority, day),
        )
        return {"id": cur.lastrowid, "title": title, "priority": priority,
                "day": day, "status": "pending"}


def get_tasks(status: str = "all") -> dict:
    """List saved tasks.

    Args:
        status: 'pending', 'completed', or 'all'.
    """
    query = "SELECT * FROM tasks"
    params = ()
    if status in ("pending", "completed"):
        query += " WHERE status = ?"
        params = (status,)
    query += " ORDER BY day, id"
    with _conn() as conn:
        rows = [dict(r) for r in conn.execute(query, params)]
    return {"total_tasks": len(rows), "tasks": rows}


def complete_task(task_id: int) -> dict:
    """Mark a task as completed.

    Args:
        task_id: The id of the task to complete.
    """
    with _conn() as conn:
        cur = conn.execute(
            "UPDATE tasks SET status = 'completed' WHERE id = ?", (task_id,)
        )
        if cur.rowcount == 0:
            return {"error": f"No task with id {task_id}"}
    return {"id": task_id, "status": "completed"}


init_db()