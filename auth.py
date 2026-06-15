from database import get_conn
from typing import Optional, Dict, Any


def login(username: str, password: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, role, real_name FROM users WHERE username = ? AND password = ?",
        (username, password)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def get_all_repair_users() -> list:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, real_name FROM users WHERE role = 'supervisor' ORDER BY id"
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_user_name(user_id: int) -> str:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT real_name FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row['real_name'] if row else '未知'
