"""Aircraft picker and references for the optional DCS start sheets."""
from html import escape
import re

from PySide6.QtCore import Qt, QUrl
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QLabel, QLineEdit,
                               QScrollArea, QVBoxLayout, QWidget)

from tti.dcs import FOLDER
from tti.startup import GUIDES, ORIGIN


def personal_recommendation():
    # A separate reading suggestion. Never include it in a card's source list.
    message = source_label()
    message.setAccessibleName('Personal recommendation')
    message.setStyleSheet('border-top: 1px solid #52657a; padding-top: 7px')
    message.setText(
        '<b>Personal recommendation</b><br>'
        'I support Chuck’s work and wanted to share '
        '<a href="https://chucksguides.com/" style="color:#74ceff">Chuck’s Guides</a> with you. '
        'They’re well designed, easy to read and use, and consistently high quality. '
        'This edition of the TTI checklists was written independently, without using his guides.')
    return message


def search_key(text):
    return re.sub('[^a-z0-9]', '', text.casefold())


def source_text(guide, settings=None):
    links = list(guide.sources)
    note = '<br>'+escape(guide.manual) if guide.manual else ''
    if guide.local:
        folder = settings.value(FOLDER,'',type=str) if settings is not None else ''
        manual = guide.installed_manual(folder)
        file, _ = guide.local
        if manual:
            links.insert(0, ('Installed '+guide.manual_label, QUrl.fromLocalFile(str(manual)).toString()))
        else:
            note = '<br>'+escape(guide.manual_label)+'<br>Mods/aircraft/'+escape(file)
    if guide.reference_only:
        note += '<br>Training reference only. Follow the module’s startup lesson in DCS for the full sequence.'
    return ' &nbsp; · &nbsp; '.join(
        f'<a href="{escape(url)}" style="color:#74ceff">{escape(name)}</a>'
        for name,url in links) + note


def source_label():
    label = QLabel()
    label.setWordWrap(True)
    label.setTextFormat(Qt.RichText)
    label.setTextInteractionFlags(Qt.TextBrowserInteraction)
    label.setOpenExternalLinks(True)
    label.setAccessibleName('Start guide sources')
    return label


class GuidePicker(QDialog):
    def __init__(self, model, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Choose Quick Aircraft Start Guides')
        self.resize(540,570)
        layout = QVBoxLayout(self)
        hint = QLabel(ORIGIN+' Each guide adds 1–3 pages to everyone’s kneeboard.')
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Find an aircraft, for example F-18 or Hornet')
        self.search.setAccessibleName('Search aircraft start guides')
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        self.only = QCheckBox('Only show aircraft with enabled player slots')
        layout.addWidget(self.only)
        enabled = {typ for slot in model.slots if slot.group_id not in model.disabled
                   for typ in slot.aircraft.split(', ')}
        self.present = {k for k,g in GUIDES.items() if enabled.intersection(g.types)}
        self.only.setEnabled(bool(self.present))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        listing = QWidget()
        rows = QVBoxLayout(listing)
        self.boxes = {}
        for key in sorted(GUIDES, key=lambda k:(k not in self.present, GUIDES[k].title)):
            guide = GUIDES[key]
            count = len(guide.pages)
            description = 'Training reference' if guide.reference_only else f'{count} page' + ('s' if count != 1 else '')
            box = QCheckBox(f'{guide.title}  ·  {description}')
            box.setToolTip(' / '.join(guide.types) + '  •  ' + guide.sources[0][0])
            box.setChecked(key in model.startup_guides)
            box.toggled.connect(self.refresh)
            self.boxes[key] = box
            rows.addWidget(box)
        self.empty = QLabel('No matches. Try the aircraft name or clear the filter.')
        rows.addWidget(self.empty)
        rows.addStretch()
        scroll.setWidget(listing)
        layout.addWidget(scroll,1)
        self.count = QLabel()
        layout.addWidget(self.count)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.apply = buttons.button(QDialogButtonBox.Ok)
        self.apply.setText('Apply Guides')
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.search.textChanged.connect(self.refresh)
        self.only.toggled.connect(self.refresh)
        self.refresh()

    def selection(self):
        return tuple(k for k in GUIDES if self.boxes[k].isChecked())

    def refresh(self):
        query = search_key(self.search.text()).replace('fa18','f18')
        shown = hidden = 0
        for key, box in self.boxes.items():
            guide = GUIDES[key]
            terms = search_key(' '.join((guide.title, key, *guide.types))).replace('fa18','f18')
            visible = (not self.only.isChecked() or key in self.present) and query in terms
            box.setVisible(visible)
            shown += visible
            hidden += box.isChecked() and not visible
        self.empty.setVisible(not shown)
        selected = self.selection()
        pages = sum(len(GUIDES[k].pages) for k in selected)
        self.count.setText(f'{len(selected)} selected   •   {pages} page' + ('s' if pages != 1 else '')
                           + (f'   •   {hidden} hidden by filter' if hidden else ''))
        self.apply.setEnabled(bool(selected))
