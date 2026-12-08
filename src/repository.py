from database import get_connection, init_db


def create_task(filename: str, prompt: str, task_type: str, status: str) -> int:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO tasks (filename, prompt, task_type, status)
            VALUES (?, ?, ?, ?)
            """,
            (filename, prompt, task_type, status),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def log_audit_event(task_id: int | None, event_type: str, outcome: str, details: str) -> int:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO audit_logs (task_id, event_type, outcome, details)
            VALUES (?, ?, ?, ?)
            """,
            (task_id, event_type, outcome, details),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def list_tasks() -> list[dict]:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM tasks ORDER BY id DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def list_audit_logs(task_id: int | None = None) -> list[dict]:
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if task_id is not None:
            cursor.execute(
                "SELECT * FROM audit_logs WHERE task_id = ? ORDER BY id ASC",
                (task_id,),
            )
        else:
            cursor.execute("SELECT * FROM audit_logs ORDER BY id DESC")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    new_task_id = create_task(
        filename="pump_inspection.pdf",
        prompt="Summarize this inspection report",
        task_type="document_analysis",
        status="pending_approval",
    )
    log_audit_event(
        task_id=new_task_id,
        event_type="approval_gate",
        outcome="pending_approval",
        details="Human approval required before generate_approval_note",
    )
    print("Saved Tasks:", list_tasks())
    print("Audit Logs:", list_audit_logs(new_task_id))