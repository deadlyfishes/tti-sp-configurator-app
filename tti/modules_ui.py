"""Local hints about installation, never a licence or entitlement check."""
from pathlib import Path
import json
import re
from PySide6.QtCore import Qt,QSettings
from PySide6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QTableWidget,
    QTableWidgetItem,QHeaderView,QPushButton,QFileDialog,QMessageBox,QAbstractItemView)
from tti.datapack import player_details

ALIASES={
 'HEATBLUR_F-14 F14 F-14':['F-14A-135-GR','F-14B'],
 'HEATBLUR_F-14BU F14BU':['F-14BU'],
 'FA-18C':['FA-18C_hornet'],'F-16C':['F-16C_50'],'F-4E HEATBLUR_F-4E':['F-4E-45MC'],
 'F-5E F-5E_2024':['F-5E-3'],'F-86F':['F-86F Sabre'],'AH-64D':['AH-64D_BLK_II'],
 'SPITFIRE-MKIX SpitfireLFMkIX':['SpitfireLFMkIX','SpitfireLFMkIXCW'],
 'P-51D':['P-51D','P-51D-30-NA'],'P-47D':['P-47D-30','P-47D-40'],
 'SA342':['SA342L','SA342M','SA342Minigun','SA342Mistral'],
 'MIRAGE-F1 MirageF1':['Mirage-F1CE','Mirage-F1EE'],'L-39':['L-39C','L-39ZA'],
 'MI-8MTV2':['Mi-8MT'],'DEKA_JF-17':['JF-17'],'POLYCHOPSIM_OH58D OH-58D':['OH58D'],
 'MAGNITUDE3_F4U-1D F4U-1D':['F4U-1D','F4U-1D_CW'],'OCTOPUSG_LA-7':['La-7'],
 'GRINNELLI_F-100D':['F-100D'],'C-101':['C-101CC'],'CH-47F':['CH-47Fbl1'],
 'SU-25A':['Su-25'],'MIG-29':['MiG-29A','MiG-29S','MiG-29G'],
 'FC3 FlamingCliffs3':['A-10A','F-15C','Su-25','Su-27','Su-33','J-11A','MiG-29A','MiG-29G','MiG-29S'],
 'SU-27':['Su-27','J-11A'],'F-15E':['F-15ESE'],'AV8BNA AV8B':['AV8BNA'],
 'MOSQUITO-FB-MK-VI':['MosquitoFBMkVI'],'C-130J':['C-130J-30']
}


def norm(value):
    return re.sub('[^a-z0-9]','',value.casefold())


def matches(ids,aircraft):
    found={norm(x) for x in ids}
    return norm(aircraft) in found or any(aircraft in types and any(norm(x) in found for x in keys.split())
                                           for keys,types in ALIASES.items())


def scan(path):
    path=Path(path)
    ids=set()
    cfg=path/'autoupdate.cfg' if path.is_dir() else path
    if cfg.is_file():
        if cfg.stat().st_size>4*1024*1024:
            raise ValueError('Choose the DCS autoupdate.cfg file.')
        data=json.loads(cfg.read_text(encoding='utf-8-sig'))
        if not isinstance(data,dict) or not isinstance(data.get('modules'),list):
            raise ValueError('This file does not contain a DCS modules list.')
        ids.update(s for s in data['modules'] if isinstance(s,str))
    if path.is_dir():
        directory=path/'Mods'/'aircraft'
        if path.name.casefold()=='aircraft':
            directory=path
        if directory.is_dir():
            ids.update(d.name for d in directory.iterdir() if d.is_dir() and (d/'entry.lua').is_file())
    if not ids:
        raise ValueError('Select the DCS installation folder, Mods/aircraft or autoupdate.cfg.')
    return ids


def discover():
    from PySide6.QtCore import QDir
    for drive in QDir.drives():
        for name in ('DCS World','DCS World OpenBeta','Program Files/Eagle Dynamics/DCS World',
                     'Program Files/Eagle Dynamics/DCS World OpenBeta','SteamLibrary/steamapps/common/DCSWorld',
                     'Program Files (x86)/Steam/steamapps/common/DCSWorld'):
            folder=Path(drive.absoluteFilePath())/name
            if (folder/'autoupdate.cfg').is_file() or (folder/'Mods/aircraft').is_dir():
                yield folder


def favorites():
    return set(QSettings('Through The Inferno','Mission Configurator').value('aircraft/confirmed',[],type=list))


class Modules(QDialog):
    def __init__(self,parent,model):
        super().__init__(parent)
        self.setWindowTitle('My Modules')
        self.resize(740,580)
        self.model=model
        self.saved=favorites()
        slots = {}
        for slot in model.slots:
            slots.setdefault(slot.aircraft, slot)
        names = {typ: player_details(getattr(parent, 'pack', None), slot)[0] for typ, slot in slots.items()}
        self.types=sorted(slots, key=lambda typ: (names[typ].casefold(), typ))
        layout=QVBoxLayout(self)
        title=QLabel('My aircraft',objectName='heading')
        layout.addWidget(title)
        note=QLabel('Check the aircraft you fly. Installation hints can include trials, disabled modules or mods. '
                    'They cannot verify purchases. Only checked aircraft IDs are saved locally. No upload or account login.')
        note.setWordWrap(True)
        layout.addWidget(note)
        bar=QHBoxLayout()
        layout.addLayout(bar)
        for title,fn in [('Find DCS',self.find),('Choose folder…',self.folder),('Open autoupdate.cfg…',self.file)]:
            button=QPushButton(title)
            button.clicked.connect(fn)
            bar.addWidget(button)
        self.info=QLabel('Review your list manually or select a local installation.')
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        self.search=QLineEdit()
        self.search.setPlaceholderText('Find an aircraft or slot…')
        layout.addWidget(self.search)
        t=self.table=QTableWidget(len(self.types),3)
        t.setHorizontalHeaderLabels(['I Fly This','Mission Slot','Installation Hint'])
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        t.verticalHeader().hide()
        t.setColumnWidth(0,235)
        t.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch)
        t.setColumnWidth(2,155)
        for i,typ in enumerate(self.types):
            item=QTableWidgetItem(names[typ])
            item.setToolTip(f'{names[typ]}\nDCS type: {typ}')
            item.setCheckState(Qt.Checked if typ in self.saved else Qt.Unchecked)
            t.setItem(i,0,item)
            t.setItem(i,1,QTableWidgetItem(slots[typ].name))
            t.setItem(i,2,QTableWidgetItem('Not checked'))
        self.search.textChanged.connect(self.filter)
        layout.addWidget(t)
        buttons=QHBoxLayout()
        layout.addLayout(buttons)
        for name,fn in [('Cancel',self.reject),('Save list',self.save),('Enable only checked aircraft…',self.apply)]:
            button=QPushButton(name)
            button.clicked.connect(fn)
            buttons.addWidget(button)

    def filter(self,text):
        for i,typ in enumerate(self.types):
            fields = (self.table.item(i,0).text(), self.table.item(i,1).text(), typ)
            self.table.setRowHidden(i,text.casefold() not in ' '.join(fields).casefold())

    def find(self):
        choices=list(discover())
        if len(choices)==1:
            self.read(choices[0])
        elif choices:
            from PySide6.QtWidgets import QInputDialog
            choice,ok=QInputDialog.getItem(self,'DCS installation','Choose an installation',list(map(str,choices)),0,False)
            if ok:
                self.read(choice)
        else:
            self.info.setText('No installation in common locations. Choose a folder or configuration file.')

    def folder(self):
        self.read(QFileDialog.getExistingDirectory(self,'Choose DCS World or Mods/aircraft'))

    def file(self):
        self.read(QFileDialog.getOpenFileName(self,'Read local module IDs','','DCS configuration (*.cfg)')[0])

    def read(self,path):
        if not path:
            return
        try:
            ids=scan(path)
        except (ValueError,OSError) as exc:
            self.info.setText('Cannot read module list. '+str(exc))
            return
        count=0
        for i,typ in enumerate(self.types):
            found=matches(ids,typ)
            self.table.item(i,2).setText('Detected' if found else 'No match')
            if found:
                count+=1
                self.table.item(i,0).setCheckState(Qt.Checked)
        self.info.setText(f'{path}  •  {count} matches added. Review the checkboxes before applying. No slots changed yet.')

    def selected(self):
        return {typ for i,typ in enumerate(self.types) if self.table.item(i,0).checkState()==Qt.Checked}

    def save(self):
        QSettings('Through The Inferno','Mission Configurator').setValue('aircraft/confirmed',sorted((self.saved-set(self.types))|self.selected()))
        self.accept()

    def apply(self):
        selected=self.selected()
        if not selected:
            self.info.setText('Check at least one aircraft before applying.')
            return
        from tti.carrier_slots import blocked_slots
        from tti.carrier_ui import availability
        disabled = {s.group_id for s in self.model.slots if s.safe and s.aircraft not in selected}
        disabled.update(blocked_slots(self.model))
        kept=sum(s.count for s in self.model.slots if s.group_id not in disabled)
        message=f'Keep {kept} player slots available? This replaces the current availability selection. Mixed groups stay unchanged.'
        if blocked_slots(self.model):
            message += ' Slots on disabled carriers stay off.'
        if QMessageBox.question(self,'Apply my aircraft',message,QMessageBox.Yes|QMessageBox.Cancel,QMessageBox.Cancel)==QMessageBox.Yes:
            availability(self, self.model, disabled)
            self.save()
