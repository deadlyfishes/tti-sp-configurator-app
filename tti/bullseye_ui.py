"""Mission-specific edits. Never carry a map position through a preset."""
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QVBoxLayout, QPushButton, QScrollArea
from tti.inputs import Choice, DecimalField
from tti.navigation import original, zone_points, formats, start, AIRFIELDS


class Bullseye(QScrollArea):
    def __init__(self):
        super().__init__()
        self.setWidgetResizable(True)
        content = QWidget()
        self.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setSpacing(14)
        layout.addWidget(QLabel('Blue bullseye', objectName='heading'))
        note = QLabel('Choose a reference or enter DCS coordinates in metres. Apply to stage a fixed point for Blue. '
                      'Export MIZ writes the change and updates the weather page. The start, Red bullseye and zones stay in place.')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.choice = Choice()
        self.choice.setAccessibleName('Blue bullseye reference')
        layout.addWidget(self.choice)
        row = QHBoxLayout()
        self.axes = []
        for label in ('X  /  North','Y  /  East'):
            row.addWidget(QLabel(label))
            field = DecimalField()
            field.setRange(-5000000,5000000)
            field.setDecimals(3)
            field.setSuffix(' m')
            field.setAccessibleName(label)
            field.valueChanged.connect(self.manual)
            row.addWidget(field,1)
            self.axes.append(field)
        layout.addLayout(row)
        self.preview = QLabel()
        self.preview.setStyleSheet('font-size:15px; color:#b5dcec;')
        layout.addWidget(self.preview)
        controls = QHBoxLayout()
        self.apply = QPushButton('Apply position')
        self.restore = QPushButton('Restore original')
        controls.addWidget(self.apply)
        controls.addWidget(self.restore)
        controls.addStretch()
        layout.addLayout(controls)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        layout.addStretch()
        self.choice.currentIndexChanged.connect(self.choose)
        self.apply.clicked.connect(self.commit)
        self.restore.clicked.connect(self.reset)

    def bind(self,model):
        self.model = model
        self.initial = original(model)
        self.choice.blockSignals(True)
        self.choice.clear()
        self.choice.addItem('Custom DCS X / Y')
        for item in [self.choice,self.apply,self.restore,*self.axes]:
            item.setEnabled(bool(self.initial))
        self.preview.clear()
        if self.initial:
            self.choice.addItem('Original Blue bullseye',self.initial)
            if model.bullseye:
                self.choice.addItem('Edited Blue bullseye',model.bullseye)
            name,xy = start(model)
            if xy:
                self.choice.addItem('Start  /  '+name,xy)
            for _,name,x,y,*_ in sorted(AIRFIELDS.get(model.weather.theatre,[]),key=lambda r:r[1]):
                self.choice.addItem('Airfield  /  '+name,(x,y))
            for name,xy in zone_points(model).items():
                if name.startswith('MissionZone-'):
                    self.choice.addItem(name,xy)
            self.choice.setCurrentIndex(2 if model.bullseye else 1)
            self.choose()
        else:
            self.status.setText('No unambiguous Blue bullseye in this MIZ. Check the point in the DCS Mission Editor.')
        self.choice.blockSignals(False)

    def choose(self):
        xy = self.choice.currentData()
        if xy:
            for field,v in zip(self.axes,xy):
                field.blockSignals(True)
                field.setValue(v)
                field.blockSignals(False)
        self.refresh()

    def manual(self):
        self.choice.setCurrentIndex(0)
        self.refresh()

    def refresh(self):
        self.pending = self.choice.currentData() or tuple(field.value() for field in self.axes)
        rows = formats(self.model.weather.theatre,self.pending)
        self.preview.setText('\n'.join(f'{k}     {v}' for k,v in rows))
        changed = self.pending != (self.model.bullseye or self.initial)
        self.apply.setEnabled(changed)
        self.restore.setEnabled(bool(self.model.bullseye) or changed)
        self.status.setText('Preview only. Select Apply position before leaving this section.' if changed else
                            'Position applied to this mission. Export a new MIZ to save it.' if self.model.bullseye else
                            'Using the original Blue bullseye.')

    def commit(self):
        self.model.bullseye = None if self.pending == self.initial else self.pending
        self.bind(self.model)

    def reset(self):
        self.model.bullseye = None
        self.bind(self.model)
