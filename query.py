from database import get_conn
from typing import List, Dict, Any, Optional
from auth import get_user_name
from inspection import get_equipment_name
from workorder import urgency_to_str, status_to_str


def query_inspection_records(equipment_id: Optional[int] = None,
                              start_date: Optional[str] = None,
                              end_date: Optional[str] = None,
                              only_abnormal: bool = False) -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()

    where_clauses = []
    params = []

    if equipment_id:
        where_clauses.append("ir.equipment_id = ?")
        params.append(equipment_id)
    if start_date:
        where_clauses.append("ir.inspection_time >= ?")
        params.append(start_date)
    if end_date:
        where_clauses.append("ir.inspection_time <= ?")
        params.append(end_date + " 23:59:59")
    if only_abnormal:
        where_clauses.append("ir.is_normal = 0")

    where_sql = (" WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    cursor.execute(f"""
        SELECT ir.*, e.name as equipment_name, ii.item_name, ii.unit,
               ii.min_value, ii.max_value, u.real_name as user_name
        FROM inspection_records ir
        JOIN equipment e ON ir.equipment_id = e.id
        JOIN inspection_items ii ON ir.item_id = ii.id
        JOIN users u ON ir.user_id = u.id
        {where_sql}
        ORDER BY ir.inspection_time DESC
    """, params)

    rows = cursor.fetchall()
    result = []
    for row in rows:
        r = dict(row)
        r['status_text'] = '正常' if r['is_normal'] else '异常'
        result.append(r)
    conn.close()
    return result


def query_work_orders(equipment_id: Optional[int] = None,
                      start_date: Optional[str] = None,
                      end_date: Optional[str] = None,
                      status: Optional[str] = None,
                      urgency: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()

    where_clauses = []
    params = []

    if equipment_id:
        where_clauses.append("wo.equipment_id = ?")
        params.append(equipment_id)
    if start_date:
        where_clauses.append("wo.created_at >= ?")
        params.append(start_date)
    if end_date:
        where_clauses.append("wo.created_at <= ?")
        params.append(end_date + " 23:59:59")
    if status:
        where_clauses.append("wo.status = ?")
        params.append(status)
    if urgency:
        where_clauses.append("wo.urgency = ?")
        params.append(urgency)

    where_sql = (" WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    cursor.execute(f"""
        SELECT wo.*, e.name as equipment_name
        FROM work_orders wo
        JOIN equipment e ON wo.equipment_id = e.id
        {where_sql}
        ORDER BY
            CASE wo.urgency WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END,
            wo.created_at DESC
    """, params)

    rows = cursor.fetchall()
    result = []
    for row in rows:
        r = dict(row)
        r['creator_name'] = get_user_name(r['created_by'])
        r['assignee_name'] = get_user_name(r['assigned_to']) if r['assigned_to'] else '未分配'
        r['urgency_text'] = urgency_to_str(r['urgency'])
        r['status_text'] = status_to_str(r['status'])
        result.append(r)
    conn.close()
    return result
