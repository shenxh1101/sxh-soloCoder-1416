from database import get_conn
from typing import List, Dict, Any, Optional
from datetime import datetime
from auth import get_user_name
from inspection import get_equipment_name


def get_all_work_orders(status: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()
    if status:
        cursor.execute(
            """SELECT wo.*, e.name as equipment_name
               FROM work_orders wo
               JOIN equipment e ON wo.equipment_id = e.id
               WHERE wo.status = ?
               ORDER BY
                 CASE wo.urgency WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                 wo.created_at DESC""",
            (status,)
        )
    else:
        cursor.execute(
            """SELECT wo.*, e.name as equipment_name
               FROM work_orders wo
               JOIN equipment e ON wo.equipment_id = e.id
               ORDER BY
                 CASE wo.urgency WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
                 wo.created_at DESC"""
        )
    rows = cursor.fetchall()
    result = []
    for row in rows:
        r = dict(row)
        r['creator_name'] = get_user_name(r['created_by'])
        r['assignee_name'] = get_user_name(r['assigned_to']) if r['assigned_to'] else '未分配'
        result.append(r)
    conn.close()
    return result


def get_work_order_by_id(order_id: int) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT wo.*, e.name as equipment_name
           FROM work_orders wo
           JOIN equipment e ON wo.equipment_id = e.id
           WHERE wo.id = ?""",
        (order_id,)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        r = dict(row)
        r['creator_name'] = get_user_name(r['created_by'])
        r['assignee_name'] = get_user_name(r['assigned_to']) if r['assigned_to'] else '未分配'
        return r
    return None


def assign_work_order(order_id: int, assigned_to: int) -> bool:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE work_orders SET assigned_to = ?, status = 'assigned' WHERE id = ? AND status IN ('pending', 'assigned')",
        (assigned_to, order_id)
    )
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


def start_work_order(order_id: int) -> bool:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE work_orders SET status = 'in_progress' WHERE id = ? AND status = 'assigned'",
        (order_id,)
    )
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


def complete_work_order(order_id: int, repair_note: str, downtime_hours: float,
                        completed_at: Optional[str] = None) -> bool:
    conn = get_conn()
    cursor = conn.cursor()
    if not completed_at:
        completed_at = datetime.now().isoformat()
    cursor.execute(
        """UPDATE work_orders SET status = 'completed', completed_at = ?,
           repair_note = ?, downtime_hours = ?
           WHERE id = ? AND status IN ('assigned', 'in_progress', 'completed')""",
        (completed_at, repair_note, downtime_hours, order_id)
    )
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


def update_work_order_downtime(order_id: int, downtime_hours: float) -> bool:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE work_orders SET downtime_hours = ? WHERE id = ?",
        (downtime_hours, order_id)
    )
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


def urgency_to_str(urgency: str) -> str:
    return {'high': '高', 'medium': '中', 'low': '低'}.get(urgency, urgency)


def status_to_str(status: str) -> str:
    return {
        'pending': '待分配',
        'assigned': '已分配',
        'in_progress': '维修中',
        'completed': '已完成'
    }.get(status, status)
