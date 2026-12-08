"""Неблокирующие toast-уведомления (пункт 1.11 ТЗ)."""
from PyQt6.QtCore import QTimer, QPropertyAnimation
from PyQt6.QtWidgets import QLabel, QGraphicsOpacityEffect


class Toast(QLabel):
    def __init__(self, parent, message, kind="info", duration=3000):
        super().__init__(message, parent)
        colors = {"info": "#2d6a4f", "success": "#1b4332",
                  "warning": "#7f4f24", "error": "#6a040f"}
        self.setStyleSheet(f"background-color: {colors.get(kind, '#2d6a4f')}; color: white;"
                           "padding: 10px 16px; border-radius: 8px; font-size: 13px;")
        self.setWordWrap(True)
        self.setFixedWidth(340)
        self.adjustSize()
        self._effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._effect)
        self._effect.setOpacity(0.0)
        self._duration = duration

    def show_toast(self):
        parent = self.parentWidget()
        if parent:
            x = parent.width() - self.width() - 20
            y = parent.height() - self.height() - 20
            self.move(max(x, 10), max(y, 10))
        self.show()
        self.raise_()
        self._anim = QPropertyAnimation(self._effect, b"opacity")
        self._anim.setDuration(200)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.start()
        QTimer.singleShot(self._duration, self._fade_out)

    def _fade_out(self):
        self._anim2 = QPropertyAnimation(self._effect, b"opacity")
        self._anim2.setDuration(400)
        self._anim2.setStartValue(1.0)
        self._anim2.setEndValue(0.0)
        self._anim2.finished.connect(self.deleteLater)
        self._anim2.start()


def show_toast(parent, message, kind="info", duration=3000):
    t = Toast(parent, message, kind, duration)
    t.show_toast()
    return t
