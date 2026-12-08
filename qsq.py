import sys
import json
from pathlib import Path
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QColor, QTextCharFormat, QFont
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QCalendarWidget, QLineEdit, QListWidget, QListWidgetItem,
    QPushButton, QLabel
)

STYLE = """
QWidget { background: #1e1f22; color: #e6e6e6; font-size: 13px; }
QLineEdit, QListWidget {
    background: #2b2d30;
    border: 1px solid #3d3f43;
    border-radius: 6px;
    padding: 6px 8px;
}
QLineEdit:focus, QListWidget:focus { border: 1px solid #3d7ebf; }
QListWidget::item {
    padding: 6px 4px;
    border-bottom: 1px solid #35373b;
}
QListWidget::item:selected {
    background: #34373b;
    color: #ffffff;
}
QPushButton {
    background: #2b2d30;
    border: 1px solid #3d3f43;
    border-radius: 6px;
    padding: 6px 12px;
}
QPushButton:hover { background: #34373b; }
QPushButton#addBtn {
    background: #3d7ebf;
    border: none;
    color: white;
    font-weight: 600;
}
QPushButton#addBtn:hover { background: #4a8fd4; }
QLabel#title { font-size: 15px; font-weight: 600; color: #ffffff; }
QLabel#deadline { font-size: 12px; color: #9da0a6; }

QCalendarWidget QWidget { alternate-background-color: #26282b; }
QCalendarWidget QToolButton {
    color: #e6e6e6;
    background: #2b2d30;
    border-radius: 4px;
    padding: 4px 8px;
    font-weight: 600;
}
QCalendarWidget QToolButton:hover { background: #3d7ebf; }
QCalendarWidget QAbstractItemView:enabled {
    background-color: #26282b;
    color: #e6e6e6;
    selection-background-color: #3d7ebf;
    selection-color: white;
}
QCalendarWidget QAbstractItemView:disabled { color: #6c7078; }
"""


class TodoCalendar(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Календарь задач")
        self.resize(520, 600)

        self.data_file = Path("todos_data.json")
        self.todos = self.load_data()
        self.updating = False
        self.blue_dates = []  # запоминаем подсвеченные даты, чтобы потом сбрасывать

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        layout.addWidget(self.calendar)

        self.date_label = QLabel()
        self.date_label.setObjectName("title")
        layout.addWidget(self.date_label)

        self.deadline_label = QLabel()
        self.deadline_label.setObjectName("deadline")
        layout.addWidget(self.deadline_label)

        row = QHBoxLayout()
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Новая задача...")
        self.add_btn = QPushButton("Добавить")
        self.add_btn.setObjectName("addBtn")

        row.addWidget(self.input_field)
        row.addWidget(self.add_btn)
        layout.addLayout(row)

        self.task_list = QListWidget()
        layout.addWidget(self.task_list, 1)

        bottom = QHBoxLayout()
        self.status_label = QLabel()
        self.status_label.setStyleSheet("color: #9da0a6;")

        self.del_btn = QPushButton("Удалить")
        self.clear_btn = QPushButton("Очистить выполненные")

        bottom.addWidget(self.status_label)
        bottom.addStretch()
        bottom.addWidget(self.del_btn)
        bottom.addWidget(self.clear_btn)
        layout.addLayout(bottom)

        self.calendar.selectionChanged.connect(self.change_date)
        self.add_btn.clicked.connect(self.add_task)
        self.input_field.returnPressed.connect(self.add_task)
        self.task_list.itemChanged.connect(self.item_edited)
        self.del_btn.clicked.connect(self.delete_task)
        self.clear_btn.clicked.connect(self.clear_done)

        self.mark_overdue_days()
        self.change_date()

    def current_key(self):
        return self.calendar.selectedDate().toString("yyyy-MM-dd")

    def mark_overdue_days(self):
        for d in self.blue_dates:
            self.calendar.setDateTextFormat(d, QTextCharFormat())
        self.blue_dates.clear()

        blue_style = QTextCharFormat()
        blue_style.setBackground(QColor("#1f6feb"))
        blue_style.setForeground(QColor("#ffffff"))
        blue_style.setFontWeight(QFont.Weight.Bold)

        today = QDate.currentDate()

        for date_str, tasks in self.todos.items():
            has_active = any(not t["done"] for t in tasks)
            if not has_active:
                continue

            d = QDate.fromString(date_str, "yyyy-MM-dd")
            if d.isValid() and d.daysTo(today) > 7:
                self.calendar.setDateTextFormat(d, blue_style)
                self.blue_dates.append(d)

    def get_days_left(self):
        selected = self.calendar.selectedDate()
        deadline = selected.addDays(7)
        left = QDate.currentDate().daysTo(deadline)
        return deadline, left

    def update_deadline_text(self):
        deadline, left = self.get_days_left()
        d_str = deadline.toString("dd.MM.yyyy")

        if left < 0:
            self.deadline_label.setText(f"Дедлайн: {d_str} (просрочено на {abs(left)} дн.)")
            self.deadline_label.setStyleSheet("color: #ff6b6b;")
        elif left == 0:
            self.deadline_label.setText(f"Дедлайн: {d_str} (сегодня последний день)")
            self.deadline_label.setStyleSheet("color: #ffa94d;")
        else:
            self.deadline_label.setText(f"Дедлайн: {d_str} (осталось {left} дн.)")
            self.deadline_label.setStyleSheet("color: #9da0a6;")

    def change_date(self):
        self.updating = True
        date = self.calendar.selectedDate()
        self.date_label.setText(f"Задачи на {date.toString('dd.MM.yyyy')}:")
        self.update_deadline_text()

        self.task_list.clear()
        for task in self.todos.get(self.current_key(), []):
            self.make_item(task["text"], task["done"])

        self.update_counter()
        self.updating = False

    def make_item(self, text, done):
        item = QListWidgetItem(text)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEditable)
        item.setCheckState(Qt.CheckState.Checked if done else Qt.CheckState.Unchecked)
        self.style_item(item, done)
        self.task_list.addItem(item)

    def style_item(self, item, done):
        font = item.font()
        font.setStrikeOut(done)
        item.setFont(font)

        left = self.get_days_left()
        if done:
            item.setForeground(QColor("#808080"))
        elif left < 0:
            item.setForeground(QColor("#ff6b6b"))
        else:
            item.setForeground(QColor("#e6e6e6"))

    def add_task(self):
        text = self.input_field.text().strip()
        if not text:
            return

        self.updating = True
        self.make_item(text, False)
        self.input_field.clear()
        self.updating = False
        self.save_all()

    def item_edited(self, item):
        if self.updating:
            return

        done = item.checkState() == Qt.CheckState.Checked
        self.updating = True
        self.style_item(item, done)
        self.updating = False
        self.save_all()

    def delete_task(self):
        row = self.task_list.currentRow()
        if row >= 0:
            self.task_list.takeItem(row)
            self.save_all()

    def clear_done(self):
        for i in range(self.task_list.count() - 1, -1, -1):
            if self.task_list.item(i).checkState() == Qt.CheckState.Checked:
                self.task_list.takeItem(i)
        self.save_all()

    def save_all(self):
        key = self.current_key()
        items = []

        for i in range(self.task_list.count()):
            item = self.task_list.item(i)
            text = item.text().strip()
            if text:
                items.append({
                    "text": text,
                    "done": item.checkState() == Qt.CheckState.Checked
                })

        if items:
            self.todos[key] = items
        else:
            self.todos.pop(key, None)

        self.data_file.write_text(
            json.dumps(self.todos, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        self.mark_overdue_days()
        self.update_counter()

    def update_counter(self):
        total = self.task_list.count()
        if total == 0:
            self.status_label.setText("Задач нет")
            return

        done = sum(
            1 for i in range(total)
            if self.task_list.item(i).checkState() == Qt.CheckState.Checked
        )
        self.status_label.setText(f"Выполнено: {done} из {total}")

    def load_data(self):
        if self.data_file.exists():
            try:
                return json.loads(self.data_file.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = TodoCalendar()
    window.show()
    sys.exit(app.exec())
