"""Suggest a unique sibling without reserving or overwriting a file."""
from datetime import datetime
from pathlib import Path
import re
import secrets
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QFileDialog,QWidget,QLabel,QHBoxLayout,QLineEdit
from tti.inputs import Choice

MODES=('Date and time','Export number','Random ID','Label only')


def suggest(source, folder, label, mode, companion=False, stamp=None, token=None):
    text=re.sub(r'[<>:"/\\|?*\[\]\x00-\x1f]', '-',label).strip(' .')
    base=Path(source).stem
    if text:
        base=re.sub(r'_\['+re.escape(text)+r'(?:-(?:\d{3,}|[0-9a-f]{8}|[0-9]{8}-[0-9]{6}))*\]$','',base)
    if companion and not base.lower().endswith('_savedgames'):
        base+='_savedgames'
    stamp=stamp or datetime.now().strftime('%Y%m%d-%H%M%S')
    token=token or secrets.token_hex(4)
    end={'Date and time':stamp,'Random ID':token,'Label only':'','Export number':''}[mode]
    for i in range(1,100000):
        number=f'{i:03d}' if mode=='Export number' or i>1 else ''
        suffix='-'.join(item for item in (text,end,number) if item) or 'custom'
        candidate=Path(folder)/(base+'_['+suffix+'].miz')
        if not candidate.exists() and candidate.resolve()!=Path(source).resolve():
            return candidate
    raise ValueError('No free export name found. Choose another label.')


def export_summary(model, companion=False):
    """Summarize the output relative to the imported mission, including forced companion mode."""
    external = companion or model.use_saved
    counts = model.edit_counts()
    counts['Settings source'] = int(external != model.source.original)
    changed = '   •   '.join(f'{name} ({n})' for name, n in counts.items() if n)
    slots = sum(slot.count for slot in model.slots if slot.group_id not in model.disabled)
    slot_label = 'playable slot' if slots == 1 else 'playable slots'
    from tti.kneeboard import STYLES, MODES, style_key
    mode = model.kneeboard or MODES[2]
    if mode != MODES[2]:
        mode += ' / ' + STYLES[style_key(getattr(model,'kneeboard_style',None))]
        if model.startup_guides:
            from tti.startup import GUIDES
            count = len(model.startup_guides)
            pages = sum(len(GUIDES[k].pages) for k in model.startup_guides)
            mode += f' + {count} start guide' + ('s' if count != 1 else '')
            mode += f' ({pages} page' + ('s' if pages != 1 else '') + ')'
    source = ('Requires matching Lua files in ' + model.source.directory
              if external else 'Settings embedded in the MIZ')
    ship = model.us_carrier
    if ship and ship.edited:
        from tti.carrier_types import SHIPS
        source += '\nCVN-7X • ' + SHIPS[ship.selected] + (' • Follow mission era' if ship.follow else '')
    if model.mod_types:
        source += '\nInstall the aircraft mods in DCS before flying • ' + ', '.join(model.mod_types)
    return '\n'.join((
        f'{slots} {slot_label}   •   Kneeboard ({mode})   •   {source}',
        'Changes from imported mission\n'+changed if changed else 'No changes from the imported mission.',
    ))


class MissionSave(QFileDialog):
    def __init__(self,parent,source,companion=False,*,model=None):
        super().__init__(parent,'Export Saved Games companion' if companion else 'Export new mission',
                         str(source.parent),'DCS mission (*.miz)')
        self.setOption(QFileDialog.DontUseNativeDialog)
        self.setAcceptMode(QFileDialog.AcceptSave)
        self.setLabelText(QFileDialog.Accept, 'Export MIZ')
        self.setDefaultSuffix('miz')
        self.source=source
        self.model=model
        self.companion=companion
        self.stamp=datetime.now().strftime('%Y%m%d-%H%M%S')
        self.token=secrets.token_hex(4)
        self.prefs=QSettings('Through The Inferno','Mission Configurator')
        bar=QWidget()
        row=QHBoxLayout(bar)
        row.setContentsMargins(0,6,0,2)
        row.addWidget(QLabel('Export label'))
        self.tag=QLineEdit(str(self.prefs.value('export/label','custom')))
        self.tag.setPlaceholderText('Your name or mission variant')
        self.tag.setMaxLength(48)
        self.mode=Choice()
        self.mode.addItems(MODES)
        self.mode.setCurrentText(str(self.prefs.value('export/mode',MODES[0])))
        row.addWidget(self.tag,1)
        row.addWidget(self.mode)
        self.layout().addWidget(bar,self.layout().rowCount(),0,1,self.layout().columnCount())
        self.layout().addWidget(QLabel('Edit the file name above to override the suggestion. Existing files cannot be replaced.'),
                                self.layout().rowCount(),0,1,self.layout().columnCount())
        if model is not None:
            self.summary = QLabel()
            self.summary.setTextFormat(Qt.PlainText)
            self.summary.setWordWrap(True)
            self.summary.setText(export_summary(model, companion))
            self.summary.setAccessibleName('Mission export summary')
            self.summary.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.summary.setMargin(6)
            self.layout().addWidget(self.summary,self.layout().rowCount(),0,1,self.layout().columnCount())
        self.tag.textChanged.connect(self.refresh)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.directoryEntered.connect(self.refresh)
        self.refresh()
        self.resize(850,560)

    def refresh(self,*args):
        folder=self.directory().absolutePath()
        path=suggest(self.source,folder,self.tag.text(),self.mode.currentText(),self.companion,self.stamp,self.token)
        filename=self.findChild(QLineEdit,'fileNameEdit')
        if filename is not None:
            filename.setText(path.name)
        else:
            self.selectFile(path.name)

    def accept(self):
        if self.selectedFiles() and Path(self.selectedFiles()[0]).is_file():
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self,'File already exists','Choose a new filename. Your original and prior exports are preserved.')
            return
        super().accept()

    def choose(self):
        from tti.zones import no_convoy_starts
        if no_convoy_starts(self.model):
            from PySide6.QtWidgets import QMessageBox
            if QMessageBox.warning(self.parentWidget(), 'No Ground Convoy Starts',
                    'Ground convoy missions are enabled, but there are no usable spawn points. '
                    'Add a start under Mission Map Editor → Convoys to make them available.\n\n'
                    'Export anyway?', QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
                return ''
        if not self.exec():
            return ''
        self.prefs.setValue('export/label',self.tag.text())
        self.prefs.setValue('export/mode',self.mode.currentText())
        return self.selectedFiles()[0]
