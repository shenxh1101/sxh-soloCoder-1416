import os
import sys
from datetime import datetime, date, timedelta
from database import init_db, seed_data, get_upcoming_inspections, set_next_inspection_date
from auth import login, get_all_repair_users
from inspection import (
    get_all_equipment, get_equipment_by_category, get_inspection_items,
    check_value_normal, save_inspection_record, create_work_order,
    get_equipment_name, get_equipment_categories
)
from workorder import (
    get_all_work_orders, get_work_order_by_id, assign_work_order,
    start_work_order, complete_work_order, urgency_to_str, status_to_str
)
from report import get_equipment_report, get_summary_report
from query import query_inspection_records, query_work_orders
from exporter import (
    export_inspection_records, export_work_orders, export_report, get_export_dir
)


class EquipmentManagementSystem:
    def __init__(self):
        self.current_user = None

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_header(self, title: str):
        self.clear_screen()
        width = 70
        print("=" * width)
        print(f"{title:^{width}}")
        print("=" * width)
        if self.current_user:
            role_text = "维修主管" if self.current_user['role'] == 'supervisor' else "点检员"
            print(f"当前用户: {self.current_user['real_name']} ({role_text})")
            print("-" * width)

    def input_choice(self, prompt: str, valid_range: range = None, choices: list = None) -> str:
        while True:
            try:
                val = input(prompt).strip()
                if not val:
                    print("输入不能为空，请重新输入。")
                    continue
                if valid_range and val.isdigit():
                    if int(val) in valid_range:
                        return val
                    else:
                        print(f"请输入 {valid_range.start}-{valid_range.stop - 1} 之间的数字。")
                        continue
                if choices and val not in choices:
                    print(f"请输入以下选项之一: {', '.join(choices)}")
                    continue
                if valid_range and not val.isdigit():
                    print("请输入有效的数字。")
                    continue
                return val
            except (KeyboardInterrupt, EOFError):
                print("\n已取消输入。")
                return None

    def input_date(self, prompt: str, allow_empty: bool = False) -> str:
        while True:
            val = input(prompt).strip()
            if allow_empty and not val:
                return ""
            try:
                datetime.strptime(val, "%Y-%m-%d")
                return val
            except ValueError:
                print("日期格式错误，请使用 YYYY-MM-DD 格式。")

    def input_float(self, prompt: str) -> float:
        while True:
            try:
                val = input(prompt).strip()
                return float(val)
            except ValueError:
                print("请输入有效的数字。")

    def check_reminders(self):
        upcoming = get_upcoming_inspections(3)
        if upcoming:
            width = 70
            print("!" * width)
            print(f"{'【点检到期提醒】':^{width}}")
            print("!" * width)
            print(f"以下设备将在未来3天内需要点检：\n")
            print(f"{'设备名称':<16} {'类别':<8} {'位置':<12} {'下次点检日期':<14}")
            print("-" * 55)
            for eq in upcoming:
                print(f"{eq['name']:<16} {eq['category']:<8} {eq.get('location',''):<12} {eq['next_inspection_date']:<14}")
            print("\n" + "!" * width)
            input("\n按回车键继续...")

    def do_login(self):
        self.print_header("设备点检与维修工单管理系统 - 用户登录")
        while True:
            username = input("请输入用户名: ").strip()
            if not username:
                continue
            password = input("请输入密码: ").strip()
            if not password:
                continue
            user = login(username, password)
            if user:
                self.current_user = user
                print(f"\n登录成功！欢迎，{user['real_name']}")
                input("按回车键继续...")
                return True
            else:
                print("用户名或密码错误，请重试。")
                again = input("是否重新登录？(y/n): ").strip().lower()
                if again != 'y':
                    return False

    def show_main_menu(self):
        self.print_header("设备点检与维修工单管理系统 - 主菜单")
        is_supervisor = self.current_user['role'] == 'supervisor'

        print("1. 执行设备点检")
        print("2. 查看点检记录")
        print("3. 维修工单管理")
        if is_supervisor:
            print("4. 设备运行报告")
            print("5. 设定点检日期")
            print("6. 数据导出")
        print("0. 退出登录")
        print()
        max_choice = 6 if is_supervisor else 3
        choice = self.input_choice(f"请选择操作 [0-{max_choice}]: ", range(max_choice + 1))
        return choice

    def do_inspection(self):
        self.print_header("执行设备点检")
        categories = get_equipment_categories()
        print("设备类别列表:")
        for i, cat in enumerate(categories, 1):
            count = len(get_equipment_by_category(cat))
            print(f"  {i}. {cat} ({count}台)")
        print(f"  {len(categories) + 1}. 显示全部设备")
        print()
        cat_choice = self.input_choice(f"请选择设备类别 [1-{len(categories) + 1}]: ",
                                        range(1, len(categories) + 2))
        if cat_choice is None:
            return

        if int(cat_choice) == len(categories) + 1:
            equipments = get_all_equipment()
        else:
            equipments = get_equipment_by_category(categories[int(cat_choice) - 1])

        if not equipments:
            print("该类别下暂无设备。")
            input("按回车键继续...")
            return

        print(f"\n设备列表 (共{len(equipments)}台):")
        print(f"{'序号':<5} {'设备名称':<16} {'类别':<8} {'位置':<12} {'下次点检日期':<14}")
        print("-" * 60)
        for i, eq in enumerate(equipments, 1):
            print(f"{i:<5} {eq['name']:<16} {eq['category']:<8} {eq.get('location',''):<12} {eq.get('next_inspection_date','未设定'):<14}")

        idx_choice = self.input_choice(f"\n请选择设备编号 [1-{len(equipments)}], 0返回: ", range(len(equipments) + 1))
        if idx_choice is None or int(idx_choice) == 0:
            return

        selected_eq = equipments[int(idx_choice) - 1]
        items = get_inspection_items(selected_eq['id'])

        self.print_header(f"设备点检 - {selected_eq['name']} ({selected_eq['category']})")
        print(f"设备位置: {selected_eq.get('location', '未指定')}")
        print(f"点检项共 {len(items)} 项:\n")

        abnormal_items = []
        for item in items:
            unit_str = f"({item['unit']})" if item['unit'] else ""
            print(f"【{item['item_name']}】{unit_str}")
            print(f"  正常范围: {item['min_value']} ~ {item['max_value']}")
            print(f"  说明: {item['description']}")

            while True:
                try:
                    measured = input(f"  请输入实测值: ").strip()
                    measured_val = float(measured)
                    break
                except ValueError:
                    print("  请输入有效的数字。")

            is_normal = check_value_normal(item, measured_val)
            status_text = "✓ 正常" if is_normal else "✗ 异常"
            print(f"  判定结果: {status_text}\n")

            remark = ""
            if not is_normal:
                remark = input("  请输入异常备注（可留空）: ").strip()

            save_inspection_record(
                selected_eq['id'], self.current_user['id'],
                item['id'], measured_val, is_normal, remark
            )

            if not is_normal:
                abnormal_items.append((item, measured_val, remark))

        if abnormal_items:
            print(f"\n点检完成！发现 {len(abnormal_items)} 项异常，正在自动创建维修工单...\n")
            for item, val, remark in abnormal_items:
                desc = f"{item['item_name']}异常: 实测值 {val}{item['unit'] or ''}, 正常范围 {item['min_value']}~{item['max_value']}"
                if remark:
                    desc += f"。备注: {remark}"

                deviation = abs(val - (item['min_value'] + item['max_value']) / 2)
                range_size = item['max_value'] - item['min_value']
                if range_size > 0 and deviation > range_size * 0.5:
                    urgency = 'high'
                elif range_size > 0 and deviation > range_size * 0.25:
                    urgency = 'medium'
                else:
                    urgency = 'low'

                order_id = create_work_order(selected_eq['id'], desc, urgency, self.current_user['id'])
                print(f"  已创建工单 #{order_id}: {desc}")
                print(f"  紧急程度: {urgency_to_str(urgency)}")
        else:
            print("\n点检完成！所有项目均正常。")

        input("\n按回车键返回主菜单...")

    def view_inspection_records(self):
        self.print_header("查看点检记录")
        print("查询条件（留空表示不限制）:")
        equipments = get_all_equipment()
        print(f"\n设备列表 (共{len(equipments)}台):")
        print(f"{'序号':<5} {'设备名称':<16} {'类别':<8}")
        print("-" * 35)
        for i, eq in enumerate(equipments, 1):
            print(f"{i:<5} {eq['name']:<16} {eq['category']:<8}")
        print()

        eq_choice = self.input_choice(f"选择设备 [1-{len(equipments)}], 0=全部: ", range(len(equipments) + 1))
        if eq_choice is None:
            return
        eq_id = equipments[int(eq_choice) - 1]['id'] if int(eq_choice) != 0 else None

        start_date = self.input_date("开始日期 (YYYY-MM-DD, 留空不限): ", allow_empty=True)
        end_date = self.input_date("结束日期 (YYYY-MM-DD, 留空不限): ", allow_empty=True)
        only_abnormal = input("只显示异常记录？(y/n, 默认n): ").strip().lower() == 'y'

        records = query_inspection_records(eq_id, start_date or None, end_date or None, only_abnormal)
        self.print_header("点检记录查询结果")
        if not records:
            print("未找到符合条件的记录。")
        else:
            print(f"共找到 {len(records)} 条记录:\n")
            print(f"{'ID':<5} {'设备名称':<14} {'点检项':<12} {'实测值':<8} {'范围':<14} {'状态':<6} {'点检人':<8} {'点检时间':<20}")
            print("-" * 95)
            for rec in records[:50]:
                normal_range = f"{rec['min_value']}~{rec['max_value']}"
                print(f"{rec['id']:<5} {rec['equipment_name']:<14} {rec['item_name']:<12} "
                      f"{rec['measured_value']:<8} {normal_range:<14} {rec['status_text']:<6} "
                      f"{rec['user_name']:<8} {rec['inspection_time']:<20}")
            if len(records) > 50:
                print(f"\n... 仅显示前50条，共{len(records)}条记录")

        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y' and records:
            filename = f"inspection_records_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_inspection_records(records, filepath)
            print(f"已导出到: {filepath}")

        input("\n按回车键返回...")

    def manage_work_orders(self):
        is_supervisor = self.current_user['role'] == 'supervisor'
        while True:
            self.print_header("维修工单管理")
            print("1. 查看所有工单")
            print("2. 按状态筛选工单")
            print("3. 查看工单详情")
            if is_supervisor:
                print("4. 分配维修人")
                print("5. 开始维修")
                print("6. 完成维修并填写记录")
            print("7. 按条件查询工单")
            print("0. 返回主菜单")
            print()
            max_c = 7
            choice = self.input_choice(f"请选择操作 [0-{max_c}]: ", range(max_c + 1))
            if choice is None or choice == '0':
                return

            if choice == '1':
                self._list_work_orders(None)
            elif choice == '2':
                print("\n状态选项: pending=待分配, assigned=已分配, in_progress=维修中, completed=已完成")
                status = input("请输入状态: ").strip()
                self._list_work_orders(status)
            elif choice == '3':
                self._view_work_order_detail()
            elif choice == '4' and is_supervisor:
                self._assign_work_order()
            elif choice == '5' and is_supervisor:
                self._start_work_order()
            elif choice == '6' and is_supervisor:
                self._complete_work_order()
            elif choice == '7':
                self._query_work_orders()

    def _list_work_orders(self, status_filter=None):
        self.print_header(f"维修工单列表 - {status_to_str(status_filter) if status_filter else '全部'}")
        orders = get_all_work_orders(status_filter)
        if not orders:
            print("暂无工单记录。")
            input("按回车键继续...")
            return
        print(f"共 {len(orders)} 条工单:\n")
        print(f"{'工单号':<8} {'设备名称':<14} {'紧急程度':<8} {'状态':<8} {'创建人':<8} {'维修人':<8} {'创建时间':<20}")
        print("-" * 85)
        for wo in orders[:30]:
            print(f"{wo['id']:<8} {wo['equipment_name']:<14} {urgency_to_str(wo['urgency']):<8} "
                  f"{status_to_str(wo['status']):<8} {wo['creator_name']:<8} {wo['assignee_name']:<8} "
                  f"{wo['created_at']:<20}")
        if len(orders) > 30:
            print(f"\n... 仅显示前30条，共{len(orders)}条")
        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y':
            filename = f"work_orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_work_orders(orders, filepath)
            print(f"已导出到: {filepath}")
        input("\n按回车键继续...")

    def _view_work_order_detail(self):
        order_id = self.input_choice("请输入工单号: ")
        if not order_id or not order_id.isdigit():
            return
        order = get_work_order_by_id(int(order_id))
        if not order:
            print("未找到该工单。")
            input("按回车键继续...")
            return
        self.print_header(f"工单详情 #{order['id']}")
        print(f"设备名称:    {order['equipment_name']}")
        print(f"异常描述:    {order['description']}")
        print(f"紧急程度:    {urgency_to_str(order['urgency'])}")
        print(f"工单状态:    {status_to_str(order['status'])}")
        print(f"创建人:      {order['creator_name']}")
        print(f"维修人:      {order['assignee_name']}")
        print(f"创建时间:    {order['created_at']}")
        print(f"完成时间:    {order.get('completed_at', '未完成')}")
        print(f"停机时长:    {order.get('downtime_hours', 0)} 小时")
        print(f"维修备注:    {order.get('repair_note', '无')}")
        input("\n按回车键继续...")

    def _assign_work_order(self):
        order_id = self.input_choice("请输入要分配的工单号: ")
        if not order_id or not order_id.isdigit():
            return
        order = get_work_order_by_id(int(order_id))
        if not order:
            print("未找到该工单。")
            input("按回车键继续...")
            return
        if order['status'] not in ('pending', 'assigned'):
            print(f"当前工单状态为「{status_to_str(order['status'])}」，无法分配。")
            input("按回车键继续...")
            return

        users = get_all_repair_users()
        print("\n维修人员列表:")
        for i, u in enumerate(users, 1):
            print(f"  {i}. {u['real_name']} ({u['username']})")
        user_choice = self.input_choice(f"请选择维修人 [1-{len(users)}]: ", range(1, len(users) + 1))
        if user_choice is None:
            return
        selected_user = users[int(user_choice) - 1]
        if assign_work_order(int(order_id), selected_user['id']):
            print(f"已成功分配给 {selected_user['real_name']}")
        else:
            print("分配失败。")
        input("按回车键继续...")

    def _start_work_order(self):
        order_id = self.input_choice("请输入要开始维修的工单号: ")
        if not order_id or not order_id.isdigit():
            return
        if start_work_order(int(order_id)):
            print("已将工单状态更新为「维修中」。")
        else:
            print("更新失败，请确认工单状态为「已分配」。")
        input("按回车键继续...")

    def _complete_work_order(self):
        order_id = self.input_choice("请输入要完成的工单号: ")
        if not order_id or not order_id.isdigit():
            return
        order = get_work_order_by_id(int(order_id))
        if not order:
            print("未找到该工单。")
            input("按回车键继续...")
            return
        if order['status'] == 'completed':
            print("该工单已完成。")
            input("按回车键继续...")
            return

        repair_note = input("请输入维修备注: ").strip()
        downtime = self.input_float("请输入故障停机时长（小时）: ")
        if complete_work_order(int(order_id), repair_note, downtime):
            print("维修已完成，工单已关闭。")
        else:
            print("更新失败。")
        input("按回车键继续...")

    def _query_work_orders(self):
        self.print_header("工单条件查询")
        print("查询条件（留空表示不限制）:\n")
        equipments = get_all_equipment()
        print(f"设备列表:")
        for i, eq in enumerate(equipments, 1):
            print(f"  {i}. {eq['name']}")
        eq_choice = self.input_choice(f"\n选择设备 [1-{len(equipments)}], 0=全部: ", range(len(equipments) + 1))
        if eq_choice is None:
            return
        eq_id = equipments[int(eq_choice) - 1]['id'] if int(eq_choice) != 0 else None

        start_date = self.input_date("开始日期 (YYYY-MM-DD, 留空不限): ", allow_empty=True)
        end_date = self.input_date("结束日期 (YYYY-MM-DD, 留空不限): ", allow_empty=True)
        status = input("状态 (pending/assigned/in_progress/completed, 留空不限): ").strip() or None
        urgency = input("紧急程度 (high/medium/low, 留空不限): ").strip() or None

        orders = query_work_orders(eq_id, start_date or None, end_date or None, status, urgency)
        self.print_header("工单查询结果")
        if not orders:
            print("未找到符合条件的工单。")
        else:
            print(f"共找到 {len(orders)} 条工单:\n")
            print(f"{'工单号':<8} {'设备名称':<14} {'紧急程度':<8} {'状态':<8} {'创建人':<8} {'维修人':<8} {'创建时间':<20}")
            print("-" * 85)
            for wo in orders[:50]:
                print(f"{wo['id']:<8} {wo['equipment_name']:<14} {wo['urgency_text']:<8} "
                      f"{wo['status_text']:<8} {wo['creator_name']:<8} {wo['assignee_name']:<8} "
                      f"{wo['created_at']:<20}")
            if len(orders) > 50:
                print(f"\n... 仅显示前50条，共{len(orders)}条")

        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y' and orders:
            filename = f"work_orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_work_orders(orders, filepath)
            print(f"已导出到: {filepath}")

        input("\n按回车键继续...")

    def show_report(self):
        self.print_header("设备运行报告")
        print("报告统计范围（留空表示全部）:")
        start_date = self.input_date("开始日期 (YYYY-MM-DD, 留空不限): ", allow_empty=True)
        end_date = self.input_date("结束日期 (YYYY-MM-DD, 留空不限): ", allow_empty=True)

        equipments = get_all_equipment()
        print(f"\n设备列表:")
        for i, eq in enumerate(equipments, 1):
            print(f"  {i}. {eq['name']} ({eq['category']})")
        print(f"  {len(equipments) + 1}. 全部设备")
        eq_choice = self.input_choice(f"选择设备 [1-{len(equipments) + 1}]: ", range(1, len(equipments) + 2))
        if eq_choice is None:
            return
        eq_id = equipments[int(eq_choice) - 1]['id'] if int(eq_choice) != len(equipments) + 1 else None

        reports = get_equipment_report(eq_id, start_date or None, end_date or None)
        summary = get_summary_report(start_date or None, end_date or None)

        self.print_header("设备运行报告")
        print(f"统计范围: {start_date or '不限'} 至 {end_date or '不限'}\n")

        print("【整体汇总】")
        print(f"  设备总数:        {summary['total_equipment']}")
        print(f"  总点检次数:      {summary['total_inspections']}")
        print(f"  异常次数:        {summary['total_abnormal']}")
        print(f"  总体故障率:      {summary['overall_failure_rate']:.2f}%")
        print(f"  总停机时长:      {summary['total_downtime_hours']:.2f} 小时")
        print(f"  平均修复时间:    {summary['avg_repair_hours']:.2f} 小时\n")

        if summary.get('by_category'):
            print("【按类别统计】")
            print(f"  {'类别':<8} {'设备数':<6} {'点检次数':<10} {'异常次数':<8} {'故障率(%)':<10} {'停机时长(h)':<12} {'平均修复(h)':<12}")
            print("  " + "-" * 70)
            for cat, data in summary['by_category'].items():
                print(f"  {cat:<8} {data['equipment_count']:<6} {data['total_inspections']:<10} "
                      f"{data['abnormal_count']:<8} {data['failure_rate']:<10.2f} "
                      f"{data['total_downtime_hours']:<12.2f} {data['avg_repair_hours']:<12.2f}")
            print()

        print("【单设备明细】")
        print(f"  {'设备名称':<16} {'类别':<8} {'点检':<6} {'异常':<6} {'故障率(%)':<10} {'完工单':<6} {'平均修复(h)':<12} {'停机时长(h)':<12}")
        print("  " + "-" * 80)
        for r in reports:
            print(f"  {r['equipment_name']:<16} {r['category']:<8} {r['total_inspections']:<6} "
                  f"{r['abnormal_count']:<6} {r['failure_rate']:<10.2f} {r['completed_orders']:<6} "
                  f"{r['avg_repair_hours']:<12.2f} {r['total_downtime_hours']:<12.2f}")

        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y':
            filename = f"equipment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_report(reports, summary, filepath)
            print(f"已导出到: {filepath}")

        input("\n按回车键返回...")

    def set_inspection_schedule(self):
        self.print_header("设定设备点检日期")
        equipments = get_all_equipment()
        print(f"设备列表 (共{len(equipments)}台):")
        print(f"{'序号':<5} {'设备名称':<16} {'类别':<8} {'位置':<12} {'当前点检日期':<14}")
        print("-" * 65)
        for i, eq in enumerate(equipments, 1):
            print(f"{i:<5} {eq['name']:<16} {eq['category']:<8} {eq.get('location',''):<12} "
                  f"{eq.get('next_inspection_date','未设定'):<14}")

        print()
        print("批量设定选项:")
        print(f"  {len(equipments) + 1}. 按每月N日批量设定")
        print()
        choice = self.input_choice(f"请选择 [1-{len(equipments) + 1}], 0返回: ", range(len(equipments) + 2))
        if choice is None or choice == '0':
            return

        if int(choice) == len(equipments) + 1:
            while True:
                try:
                    day = int(input("请输入每月点检日 (1-28): "))
                    if 1 <= day <= 28:
                        break
                    print("请输入1-28之间的数字。")
                except ValueError:
                    print("请输入有效的数字。")

            today = date.today()
            for eq in equipments:
                try:
                    next_date = today.replace(day=day)
                    if next_date <= today:
                        if today.month == 12:
                            next_date = next_date.replace(year=today.year + 1, month=1)
                        else:
                            next_date = next_date.replace(month=today.month + 1)
                    set_next_inspection_date(eq['id'], next_date.isoformat())
                except ValueError:
                    pass
            print(f"已将所有设备的下次点检日期设定为每月{day}日。")
        else:
            selected = equipments[int(choice) - 1]
            print(f"\n已选择: {selected['name']}")
            print("日期格式示例: 2026-06-20, 2026-07-01")
            next_date = self.input_date("请输入下次点检日期 (YYYY-MM-DD): ")
            if next_date:
                set_next_inspection_date(selected['id'], next_date)
                print(f"已设定 {selected['name']} 的下次点检日期为 {next_date}")

        input("\n按回车键返回...")

    def do_export_menu(self):
        self.print_header("数据导出")
        print("1. 导出点检记录")
        print("2. 导出维修工单")
        print("3. 导出设备运行报告")
        print("0. 返回主菜单")
        print()
        choice = self.input_choice("请选择 [0-3]: ", range(4))
        if choice is None or choice == '0':
            return

        if choice == '1':
            self.view_inspection_records()
        elif choice == '2':
            self._query_work_orders()
        elif choice == '3':
            self.show_report()

    def run(self):
        init_db()
        seed_data()

        self.clear_screen()
        self.check_reminders()

        while True:
            if not self.current_user:
                if not self.do_login():
                    print("\n再见！")
                    sys.exit(0)
            try:
                choice = self.show_main_menu()
                if choice is None or choice == '0':
                    self.current_user = None
                    self.clear_screen()
                    continue
                if choice == '1':
                    self.do_inspection()
                elif choice == '2':
                    self.view_inspection_records()
                elif choice == '3':
                    self.manage_work_orders()
                elif choice == '4' and self.current_user['role'] == 'supervisor':
                    self.show_report()
                elif choice == '5' and self.current_user['role'] == 'supervisor':
                    self.set_inspection_schedule()
                elif choice == '6' and self.current_user['role'] == 'supervisor':
                    self.do_export_menu()
            except (KeyboardInterrupt, EOFError):
                print("\n\n程序已退出。")
                sys.exit(0)


def main():
    app = EquipmentManagementSystem()
    app.run()


if __name__ == '__main__':
    main()
