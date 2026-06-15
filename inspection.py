from database import get_conn
from typing import List, Dict, Any, Tuple
from datetime import datetime


def get_all_equipment() -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, category, location, next_inspection_date FROM equipment ORDER BY category, id")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_equipment_by_category(category: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, category, location, next_inspection_date FROM equipment WHERE category = ? ORDER BY id",
        (category,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_inspection_items(equipment_id: int) -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, item_name, unit, min_value, max_value, description FROM inspection_items WHERE equipment_id = ? ORDER BY id",
        (equipment_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def check_value_normal(item: Dict[str, Any], value: float) -> bool:
    return item['min_value'] <= value <= item['max_value']


def save_inspection_record(equipment_id: int, user_id: int, item_id: int,
                           measured_value: float, is_normal: bool, remark: str = "") -> int:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO inspection_records
           (equipment_id, user_id, item_id, measured_value, is_normal, remark)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (equipment_id, user_id, item_id, measured_value, is_normal, remark)
    )
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def create_work_order(equipment_id: int, description: str, urgency: str,
                      created_by: int) -> int:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO work_orders (equipment_id, description, urgency, created_by, status)
           VALUES (?, ?, ?, ?, 'pending')""",
        (equipment_id, description, urgency, created_by)
    )
    order_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return order_id


def get_equipment_name(equipment_id: int) -> str:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM equipment WHERE id = ?", (equipment_id,))
    row = cursor.fetchone()
    conn.close()
    return row['name'] if row else '未知设备'


def get_equipment_categories() -> List[str]:
    return ['空压机', '传送带', '离心泵', '冷却塔', '配电柜']
