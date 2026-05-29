import sys
import xml.etree.ElementTree as ET
import requests
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QComboBox, QPushButton, QMessageBox
)
from PyQt6.QtCore import Qt


def convert_rub_to_foreign(amount, to_currency):
    url = "https://www.cbr.ru/scripts/XML_daily.asp"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        response = requests.get(url, headers=headers, timeout=10)

        if response.status_code != 200:
            return f"Ошибка сервера ЦБ: статус {response.status_code}"

        xml_text = response.content.decode("windows-1251")
        root = ET.fromstring(xml_text)

        for valute in root.findall("Valute"):
            char_code = valute.find("CharCode").text

            if char_code == to_currency.upper():
                nominal = float(
                    valute.find("Nominal").text.replace(" ", "").replace(",", ".")
                )
                value = float(
                    valute.find("Value").text.replace(" ", "").replace(",", ".")
                )

                price_per_unit = value / nominal
                converted_amount = amount / price_per_unit
                return round(converted_amount, 2)

        return f"Ошибка: Валюта {to_currency} не найдена в базе ЦБ."

    except requests.exceptions.RequestException as e:
        return f"Ошибка сети: {e}"
    except ET.ParseError:
        return "Ошибка: Не удалось прочитать данные."


class CurrencyConverterApp(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Конвертер рублей ЦБ РФ")
        self.setFixedWidth(350)

        layout = QVBoxLayout()

        self.amount_label = QLabel("Сумма в рублях (RUB):")
        self.amount_input = QLineEdit()
        self.amount_input.setPlaceholderText("Введите сумму, например: 10000")
        layout.addWidget(self.amount_label)
        layout.addWidget(self.amount_input)

        currency_layout = QHBoxLayout()

        self.currency_label = QLabel("Целевая валюта:")

        self.currency_select = QComboBox()
        self.currency_select.addItems(["USD", "EUR", "CNY", "KZT", "BYN", "Другая..."])
        self.currency_select.currentIndexChanged.connect(self.toggle_custom_currency)

        self.custom_currency_input = QLineEdit()
        self.custom_currency_input.setPlaceholderText("Код (например: AMD)")
        self.custom_currency_input.setMaxLength(3)
        self.custom_currency_input.setVisible(False)

        currency_layout.addWidget(self.currency_select)
        currency_layout.addWidget(self.custom_currency_input)

        layout.addWidget(self.currency_label)
        layout.addLayout(currency_layout)

        self.convert_button = QPushButton("Конвертировать")
        self.convert_button.clicked.connect(self.handle_conversion)
        layout.addWidget(self.convert_button)

        self.result_label = QLabel("Результат: --")
        self.result_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.result_label.setStyleSheet("font-size: 16px; font-weight: bold; margin-top: 10px;")
        layout.addWidget(self.result_label)

        self.setLayout(layout)

    def toggle_custom_currency(self, index):
        is_custom = self.currency_select.currentText() == "Другая..."
        self.custom_currency_input.setVisible(is_custom)

    def handle_conversion(self):
        amount_text = self.amount_input.text().strip().replace(",", ".")

        try:
            amount = float(amount_text)
            if amount < 0:
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Ошибка ввода", "Пожалуйста, введите корректное положительное число.")
            return

        if self.currency_select.currentText() == "Другая...":
            target_currency = self.custom_currency_input.text().strip().upper()
            if not target_currency:
                QMessageBox.warning(self, "Ошибка ввода", "Введите трехзначный код валюты.")
                return
        else:
            target_currency = self.currency_select.currentText()

        result = convert_rub_to_foreign(amount, target_currency)

        if isinstance(result, float):
            self.result_label.setText(f"{result:,} {target_currency}")
            self.result_label.setStyleSheet("color: green; font-size: 16px; font-weight: bold; margin-top: 10px;")
        else:
            QMessageBox.critical(self, "Ошибка", result)
            self.result_label.setText("Результат: ошибка")
            self.result_label.setStyleSheet("color: red; font-size: 16px; font-weight: bold; margin-top: 10px;")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CurrencyConverterApp()
    window.show()
    sys.exit(app.exec())