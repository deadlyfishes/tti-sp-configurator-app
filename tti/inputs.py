"""Editing uses clicks, typing and keys. Wheel gestures belong to the scroll area."""
from PySide6.QtWidgets import QComboBox, QDoubleSpinBox, QSpinBox, QTimeEdit


class ScrollThrough:
    def wheelEvent(self, event):
        # Ignored wheel events propagate up through Qt, including from a focused
        # editor. A combo's open popup has its own scrollable view.
        event.ignore()


class Choice(ScrollThrough, QComboBox):
    pass


class IntegerField(ScrollThrough, QSpinBox):
    pass


class DecimalField(ScrollThrough, QDoubleSpinBox):
    pass


class TimeField(ScrollThrough, QTimeEdit):
    pass
