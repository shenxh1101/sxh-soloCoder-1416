import os
import sys
from datetime import datetime, date, timedelta
from database import init_db, seed_data, get_upcoming_inspections, set_next_inspection_date
from auth import (
    login, get_all_repairmen, role_to_text,
    is_repair_or_supervisor, is_supervisor
)
from inspection import (
    get_all_equipment, get_equipment_by_category, get_inspection_items,
    check_value_normal, save_inspection_record, create_work_order,
    get_equipment_name, get_equipment_categories,
    create_inspection_batch, update_batch_has_abnormal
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
        width = 72
        print("=" * width)
        print(f"{title:^{width}}")
        print("=" * width)
        if self.current_user:
            role_text = role_to_text(self.current_user['role'])
            print(f"当前用户: {self.current_user['real_name']} | 角色: {role_text}")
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
                        if valid_range:
                            start = valid_range.start
                            stop = valid_range.stop - 1
                            print(f"请输入 {start}-{stop} 之间的数字。")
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

    def input_datetime(self, prompt: str, allow_empty: bool = False) -> str:
        while True:
            val = input(prompt).strip()
            if allow_empty and not val:
                return ""
            try:
                if len(val) == 10:
                    val_full = val + " 17:00:00"
                    datetime.strptime(val_full, "%Y-%m-%d %H:%M:%S")
                    return datetime.strptime(val_full, "%Y-%m-%d %H:%M:%S").isoformat()
                else:
                    datetime.strptime(val, "%Y-%m-%d %H:%M:%S")
                    return datetime.strptime(val, "%Y-%m-%d %H:%M:%S").isoformat()
            except ValueError:
                print("时间格式错误，请使用 YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS 格式。")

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
            width = 72
            print("!" * width)
            print(f"{'【点检到期提醒】':^{width}}")
            print("!" * width)
            print(f"以下设备将在未来3天内需要点检：\n")
            print(f"{'设备名称':<16} {'类别':<8} {'位置':<14} {'下次点检日期':<16}")
            print("-" * 58)
            for eq in upcoming:
                print(f"{eq['name']:<16} {eq['category']:<8} {eq.get('location',''):<14} {eq['next_inspection_date']:<16}")
            print("\n" + "!" * width)
            try:
                input("\n按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass

    def do_login(self):
        self.print_header("设备点检与维修工单管理系统 - 用户登录")
        print("  默认账号:")
        print("    点检员:   inspector01 / 123456 (张点检)")
        print("              inspector02 / 123456 (李点检)")
        print("    维修人员: repair01    / 123456 (赵维修)")
        print("              repair02    / 123456 (钱维修)")
        print("    维修主管: supervisor01/ 123456 (王主管)")
        print("-" * 72)
        while True:
            username = input("\n请输入用户名: ").strip()
            if not username:
                continue
            password = input("请输入密码: ").strip()
            if not password:
                continue
            user = login(username, password)
            if user:
                self.current_user = user
                print(f"\n✅ 登录成功！欢迎，{user['real_name']}（{role_to_text(user['role'])}）")
                try:
                    input("按回车键继续...")
                except (KeyboardInterrupt, EOFError):
                    pass
                return True
            else:
                print("❌ 用户名或密码错误，请重试。")
                again = input("是否重新登录？(y/n): ").strip().lower()
                if again != 'y':
                    return False

    def show_main_menu(self):
        self.print_header("设备点检与维修工单管理系统 - 主菜单")
        role = self.current_user['role']

        menu_items = []
        menu_items.append(("1", "执行设备点检", True))
        menu_items.append(("2", "查看点检记录", True))
        menu_items.append(("3", "维修工单管理", True))
        menu_items.append(("4", "设备运行报告", is_supervisor(role)))
        menu_items.append(("5", "设定点检日期", is_supervisor(role)))
        menu_items.append(("6", "数据导出", is_supervisor(role)))
        menu_items.append(("0", "退出登录", True))

        for num, text, enabled in menu_items:
            if enabled:
                print(f"{num}. {text}")
            else:
                print(f"{num}. {text}  【无权限】")
        print()
        max_choice = 6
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
        print(f"{'序号':<5} {'设备名称':<16} {'类别':<8} {'位置':<14} {'下次点检日期':<16}")
        print("-" * 62)
        for i, eq in enumerate(equipments, 1):
            print(f"{i:<5} {eq['name']:<16} {eq['category']:<8} {eq.get('location',''):<14} {eq.get('next_inspection_date','未设定'):<16}")

        idx_choice = self.input_choice(f"\n请选择设备编号 [1-{len(equipments)}], 0返回: ", range(len(equipments) + 1))
        if idx_choice is None or int(idx_choice) == 0:
            return

        selected_eq = equipments[int(idx_choice) - 1]
        items = get_inspection_items(selected_eq['id'])

        self.print_header(f"设备点检 - {selected_eq['name']} ({selected_eq['category']})")
        print(f"设备位置: {selected_eq.get('location', '未指定')}")
        print(f"点检项共 {len(items)} 项，完成后将计为 1 次点检。\n")

        batch_id = create_inspection_batch(selected_eq['id'], self.current_user['id'], False, "")
        abnormal_items = []

        for idx, item in enumerate(items, 1):
            unit_str = f"({item['unit']})" if item['unit'] else ""
            print(f"[{idx}/{len(items)}] 【{item['item_name']}】{unit_str}")
            print(f"  正常范围: {item['min_value']} ~ {item['max_value']}")
            print(f"  说明: {item['description']}")

            while True:
                try:
                    measured = input("  请输入实测值: ").strip()
                    measured_val = float(measured)
                    break
                except ValueError:
                    print("  请输入有效的数字。")

            is_normal = check_value_normal(item, measured_val)
            status_text = "✅ 正常" if is_normal else "❌ 异常"
            print(f"  判定结果: {status_text}\n")

            remark = ""
            if not is_normal:
                remark = input("  请输入异常备注（可留空）: ").strip()

            save_inspection_record(
                batch_id, selected_eq['id'], self.current_user['id'],
                item['id'], measured_val, is_normal, remark
            )

            if not is_normal:
                abnormal_items.append((item, measured_val, remark))

        has_abnormal = len(abnormal_items) > 0
        if has_abnormal:
            update_batch_has_abnormal(batch_id, True)
            print(f"🔍 本次点检完成！记录为 1 次点检，发现 {len(abnormal_items)} 项异常，正在自动创建维修工单...\n")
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
                print(f"  📝 已创建工单 #{order_id}")
                print(f"     异常描述: {desc}")
                print(f"     紧急程度: {urgency_to_str(urgency)}\n")
        else:
            print("✅ 本次点检完成！记录为 1 次点检，所有项目均正常。")

        try:
            input("\n按回车键返回主菜单...")
        except (KeyboardInterrupt, EOFError):
            pass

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
            print(f"共找到 {len(records)} 条明细记录:\n")
            print(f"{'ID':<5} {'设备名称':<14} {'点检项':<12} {'实测值':<8} {'范围':<14} {'状态':<6} {'点检人':<8} {'点检时间':<22}")
            print("-" * 97)
            for rec in records[:50]:
                normal_range = f"{rec['min_value']}~{rec['max_value']}"
                print(f"{rec['id']:<5} {rec['equipment_name']:<14} {rec['item_name']:<12} "
                      f"{rec['measured_value']:<8} {normal_range:<14} {rec['status_text']:<6} "
                      f"{rec['user_name']:<8} {rec['inspection_time']:<22}")
            if len(records) > 50:
                print(f"\n... 仅显示前50条，共{len(records)}条记录")

        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y' and records:
            filename = f"inspection_records_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_inspection_records(records, filepath)
            print(f"✅ 已导出到: {filepath}")

        try:
            input("\n按回车键返回...")
        except (KeyboardInterrupt, EOFError):
            pass

    def manage_work_orders(self):
        role = self.current_user['role']
        can_assign = is_supervisor(role)
        can_handle = is_repair_or_supervisor(role)
        while True:
            self.print_header("维修工单管理")
            print("1. 查看所有工单")
            print("2. 按状态筛选工单")
            print("3. 查看工单详情")
            if can_assign:
                print("4. 分配维修人  (主管权限)")
            else:
                print("4. 分配维修人  【无权限】")
            if can_handle:
                print("5. 开始维修")
                print("6. 完成维修并填写记录")
            else:
                print("5. 开始维修    【无权限】")
                print("6. 完成维修    【无权限】")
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
            elif choice == '4':
                if not can_assign:
                    print("❌ 您没有分配工单的权限，请联系维修主管。")
                    try:
                        input("按回车键继续...")
                    except (KeyboardInterrupt, EOFError):
                        pass
                    continue
                self._assign_work_order()
            elif choice == '5':
                if not can_handle:
                    print("❌ 您没有处理工单的权限。")
                    try:
                        input("按回车键继续...")
                    except (KeyboardInterrupt, EOFError):
                        pass
                    continue
                self._start_work_order()
            elif choice == '6':
                if not can_handle:
                    print("❌ 您没有处理工单的权限。")
                    try:
                        input("按回车键继续...")
                    except (KeyboardInterrupt, EOFError):
                        pass
                    continue
                self._complete_work_order()
            elif choice == '7':
                self._query_work_orders()

    def _list_work_orders(self, status_filter=None):
        self.print_header(f"维修工单列表 - {status_to_str(status_filter) if status_filter else '全部'}")
        orders = get_all_work_orders(status_filter)
        if not orders:
            print("暂无工单记录。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return
        print(f"共 {len(orders)} 条工单:\n")
        print(f"{'工单号':<8} {'设备名称':<14} {'紧急程度':<8} {'状态':<8} {'创建人':<8} {'维修人':<10} {'创建时间':<22}")
        print("-" * 90)
        for wo in orders[:30]:
            print(f"{wo['id']:<8} {wo['equipment_name']:<14} {urgency_to_str(wo['urgency']):<8} "
                  f"{status_to_str(wo['status']):<8} {wo['creator_name']:<8} {wo['assignee_name']:<10} "
                  f"{wo['created_at']:<22}")
        if len(orders) > 30:
            print(f"\n... 仅显示前30条，共{len(orders)}条")
        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y':
            filename = f"work_orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_work_orders(orders, filepath)
            print(f"✅ 已导出到: {filepath}")
        try:
            input("\n按回车键继续...")
        except (KeyboardInterrupt, EOFError):
            pass

    def _view_work_order_detail(self):
        order_id_raw = self.input_choice("请输入工单号: ")
        if not order_id_raw or not order_id_raw.isdigit():
            return
        order = get_work_order_by_id(int(order_id_raw))
        if not order:
            print("未找到该工单。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return
        self.print_header(f"工单详情 #{order['id']}")
        print(f"设备名称:    {order['equipment_name']}")
        print(f"异常描述:    {order['description']}")
        print(f"紧急程度:    {urgency_to_str(order['urgency'])}")
        print(f"工单状态:    {status_to_str(order['status'])}")
        print(f"创建人:      {order['creator_name']}（点检员）")
        print(f"负责维修人:  {order['assignee_name']}（维修人员）")
        print(f"创建时间:    {order['created_at']}")
        print(f"完成时间:    {order.get('completed_at', '未完成')}")
        if order.get('completed_at') and order.get('created_at'):
            try:
                created = datetime.fromisoformat(order['created_at'])
                finished = datetime.fromisoformat(order['completed_at'])
                hours = (finished - created).total_seconds() / 3600
                print(f"修复耗时:    {hours:.2f} 小时")
            except (ValueError, TypeError):
                pass
        print(f"停机时长:    {order.get('downtime_hours', 0)} 小时")
        print(f"维修备注:    {order.get('repair_note', '无')}")
        try:
            input("\n按回车键继续...")
        except (KeyboardInterrupt, EOFError):
            pass

    def _assign_work_order(self):
        order_id_raw = self.input_choice("请输入要分配的工单号: ")
        if not order_id_raw or not order_id_raw.isdigit():
            return
        order = get_work_order_by_id(int(order_id_raw))
        if not order:
            print("未找到该工单。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return
        if order['status'] not in ('pending', 'assigned'):
            print(f"⚠️  当前工单状态为「{status_to_str(order['status'])}」，无法重新分配。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return

        users = get_all_repairmen()
        if not users:
            print("❌ 系统中暂无维修人员账号，请先添加。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return
        print("\n维修人员列表:")
        for i, u in enumerate(users, 1):
            print(f"  {i}. {u['real_name']} ({u['username']}) - {role_to_text(u['role'])}")
        user_choice = self.input_choice(f"请选择负责维修的人员 [1-{len(users)}]: ", range(1, len(users) + 1))
        if user_choice is None:
            return
        selected_user = users[int(user_choice) - 1]
        if assign_work_order(int(order_id_raw), selected_user['id']):
            print(f"✅ 已成功分配给维修人员：{selected_user['real_name']}")
        else:
            print("❌ 分配失败。")
        try:
            input("按回车键继续...")
        except (KeyboardInterrupt, EOFError):
            pass

    def _start_work_order(self):
        order_id_raw = self.input_choice("请输入要开始维修的工单号: ")
        if not order_id_raw or not order_id_raw.isdigit():
            return
        if start_work_order(int(order_id_raw)):
            print("✅ 已将工单状态更新为「维修中」。")
        else:
            print("❌ 更新失败，请确认工单状态为「已分配」。")
        try:
            input("按回车键继续...")
        except (KeyboardInterrupt, EOFError):
            pass

    def _complete_work_order(self):
        order_id_raw = self.input_choice("请输入要完成的工单号: ")
        if not order_id_raw or not order_id_raw.isdigit():
            return
        order = get_work_order_by_id(int(order_id_raw))
        if not order:
            print("未找到该工单。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return
        if order['status'] == 'completed':
            print("⚠️  该工单已完成。如需修改，请联系管理员。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return

        if order['status'] not in ('assigned', 'in_progress'):
            print(f"⚠️  当前工单状态为「{status_to_str(order['status'])}」，需先分配维修人后才能完成。")
            try:
                input("按回车键继续...")
            except (KeyboardInterrupt, EOFError):
                pass
            return

        print("\n请填写维修完成信息:")
        repair_note = input("  维修备注（说明处理过程）: ").strip()
        downtime = self.input_float("  故障停机时长（小时）: ")
        print("\n  录入维修完成时间说明:")
        print("    • 可输入完整时间: 2026-06-10 15:30:00")
        print("    • 可仅输入日期（默认17:00）: 2026-06-10")
        print("    • 直接回车 = 当前系统时间")
        completed_at = self.input_datetime("  请输入维修完成时间（回车=现在）: ", allow_empty=True)

        ca = None
        if completed_at:
            ca = completed_at
        if complete_work_order(int(order_id_raw), repair_note, downtime, ca):
            print("✅ 维修已完成，工单已关闭。")
            if ca:
                try:
                    created = datetime.fromisoformat(order['created_at'])
                    finished = datetime.fromisoformat(ca)
                    hours = (finished - created).total_seconds() / 3600
                    print(f"   本次修复耗时: {hours:.2f} 小时（按录入完成时间计算）")
                except (ValueError, TypeError):
                    pass
        else:
            print("❌ 更新失败。")
        try:
            input("按回车键继续...")
        except (KeyboardInterrupt, EOFError):
            pass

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
            print(f"{'工单号':<8} {'设备名称':<14} {'紧急程度':<8} {'状态':<8} {'创建人':<8} {'维修人':<10} {'创建时间':<22}")
            print("-" * 90)
            for wo in orders[:50]:
                print(f"{wo['id']:<8} {wo['equipment_name']:<14} {wo['urgency_text']:<8} "
                      f"{wo['status_text']:<8} {wo['creator_name']:<8} {wo['assignee_name']:<10} "
                      f"{wo['created_at']:<22}")
            if len(orders) > 50:
                print(f"\n... 仅显示前50条，共{len(orders)}条")

        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y' and orders:
            filename = f"work_orders_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_work_orders(orders, filepath)
            print(f"✅ 已导出到: {filepath}")

        try:
            input("\n按回车键继续...")
        except (KeyboardInterrupt, EOFError):
            pass

    def show_report(self):
        self.print_header("设备运行报告")
        print("报告统计说明：点检次数按「整次点检」统计（一台设备做完一轮点检=1次）。")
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
        print(f"统计口径: 一次整设备点检 = 1 次 | 统计范围: {start_date or '不限'} 至 {end_date or '不限'}\n")

        print("【整体汇总】")
        print(f"  设备总数:        {summary['total_equipment']}")
        print(f"  总点检次数:      {summary['total_inspections']}  (按整次统计)")
        print(f"  故障次数:        {summary['total_abnormal']}  (含异常项的点检次数)")
        print(f"  总体故障率:      {summary['overall_failure_rate']:.2f}%")
        print(f"  总停机时长:      {summary['total_downtime_hours']:.2f} 小时")
        print(f"  平均修复时间:    {summary['avg_repair_hours']:.2f} 小时\n")

        if summary.get('by_category'):
            print("【按类别统计】")
            header = f"  {'类别':<8} {'设备数':<6} {'点检次':<8} {'故障次':<8} {'故障率(%)':<11} {'停机时长(h)':<13} {'平均修复(h)':<13}"
            print(header)
            print("  " + "-" * 75)
            for cat, data in summary['by_category'].items():
                print(f"  {cat:<8} {data['equipment_count']:<6} {data['total_inspections']:<8} "
                      f"{data['abnormal_count']:<8} {data['failure_rate']:<11.2f} "
                      f"{data['total_downtime_hours']:<13.2f} {data['avg_repair_hours']:<13.2f}")
            print()

        print("【单设备明细】")
        header2 = f"  {'设备名称':<16} {'类别':<8} {'点检次':<7} {'故障次':<7} {'故障率(%)':<11} {'完工单':<7} {'平均修复(h)':<13} {'停机时长(h)':<13}"
        print(header2)
        print("  " + "-" * 90)
        for r in reports:
            print(f"  {r['equipment_name']:<16} {r['category']:<8} {r['total_inspections']:<7} "
                  f"{r['abnormal_count']:<7} {r['failure_rate']:<11.2f} {r['completed_orders']:<7} "
                  f"{r['avg_repair_hours']:<13.2f} {r['total_downtime_hours']:<13.2f}")

        print()
        do_export = input("是否导出为Excel？(y/n): ").strip().lower()
        if do_export == 'y':
            filename = f"equipment_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            filepath = os.path.join(get_export_dir(), filename)
            export_report(reports, summary, filepath)
            print(f"✅ 已导出到: {filepath}")

        try:
            input("\n按回车键返回...")
        except (KeyboardInterrupt, EOFError):
            pass

    def set_inspection_schedule(self):
        self.print_header("设定设备点检日期")
        equipments = get_all_equipment()
        print(f"设备列表 (共{len(equipments)}台):")
        header = f"{'序号':<5} {'设备名称':<16} {'类别':<8} {'位置':<14} {'当前点检日期':<16}"
        print(header)
        print("-" * 64)
        for i, eq in enumerate(equipments, 1):
            print(f"{i:<5} {eq['name']:<16} {eq['category']:<8} {eq.get('location',''):<14} "
                  f"{eq.get('next_inspection_date','未设定'):<16}")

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
            print(f"✅ 已将所有设备的下次点检日期设定为每月{day}日。")
        else:
            selected = equipments[int(choice) - 1]
            print(f"\n已选择: {selected['name']}")
            print("日期格式示例: 2026-06-20, 2026-07-01")
            next_date = self.input_date("请输入下次点检日期 (YYYY-MM-DD): ")
            if next_date:
                set_next_inspection_date(selected['id'], next_date)
                print(f"✅ 已设定 {selected['name']} 的下次点检日期为 {next_date}")

        try:
            input("\n按回车键返回...")
        except (KeyboardInterrupt, EOFError):
            pass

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
                role = self.current_user['role']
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
                elif choice == '4':
                    if not is_supervisor(role):
                        print("❌ 您没有查看报告的权限。")
                        try:
                            input("按回车键继续...")
                        except (KeyboardInterrupt, EOFError):
                            pass
                        continue
                    self.show_report()
                elif choice == '5':
                    if not is_supervisor(role):
                        print("❌ 您没有设定点检日期的权限。")
                        try:
                            input("按回车键继续...")
                        except (KeyboardInterrupt, EOFError):
                            pass
                        continue
                    self.set_inspection_schedule()
                elif choice == '6':
                    if not is_supervisor(role):
                        print("❌ 您没有数据导出的权限。")
                        try:
                            input("按回车键继续...")
                        except (KeyboardInterrupt, EOFError):
                            pass
                        continue
                    self.do_export_menu()
            except (KeyboardInterrupt, EOFError):
                print("\n\n程序已退出。")
                sys.exit(0)


def main():
    app = EquipmentManagementSystem()
    app.run()


if __name__ == '__main__':
    main()
