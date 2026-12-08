"""Окно для работы с внешними API."""
from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QLineEdit, QComboBox, QTableWidget, QTableWidgetItem,
    QMessageBox, QHeaderView, QGroupBox
)
from PyQt6.QtCore import Qt

import api_client


class ExternalDataWindow(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("Внешние данные")
        self.resize(1000, 700)
        self._build_ui()
    
    def _build_ui(self):
        layout = QVBoxLayout(self)
        
        # Заголовок
        title = QLabel("<b>Внешние источники данных</b>")
        title.setStyleSheet("font-size: 16px;")
        layout.addWidget(title)
        
        # Группа выбора источника
        source_group = QGroupBox("Источник и запрос")
        source_layout = QVBoxLayout(source_group)
        
        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Источник:"))
        self.source_combo = QComboBox()
        self.source_combo.addItems(["OpenAlex", "Crossref", "RSS УГТУ"])
        self.source_combo.currentIndexChanged.connect(self._on_source_changed)
        row1.addWidget(self.source_combo)
        row1.addStretch()
        source_layout.addLayout(row1)
        
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Запрос:"))
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("Введите поисковый запрос...")
        self.query_input.returnPressed.connect(self._fetch)
        row2.addWidget(self.query_input)
        self.fetch_button = QPushButton("Получить данные")
        self.fetch_button.clicked.connect(self._fetch)
        row2.addWidget(self.fetch_button)
        source_layout.addLayout(row2)
        
        layout.addWidget(source_group)
        
        # Информация о запросе
        self.info_label = QLabel("Выберите источник и нажмите 'Получить данные'")
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet("color: #555;")
        layout.addWidget(self.info_label)
        
        # Таблица результатов
        self.table = QTableWidget()
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table)
        
        # Кнопки внизу
        buttons = QHBoxLayout()
        clear_button = QPushButton("Очистить кеш")
        clear_button.clicked.connect(self._clear_cache)
        buttons.addWidget(clear_button)
        buttons.addStretch()
        close_button = QPushButton("Закрыть")
        close_button.clicked.connect(self.accept)
        buttons.addWidget(close_button)
        layout.addLayout(buttons)
        
        self._on_source_changed()
    
    def _on_source_changed(self):
        """Обработка смены источника."""
        source = self.source_combo.currentText()
        if source == "RSS УГТУ":
            self.query_input.setEnabled(False)
            self.query_input.setPlaceholderText("Запрос не нужен для RSS")
            self.query_input.clear()
        else:
            self.query_input.setEnabled(True)
            if source == "OpenAlex":
                self.query_input.setPlaceholderText("Например: climate, physics, biology...")
            else:
                self.query_input.setPlaceholderText("Например: Komi, Arctic, conference...")
    
    def _fetch(self):
        """Получение данных из API."""
        source_name = self.source_combo.currentText()
        source_map = {"OpenAlex": "openalex", "Crossref": "crossref", "RSS УГТУ": "rss"}
        source = source_map[source_name]
        query = self.query_input.text().strip()
        
        self.info_label.setText("Загрузка...")
        self.info_label.setStyleSheet("color: #0066cc;")
        QApplication.processEvents()
        
        result = api_client.fetch_data(source, query)
        
        if result['error']:
            self.info_label.setText(f"Ошибка: {result['error']}")
            self.info_label.setStyleSheet("color: #cc0000;")
            if not result['data']:
                return
        
        # Заполняем таблицу
        data = result['data']
        if not data:
            self.info_label.setText("Данные не найдены.")
            self.info_label.setStyleSheet("color: #cc6600;")
            self.table.clear()
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            return
        
        # Определяем колонки
        if source == "rss":
            headers = ["Заголовок", "Дата публикации", "Ссылка"]
            keys = ["title", "pub_date", "link"]
        else:
            headers = ["Название", "Год", "DOI", "Авторы"]
            keys = ["title", "year", "doi", "authors"]
        
        self.table.clear()
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        self.table.setRowCount(len(data))
        
        for row_idx, item in enumerate(data):
            for col_idx, key in enumerate(keys):
                value = item.get(key, '')
                cell = QTableWidgetItem(str(value))
                self.table.setItem(row_idx, col_idx, cell)
        
        self.table.resizeColumnsToContents()
        
        # Обновляем инфо
        source_text = "кеша" if result['from_cache'] else "сети"
        cached_text = f" (получено: {result['cached_at'].strftime('%H:%M:%S')})" if result['cached_at'] else ""
        count_text = f"{len(data)} записей"
        
        info = f"Получено из {source_text}{cached_text}. {count_text}."
        self.info_label.setText(info)
        self.info_label.setStyleSheet("color: #006600;")
    
    def _clear_cache(self):
        """Очистка кеша."""
        reply = QMessageBox.question(
            self, "Очистка кеша",
            "Удалить все кешированные данные API?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            count = api_client.clear_cache()
            QMessageBox.information(self, "Готово", f"Удалено записей кеша: {count}")
