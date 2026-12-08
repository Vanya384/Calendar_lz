import sys
import json
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QCalendarWidget, QTextEdit, QPushButton, QLabel
)

QSS = """
QWidget { background: #1e1f22; color: #e6e6e6; font-size: 13px; }
QTextEdit {
    background: #2b2d30;
    border: 1px solid #3d3f43;
    border-radius: 6px;
    padding: 8px;
}
QTextEdit:focus { border: 1px solid #3d7ebf; }
QPushButton {
    background: #2b2d30;
    border: 1px solid #3d3f43;
    border-radius: 6px;
    padding: 6px 14px;
}
QPushButton:hover { background: #34373b; }
QPushButton#Save {
    background: #3d7ebf;
    border: none;
    color: white;
    font-weight: 600;
}
QPushButton#Save:hover { background: #4a8fd4; }
QLabel#dateTitle { font-size: 15px; font-weight: 600; color: #ffffff; }

/* Стилизация самого виджета календаря */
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

class CalendarNotesApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Календарь с заметками")
        self.resize(520, 560)

        self.storage_file = Path("notes_data.json")
        self.notes = self.load_notes()

        root = QVBoxLayout(self)
        root.setContentsMargins(16,16,16,16)
        root.setSpacing(12)

        self.calendar= QCalendarWidget()
        self.calendar.setGridVisible(True)
        root.addWidget(self.calendar)

        self.dateLabel = QLabel()
        self.dateLabel.setObjectName("dateTitle")
        root.addWidget(self.dateLabel)

        self.noteEdit = QTextEdit()  
        root.addWidget(self.noteEdit,1)

        bottom = QHBoxLayout() #контейнер
        self.statusLabel = QLabel("")  #для подсказок
        bottom.addStretch()

        self.buttonClear = QPushButton("Очистить")
        self.buttonSave = QPushButton("Сохранить")
        self.buttonSave.setObjectName("Save")

        bottom.addWidget(self.statusLabel)
        bottom.addWidget(self.buttonClear)
        bottom.addWidget(self.buttonSave)
        root.addLayout(bottom)

        self.calendar.selectionChanged.connect(self.on_date_changed)
        self.buttonSave.clicked.connect(self.save_current_note)
        self.buttonClear.clicked.connect(self.clear_current_note)

        self.on_date_changed()

    def getSelectedDateKey(self) -> str:  #результатом будет строка
                return self.calendar.selectedDate().toString("yyyy-MM-dd")
        
    def on_date_changed(self):
            date = self.calendar.selectedDate()  #дата 
            key = self.getSelectedDateKey() #создаем ключ для поиска в словаре
            self.dateLabel.setText(f"Заметка на {date.toString('dd.MM.yyyy')}:")
            self.noteEdit.setPlainText(self.notes.get(key, ""))  #ищем заметку в словаре по ключу
            if key in self.notes:
                self.statusLabel.setText("Есть запись" )
            else:
                self.statusLabel.setText("Заметок нет")

    def save_current_note(self):
            key = self.getSelectedDateKey()   #дата
            text = self.noteEdit.toPlainText().strip() #заметки

            if text:
                        self.notes[key] = text  #если есть текст,закидываем его в словарь по ключу(дате)
                        self.statusLabel.setText("Сохранено")
            else:
                        self.notes.pop(key, None)
                        self.statusLabel.setText("Пустая заметка удалена")
                
            self.save_notes_to_file()

    def clear_current_note(self):
            self.noteEdit.clear()
            self.save_current_note()

        
    def load_notes(self) -> dict:  #читаем сохраненные заметки и возвращаем в виде словаря
        if self.storage_file.exists():  #проверка на создание файла note_data.json
            try:
                return json.loads(self.storage_file.read_text(encoding="utf-8")) #чтение всего текста из файла
            except (json.JSONDecodeError, OSError): #на случай ошибок
                return {}
        return {}

    def save_notes_to_file(self):  #метод сохранения данных на диск
        self.storage_file.write_text(json.dumps(self.notes, ensure_ascii=False, indent=2),encoding="utf-8")  #dumps-превращаем строку в формат json


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)
    w = CalendarNotesApp()
    w.show()
    sys.exit(app.exec())