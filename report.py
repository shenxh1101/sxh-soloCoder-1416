from database import get_conn
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from inspection import get_equipment_name


def get_equipment_report(equipment_id: Optional[int] = None,
                         start_date: Optional[str] = None,
                         end_date: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()

    where_conditions = []
    params = []

    if equipment_id:
        where_conditions.append("e.id = ?")
        params.append(equipment_id)

    if start_date:
        where_conditions.append("ir.inspection_time >= ?")
        params.append(start_date)

    if end_date:
        where_conditions.append("ir.inspection_time <= ?")
        params.append(end_date + " 23:59:59")

    where_clause = (" WHERE " + " AND ".join(where_conditions)) if where_conditions else ""

    cursor.execute(f"""
        SELECT
            e.id as equipment_id,
            e.name as equipment_name,
            e.category as category,
            COUNT(DISTINCT ir.id) as total_inspections,
            COUNT(DISTINCT CASE WHEN ir.is_normal = 0 THEN ir.id END) as abnormal_count
        FROM equipment e
        LEFT JOIN inspection_records ir ON e.id = ir.equipment_id
        {where_clause}
        GROUP BY e.id, e.name, e.category
        ORDER BY e.category, e.name
    """, params)

    rows = cursor.fetchall()
    report = []
    for row in rows:
        r = dict(row)
        total = r['total_inspections']
        abnormal = r['abnormal_count']
        r['failure_rate'] = (abnormal / total * 100) if total > 0 else 0.0

        wo_where = ["wo.equipment_id = ?"]
        wo_params = [r['equipment_id']]
        if start_date:
            wo_where.append("wo.created_at >= ?")
            wo_params.append(start_date)
        if end_date:
            wo_where.append("wo.created_at <= ?")
            wo_params.append(end_date + " 23:59:59")

        cursor.execute(f"""
            SELECT wo.created_at, wo.completed_at, wo.downtime_hours, wo.status
            FROM work_orders wo
            WHERE {' AND '.join(wo_where)}
        """, wo_params)

        wo_rows = cursor.fetchall()
        total_downtime = 0.0
        repair_times = []
        completed_count = 0
        for wo in wo_rows:
            total_downtime += wo['downtime_hours'] or 0
            if wo['status'] == 'completed' and wo['created_at'] and wo['completed_at']:
                try:
                    created = datetime.fromisoformat(wo['created_at'])
                    completed = datetime.fromisoformat(wo['completed_at'])
                    hours = (completed - created).total_seconds() / 3600
                    repair_times.append(hours)
                    completed_count += 1
                except (ValueError, TypeError):
                    pass

        r['avg_repair_hours'] = (sum(repair_times) / len(repair_times)) if repair_times else 0.0
        r['total_downtime_hours'] = total_downtime
        r['completed_orders'] = completed_count
        report.append(r)

    conn.close()
    return report


def get_summary_report(start_date: Optional[str] = None,
                       end_date: Optional[str] = None) -> Dict[str, Any]:
    reports = get_equipment_report(None, start_date, end_date)
    total_inspections = sum(r['total_inspections'] for r in reports)
    total_abnormal = sum(r['abnormal_count'] for r in reports)
    total_downtime = sum(r['total_downtime_hours'] for r in reports)
    all_repair_hours = []
    for r in reports:
        if r['avg_repair_hours'] > 0 and r['completed_orders'] > 0:
            all_repair_hours.extend([r['avg_repair_hours']] * r['completed_orders'])
    avg_repair = (sum(all_repair_hours) / len(all_repair_hours)) if all_repair_hours else 0.0
    return {
        'total_equipment': len(reports),
        'total_inspections': total_inspections,
        'total_abnormal': total_abnormal,
        'overall_failure_rate': (total_abnormal / total_inspections * 100) if total_inspections > 0 else 0.0,
        'total_downtime_hours': total_downtime,
        'avg_repair_hours': avg_repair,
        'by_category': _group_by_category(reports)
    }


def _group_by_category(reports: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    categories = {}
    for r in reports:
        cat = r['category']
        if cat not in categories:
            categories[cat] = {
                'count': 0, 'total_inspections': 0, 'abnormal_count': 0,
                'total_downtime_hours': 0.0, 'repair_times': [], 'completed_orders': 0
            }
        categories[cat]['count'] += 1
        categories[cat]['total_inspections'] += r['total_inspections']
        categories[cat]['abnormal_count'] += r['abnormal_count']
        categories[cat]['total_downtime_hours'] += r['total_downtime_hours']
        categories[cat]['completed_orders'] += r['completed_orders']
        if r['avg_repair_hours'] > 0 and r['completed_orders'] > 0:
            categories[cat]['repair_times'].extend([r['avg_repair_hours']] * r['completed_orders'])

    result = {}
    for cat, data in categories.items():
        ti = data['total_inspections']
        ac = data['abnormal_count']
        rt = data['repair_times']
        result[cat] = {
            'equipment_count': data['count'],
            'total_inspections': ti,
            'abnormal_count': ac,
            'failure_rate': (ac / ti * 100) if ti > 0 else 0.0,
            'total_downtime_hours': data['total_downtime_hours'],
            'avg_repair_hours': (sum(rt) / len(rt)) if rt else 0.0
        }
    return result
