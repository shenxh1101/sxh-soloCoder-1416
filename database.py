import sqlite3
import os
from datetime import datetime, date
from typing import Optional, List, Dict, Any

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'equipment.db')


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("DROP TABLE IF EXISTS inspection_records")
    cursor.execute("DROP TABLE IF EXISTS inspection_batches")
    cursor.execute("DROP TABLE IF EXISTS work_orders")
    cursor.execute("DROP TABLE IF EXISTS inspection_items")
    cursor.execute("DROP TABLE IF EXISTS equipment")
    cursor.execute("DROP TABLE IF EXISTS users")

    cursor.execute('''
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('inspector', 'repairman', 'supervisor')),
        real_name TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    cursor.execute('''
    CREATE TABLE equipment (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        location TEXT,
        next_inspection_date DATE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')

    cursor.execute('''
    CREATE TABLE inspection_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        equipment_id INTEGER NOT NULL,
        item_name TEXT NOT NULL,
        unit TEXT,
        min_value REAL,
        max_value REAL,
        description TEXT,
        FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE
    )
    ''')

    cursor.execute('''
    CREATE TABLE inspection_batches (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        equipment_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        inspection_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        has_abnormal BOOLEAN NOT NULL DEFAULT 0,
        remark TEXT,
        FOREIGN KEY (equipment_id) REFERENCES equipment(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    ''')

    cursor.execute('''
    CREATE TABLE inspection_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        batch_id INTEGER NOT NULL,
        equipment_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        inspection_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        item_id INTEGER NOT NULL,
        measured_value REAL,
        is_normal BOOLEAN NOT NULL,
        remark TEXT,
        FOREIGN KEY (batch_id) REFERENCES inspection_batches(id) ON DELETE CASCADE,
        FOREIGN KEY (equipment_id) REFERENCES equipment(id),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (item_id) REFERENCES inspection_items(id)
    )
    ''')

    cursor.execute('''
    CREATE TABLE work_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        equipment_id INTEGER NOT NULL,
        description TEXT NOT NULL,
        urgency TEXT NOT NULL CHECK(urgency IN ('high', 'medium', 'low')),
        status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'assigned', 'in_progress', 'completed')),
        created_by INTEGER NOT NULL,
        assigned_to INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        completed_at TIMESTAMP,
        downtime_hours REAL DEFAULT 0,
        repair_note TEXT,
        FOREIGN KEY (equipment_id) REFERENCES equipment(id),
        FOREIGN KEY (created_by) REFERENCES users(id),
        FOREIGN KEY (assigned_to) REFERENCES users(id)
    )
    ''')

    conn.commit()
    conn.close()


def seed_data():
    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] > 0:
        conn.close()
        return

    users = [
        ('inspector01', '123456', 'inspector', '张点检'),
        ('inspector02', '123456', 'inspector', '李点检'),
        ('repair01', '123456', 'repairman', '赵维修'),
        ('repair02', '123456', 'repairman', '钱维修'),
        ('supervisor01', '123456', 'supervisor', '王主管'),
    ]
    cursor.executemany(
        "INSERT INTO users (username, password, role, real_name) VALUES (?, ?, ?, ?)",
        users
    )

    equipment_list = [
        ('空压机#1', '空压机', '车间A-01', None),
        ('空压机#2', '空压机', '车间A-02', None),
        ('传送带#1', '传送带', '车间B-01', None),
        ('传送带#2', '传送带', '车间B-02', None),
        ('离心泵#1', '离心泵', '车间C-01', None),
        ('离心泵#2', '离心泵', '车间C-02', None),
        ('冷却塔#1', '冷却塔', '楼顶-01', None),
        ('冷却塔#2', '冷却塔', '楼顶-02', None),
        ('配电柜#1', '配电柜', '配电室-01', None),
        ('配电柜#2', '配电柜', '配电室-02', None),
    ]
    cursor.executemany(
        "INSERT INTO equipment (name, category, location, next_inspection_date) VALUES (?, ?, ?, ?)",
        equipment_list
    )
    conn.commit()

    cursor.execute("SELECT id, category FROM equipment")
    equipments = cursor.fetchall()

    inspection_items_map = {
        '空压机': [
            ('排气压力', 'MPa', 0.6, 0.8, '空压机排气压力正常范围'),
            ('油位', 'mm', 30, 80, '润滑油油位高度'),
            ('振动值', 'mm/s', 0, 4.5, '设备振动速度有效值'),
            ('排气温度', '℃', 60, 100, '空压机排气温度'),
            ('运行电流', 'A', 50, 90, '主电机运行电流'),
        ],
        '传送带': [
            ('带速', 'm/s', 1.0, 2.5, '传送带运行速度'),
            ('张紧力', 'N', 800, 1500, '传送带张紧力'),
            ('电机温度', '℃', 30, 70, '驱动电机表面温度'),
            ('轴承温度', '℃', 30, 75, '滚筒轴承温度'),
            ('运行电流', 'A', 10, 35, '驱动电机电流'),
        ],
        '离心泵': [
            ('出口压力', 'MPa', 0.3, 0.6, '泵出口压力'),
            ('流量', 'm³/h', 40, 80, '泵工作流量'),
            ('振动值', 'mm/s', 0, 4.5, '泵体振动速度'),
            ('轴承温度', '℃', 30, 75, '轴承箱温度'),
            ('运行电流', 'A', 20, 50, '电机运行电流'),
        ],
        '冷却塔': [
            ('进水温度', '℃', 30, 38, '冷却塔进水温度'),
            ('出水温度', '℃', 25, 32, '冷却塔出水温度'),
            ('风机振动', 'mm/s', 0, 4.5, '风机振动速度'),
            ('风机电流', 'A', 5, 15, '风机电机电流'),
            ('水位', 'cm', 50, 100, '集水盘水位高度'),
        ],
        '配电柜': [
            ('进线电压', 'V', 360, 420, '三相进线电压'),
            ('总电流', 'A', 50, 200, '配电柜总负载电流'),
            ('母线温度', '℃', 25, 60, '母线排温度'),
            ('功率因数', '', 0.85, 1.0, '系统功率因数'),
            ('谐波失真', '%', 0, 5, '电流总谐波畸变率'),
        ],
    }

    for eq in equipments:
        eq_id = eq['id']
        category = eq['category']
        items = inspection_items_map.get(category, [])
        for item in items:
            cursor.execute(
                "INSERT INTO inspection_items (equipment_id, item_name, unit, min_value, max_value, description) VALUES (?, ?, ?, ?, ?, ?)",
                (eq_id, item[0], item[1], item[2], item[3], item[4])
            )

    conn.commit()
    conn.close()


def set_next_inspection_date(equipment_id: int, next_date: str):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE equipment SET next_inspection_date = ? WHERE id = ?",
        (next_date, equipment_id)
    )
    conn.commit()
    conn.close()


def get_upcoming_inspections(days: int = 3) -> List[Dict[str, Any]]:
    conn = get_conn()
    cursor = conn.cursor()
    today = date.today().isoformat()
    cursor.execute('''
        SELECT e.id, e.name, e.category, e.location, e.next_inspection_date
        FROM equipment e
        WHERE e.next_inspection_date IS NOT NULL
          AND date(e.next_inspection_date) >= date(?)
          AND date(e.next_inspection_date) <= date(?, '+' || ? || ' days')
        ORDER BY e.next_inspection_date ASC
    ''', (today, today, days))
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]
