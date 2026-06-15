from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from typing import List, Dict, Any
from datetime import datetime
import os


def _style_header(ws, columns_count: int):
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    for col in range(1, columns_count + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border


def _style_data(ws, start_row: int, end_row: int, columns_count: int):
    center_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    for row in range(start_row, end_row + 1):
        for col in range(1, columns_count + 1):
            cell = ws.cell(row=row, column=col)
            cell.alignment = center_align
            cell.border = thin_border


def export_inspection_records(records: List[Dict[str, Any]], output_path: str) -> str:
    wb = Workbook()
    ws = wb.active
    ws.title = "点检记录"

    headers = ["ID", "设备名称", "点检项", "单位", "实测值", "正常范围", "状态", "点检人", "点检时间", "备注"]
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)

    for row_idx, rec in enumerate(records, 2):
        normal_range = f"{rec['min_value']} ~ {rec['max_value']}"
        ws.cell(row=row_idx, column=1, value=rec['id'])
        ws.cell(row=row_idx, column=2, value=rec['equipment_name'])
        ws.cell(row=row_idx, column=3, value=rec['item_name'])
        ws.cell(row=row_idx, column=4, value=rec['unit'])
        ws.cell(row=row_idx, column=5, value=rec['measured_value'])
        ws.cell(row=row_idx, column=6, value=normal_range)
        ws.cell(row=row_idx, column=7, value=rec['status_text'])
        ws.cell(row=row_idx, column=8, value=rec['user_name'])
        ws.cell(row=row_idx, column=9, value=rec['inspection_time'])
        ws.cell(row=row_idx, column=10, value=rec.get('remark', ''))

    _style_header(ws, len(headers))
    _style_data(ws, 2, len(records) + 1, len(headers))

    column_widths = [8, 18, 15, 8, 10, 14, 8, 12, 22, 20]
    for i, width in enumerate(column_widths, 1):
        ws.column_dimensions[chr(64 + i)].width = width

    wb.save(output_path)
    return output_path


def export_work_orders(orders: List[Dict[str, Any]], output_path: str) -> str:
    wb = Workbook()
    ws = wb.active
    ws.title = "维修工单"

    headers = ["工单号", "设备名称", "异常描述", "紧急程度", "状态",
               "创建人", "维修人", "创建时间", "完成时间", "停机时长(小时)", "维修备注"]
    for col, header in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=header)

    for row_idx, order in enumerate(orders, 2):
        ws.cell(row=row_idx, column=1, value=order['id'])
        ws.cell(row=row_idx, column=2, value=order['equipment_name'])
        ws.cell(row=row_idx, column=3, value=order['description'])
        ws.cell(row=row_idx, column=4, value=order['urgency_text'])
        ws.cell(row=row_idx, column=5, value=order['status_text'])
        ws.cell(row=row_idx, column=6, value=order['creator_name'])
        ws.cell(row=row_idx, column=7, value=order['assignee_name'])
        ws.cell(row=row_idx, column=8, value=order['created_at'])
        ws.cell(row=row_idx, column=9, value=order.get('completed_at', ''))
        ws.cell(row=row_idx, column=10, value=order.get('downtime_hours', 0))
        ws.cell(row=row_idx, column=11, value=order.get('repair_note', ''))

    _style_header(ws, len(headers))
    _style_data(ws, 2, len(orders) + 1, len(headers))

    column_widths = [10, 18, 30, 10, 10, 12, 12, 22, 22, 14, 25]
    for i, width in enumerate(column_widths, 1):
        ws.column_dimensions[chr(64 + i)].width = width

    wb.save(output_path)
    return output_path


def export_report(report_data: List[Dict[str, Any]], summary: Dict[str, Any],
                  output_path: str) -> str:
    wb = Workbook()

    ws_summary = wb.active
    ws_summary.title = "汇总报告"
    summary_headers = ["统计项目", "数值"]
    for col, header in enumerate(summary_headers, 1):
        ws_summary.cell(row=1, column=col, value=header)

    summary_rows = [
        ("设备总数", summary['total_equipment']),
        ("总点检次数(整次)", summary['total_inspections']),
        ("故障次数(含异常的点检)", summary['total_abnormal']),
        ("总体故障率(%)", f"{summary['overall_failure_rate']:.2f}"),
        ("总停机时长(小时)", f"{summary['total_downtime_hours']:.2f}"),
        ("平均修复时间(小时)", f"{summary['avg_repair_hours']:.2f}"),
        ("统计口径", "一台设备完成一轮点检计1次"),
    ]
    for row_idx, (k, v) in enumerate(summary_rows, 2):
        ws_summary.cell(row=row_idx, column=1, value=k)
        ws_summary.cell(row=row_idx, column=2, value=v)

    if summary.get('by_category'):
        ws_summary.cell(row=10, column=1, value="按类别统计:")
        cat_headers = ["类别", "设备数", "点检次数(整次)", "故障次数", "故障率(%)", "停机时长(小时)", "平均修复(小时)"]
        for col, header in enumerate(cat_headers, 1):
            ws_summary.cell(row=11, column=col, value=header)
        row_idx = 12
        for cat, data in summary['by_category'].items():
            ws_summary.cell(row=row_idx, column=1, value=cat)
            ws_summary.cell(row=row_idx, column=2, value=data['equipment_count'])
            ws_summary.cell(row=row_idx, column=3, value=data['total_inspections'])
            ws_summary.cell(row=row_idx, column=4, value=data['abnormal_count'])
            ws_summary.cell(row=row_idx, column=5, value=f"{data['failure_rate']:.2f}")
            ws_summary.cell(row=row_idx, column=6, value=f"{data['total_downtime_hours']:.2f}")
            ws_summary.cell(row=row_idx, column=7, value=f"{data['avg_repair_hours']:.2f}")
            row_idx += 1

    _style_header(ws_summary, 2)
    _style_data(ws_summary, 2, len(summary_rows) + 1, 2)
    ws_summary.column_dimensions['A'].width = 28
    ws_summary.column_dimensions['B'].width = 28

    ws_detail = wb.create_sheet("设备明细")
    detail_headers = ["设备名称", "类别", "点检次数(整次)", "故障次数", "故障率(%)",
                      "完工单数", "平均修复(小时)", "总停机时长(小时)"]
    for col, header in enumerate(detail_headers, 1):
        ws_detail.cell(row=1, column=col, value=header)

    for row_idx, r in enumerate(report_data, 2):
        ws_detail.cell(row=row_idx, column=1, value=r['equipment_name'])
        ws_detail.cell(row=row_idx, column=2, value=r['category'])
        ws_detail.cell(row=row_idx, column=3, value=r['total_inspections'])
        ws_detail.cell(row=row_idx, column=4, value=r['abnormal_count'])
        ws_detail.cell(row=row_idx, column=5, value=f"{r['failure_rate']:.2f}")
        ws_detail.cell(row=row_idx, column=6, value=r['completed_orders'])
        ws_detail.cell(row=row_idx, column=7, value=f"{r['avg_repair_hours']:.2f}")
        ws_detail.cell(row=row_idx, column=8, value=f"{r['total_downtime_hours']:.2f}")

    _style_header(ws_detail, len(detail_headers))
    _style_data(ws_detail, 2, len(report_data) + 1, len(detail_headers))

    column_widths = [20, 12, 12, 12, 12, 12, 15, 18]
    for i, width in enumerate(column_widths, 1):
        ws_detail.column_dimensions[chr(64 + i)].width = width

    wb.save(output_path)
    return output_path


def get_export_dir() -> str:
    export_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")
    os.makedirs(export_dir, exist_ok=True)
    return export_dir
