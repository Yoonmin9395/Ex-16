from datetime import date, timedelta
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)
import requests

DAYS_ORDER = {
    "Понедельник": 1,
    "Вторник": 2,
    "Среда": 3,
    "Четверг": 4,
    "Пятница": 5,
    "Суббота": 6,
    "Воскресенье": 7,
}


class ScheduleApp(QWidget):

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Расписание на неделю")
        self.resize(550, 650)
        self.setWindowIcon(QIcon("image.png"))

        ui_font = QFont("Arial", 11)
        btn_font = QFont("Arial", 10, QFont.Weight.Bold)
        text_font = QFont("Courier New", 10)

        self.label_group = QLabel("Название группы:")
        self.label_group.setFont(ui_font)

        self.entry_group = QLineEdit()
        self.entry_group.setFont(ui_font)
        self.entry_group.setText("1-МД-20")
        self.entry_group.setMaximumWidth(150)
        self.entry_group.returnPressed.connect(self.get_schedule)

        self.btn_search = QPushButton("Показать")
        self.btn_search.setFont(btn_font)
        self.btn_search.clicked.connect(self.get_schedule)

        self.text_output = QTextEdit()
        self.text_output.setFont(text_font)
        self.text_output.setReadOnly(True)
        self.text_output.setStyleSheet("background-color: #FFFFFF; padding: 10px;")

        input_layout = QHBoxLayout()
        input_layout.setContentsMargins(15, 15, 15, 15)
        input_layout.addWidget(self.label_group)
        input_layout.addWidget(self.entry_group)
        input_layout.addWidget(self.btn_search)
        input_layout.addStretch()

        main_layout = QVBoxLayout()
        main_layout.addLayout(input_layout)
        main_layout.addWidget(self.text_output)
        main_layout.setContentsMargins(15, 0, 15, 15)

        self.setLayout(main_layout)

    def get_schedule(self):
        group_name = self.entry_group.text().strip()

        if not group_name:
            QMessageBox.warning(self, "Внимание", "Введите название группы!")
            return

        today = date.today()
        current_monday = today - timedelta(days=today.weekday())
        week_start = current_monday.strftime("%Y-%m-%d")

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        self.btn_search.setEnabled(False)
        self.text_output.setText("Загрузка расписания...")
        QApplication.processEvents()

        try:
            url_group = "https://schedule.sutd.ru/api/groups/"
            response_group = requests.get(
                url_group, params={"q": group_name, "lang": "ru"}, headers=headers, timeout=10
            )
            response_group.raise_for_status()
            data_group = response_group.json()

            if not data_group.get("items"):
                self.text_output.clear()
                QMessageBox.critical(self, "Ошибка", "Группа не найдена!")
                return

            first_group = data_group["items"][0]
            group_id = first_group["value"]
            group_label = first_group["label"]

            url_schedule = "https://schedule.sutd.ru/api/group_schedule/"
            params_schedule = {
                "group_id": group_id,
                "lang": "ru",
                "week_start": week_start,
            }
            response_schedule = requests.get(
                url_schedule, params=params_schedule, headers=headers, timeout=10
            )
            response_schedule.raise_for_status()
            data_schedule = response_schedule.json()

            schedule_list = data_schedule.get("schedule", [])

            if not schedule_list:
                self.text_output.setText(
                    f"Расписание для группы {group_label} на неделю с {week_start} отсутствует."
                )
                return

            sorted_schedule = sorted(
                schedule_list,
                key=lambda x: (
                    DAYS_ORDER.get(x.get("weekday", ""), 8),
                    x.get("start_time", ""),
                ),
            )

            output_lines = [
                f"Группа: {group_label}",
                f"Неделя с: {week_start}",
                "=" * 45,
                ""
            ]

            for item in sorted_schedule:
                lesson_text = (
                    f"День недели:   {item.get('weekday')}\n"
                    f"Время пары:    {item.get('start_time')} - {item.get('end_time')}\n"
                    f"Предмет:       {item.get('subject')}\n"
                    f"Тип занятия:   {item.get('lesson_type')}\n"
                    f"Преподаватель: {item.get('teacher')}\n"
                    f"Аудитория:     {item.get('classroom_localized')}\n"
                    f"{'-'*45}"
                )
                output_lines.append(lesson_text)

            self.text_output.setPlainText("\n".join(output_lines))

        except requests.exceptions.Timeout:
            self.text_output.clear()
            QMessageBox.critical(self, "Ошибка сети", "Превышено время ожидания ответа от сервера.")
        except requests.exceptions.RequestException as e:
            self.text_output.clear()
            QMessageBox.critical(self, "Ошибка сети", f"Не удалось установить соединение:\n{e}")
        except ValueError:
            self.text_output.clear()
            QMessageBox.critical(self, "Ошибка сервера", "Сервер вернул некорректный ответ.")
        finally:
            self.btn_search.setEnabled(True)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ScheduleApp()
    window.show()
    sys.exit(app.exec())