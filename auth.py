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


def get_all_repairmen() -> list:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, username, real_name, role FROM users WHERE role = 'repairman' ORDER BY id"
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


def get_user_role(user_id: int) -> str:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT role FROM users WHERE id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row['role'] if row else ''


def role_to_text(role_code: str) -> str:
    return {
        'inspector': '点检员',
        'repairman': '维修人员',
        'supervisor': '维修主管',
    }.get(role_code, role_code)


def is_repair_or_supervisor(role: str) -> bool:
    return role in ('repairman', 'supervisor')


def is_supervisor(role: str) -> bool:
    return role == 'supervisor'
