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


def create_inspection_batch(equipment_id: int, user_id: int,
                            has_abnormal: bool = False, remark: str = "",
                            inspection_time: str = None) -> int:
    conn = get_conn()
    cursor = conn.cursor()
    if not inspection_time:
        inspection_time = datetime.now().isoformat()
    cursor.execute(
        """INSERT INTO inspection_batches
           (equipment_id, user_id, inspection_time, has_abnormal, remark)
           VALUES (?, ?, ?, ?, ?)""",
        (equipment_id, user_id, inspection_time, 1 if has_abnormal else 0, remark)
    )
    batch_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return batch_id


def update_batch_has_abnormal(batch_id: int, has_abnormal: bool):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE inspection_batches SET has_abnormal = ? WHERE id = ?",
        (1 if has_abnormal else 0, batch_id)
    )
    conn.commit()
    conn.close()


def save_inspection_record(batch_id: int, equipment_id: int, user_id: int,
                           item_id: int, measured_value: float,
                           is_normal: bool, remark: str = "",
                           inspection_time: str = None) -> int:
    conn = get_conn()
    cursor = conn.cursor()
    if not inspection_time:
        inspection_time = datetime.now().isoformat()
    cursor.execute(
        """INSERT INTO inspection_records
           (batch_id, equipment_id, user_id, item_id, measured_value,
            is_normal, remark, inspection_time)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (batch_id, equipment_id, user_id, item_id, measured_value,
         is_normal, remark, inspection_time)
    )
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def create_work_order(equipment_id: int, description: str, urgency: str,
                      created_by: int, created_at: str = None) -> int:
    conn = get_conn()
    cursor = conn.cursor()
    if not created_at:
        created_at = datetime.now().isoformat()
    cursor.execute(
        """INSERT INTO work_orders
           (equipment_id, description, urgency, created_by, status, created_at)
           VALUES (?, ?, ?, ?, 'pending', ?)""",
        (equipment_id, description, urgency, created_by, created_at)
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
