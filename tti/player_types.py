"""Multi-select view filter for player slots. It never edits the mission."""
from collections import Counter

from PySide6.QtCore import Signal, QSize, QSignalBlocker
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QCheckBox, QFrame, QHBoxLayout, QLabel, QPushButton

from tti.unit_icons import unit_pixmap


# Keep catalogue names intact so existing artwork and data packs still work.
TYPES = {'CAP': 'Fighter', 'Attacker': 'Attacker', 'Transport': 'Transport',
         'Helicopter': 'Helicopter', 'WWII': 'WWII', 'Bomber': 'Bomber', 'Other': 'Other'}
TYPE_ORDER = {label: rank for rank, label in enumerate(TYPES.values())}


def player_order(row):
    """Follow the filter bar, preserving mission order for identically named slots."""
    _, columns, _ = row
    return TYPE_ORDER[columns[-1]], columns[0].casefold()


def player_type(classification):
    return TYPES.get(classification, 'Other')


class PlayerTypeFilter(QFrame):
    changed = Signal()

    def __init__(self):
        super().__init__(objectName='panel')
        line = QHBoxLayout(self)
        line.setContentsMargins(12, 6, 10, 6)
        line.setSpacing(13)
        line.addWidget(QLabel('TYPE', objectName='metricLabel'))
        self.boxes = {}
        for key, name in TYPES.items():
            box = QCheckBox(name)
            box.setAccessibleName('Show ' + name)
            box.setIcon(QIcon(unit_pixmap(key, 22)))
            box.setIconSize(QSize(22, 22))
            box.setToolTip('Show ' + name + ' slots. Check multiple types to combine them.')
            box.toggled.connect(self.update_selection)
            self.boxes[name] = box
            line.addWidget(box)
        line.addStretch()
        self.all = QPushButton('All Types', objectName='photoControl')
        self.all.setToolTip('Clear the type filter. Search and Modified Only still apply.')
        self.all.clicked.connect(self.clear)
        line.addWidget(self.all)

    def bind(self, rows):
        counts = Counter()
        for slot, columns, _ in rows:
            counts[columns[-1]] += slot.count
        for name, box in self.boxes.items():
            box.setText(f'{name} ({counts[name]})')
            box.setVisible(name not in ('Other', 'Bomber') or bool(counts[name]))
            box.setEnabled(bool(counts[name]))
            if not counts[name]:
                with QSignalBlocker(box):
                    box.setChecked(False)
        self.all.setEnabled(bool(self.selected()))

    def selected(self):
        return {name for name, box in self.boxes.items() if box.isChecked()}

    def update_selection(self):
        self.all.setEnabled(bool(self.selected()))
        self.changed.emit()

    def clear(self):
        for box in self.boxes.values():
            with QSignalBlocker(box):
                box.setChecked(False)
        self.update_selection()
