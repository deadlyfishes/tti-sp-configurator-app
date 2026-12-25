"""An optional questionnaire. Navigation and previews never write to the mission."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QFrame,QPushButton,
    QScrollArea,QStackedWidget,QTableWidget,QTableWidgetItem,QHeaderView,QAbstractItemView,
    QSizePolicy,QMessageBox,QGraphicsOpacityEffect)
from tti.dropdowns import MenuCombo
from tti.quickstart import Proposal,RANGES

YN = [('yes','Yes'),('no','No')]
START = [('auto','Automatic'),('manual','Manual • F10')]
PAGES = [
 ('Aircraft',[
 ('kind','What do you fly?', [('fixed','Fixed-wing aircraft'),('Helicopter','Helicopters'),('CAP','Fighters'),('Attacker','Attack aircraft'),('Transport','Transports'),('WWII','WWII aircraft')],
  'Filter currently available slots. Keep current to fly a mix of types.'),
 ('era','Which era do you prefer?', [('modern','Modern • F/A-18 and Cold War'),('cold_war','Cold War • F-4'),('korean_war','Korean War • F-86'),('ww2','World War II • P-51')],
  'Sets the mission era and filters player slots. Modern keeps Cold War aircraft too. Unclassified types may be excluded.'),
 ('base','Where do you want to start?', [('carrier','Carrier only')],
  'Carrier only disables land starts. It needs a matching slot on an enabled ship. No aircraft are moved.'),
 ('role','What is your primary role?', [('cap','Air patrol • CAP'),('multi','Multirole'),('attack','Ground attack'),('rescue','Rescue and logistics')],
  'CAP favors air starts, attack favors ground starts and multirole starts both. Rescue enables CTLD, CSAR, cargo and infantry tasks. Override starts on the next page.')]),
 ('Missions',[
 ('air','What kind of air fight do you want?', [('mixed','Standard mix • Good skill'),('easy','Easier • short-range CAP'),('hard','Very hard • strong fighters'),('ace','I’m insane • Ace Hunt'),('quiet','Avoid enemy air starts')],
  'Ace Hunt favors hard fighters at Excellent skill and calls aces after one kill. Avoid turns off automatic enemy air and bomber starts.'),
 ('ground','Which ground missions interest you?', [('soft','Light targets • vehicles and APCs'),('easy','Easy'),('hard','Hard'),('both','Easy and Hard'),('all','All • include SEAD and helicopters')],
  'Selects automatic ground tasks unless you choose Manual below. Light targets also trims the Easy pool and removes its air defenses.'),
 ('air_start','When should enemy air patrols spawn?', START,
  'Automatic starts CAP and intercepts. Manual turns off automatic air starts and kill-triggered aces. Avoid takes priority.'),
 ('ground_start','How should ground missions begin?', START,
  'Automatic uses your selection or Easy and Hard. Manual leaves ground, anti-ship and convoy starts to F10.'),
 ('distance','How far do you like to fly?', [(r,r.replace('-','–')+' NM'+(' • short hops' if r=='5-20' else '')) for r in RANGES],
  'Sets all five ground distance bands, including helicopter tasks. This does not move objectives or change air patrol distances.')]),
 ('Activity',[
 ('support','How much friendly support do you want?', [('full','CAP and ground reinforcements'),('little','A little • CAP on request'),('none','No backup CAP or battalions')],
  'Controls friendly backup CAP and ground battalions. Tankers, AWACS and rescue services are separate.'),
 ('ships','Start anti-ship missions automatically?',YN,'Manual ground starts override ship and convoy selections.'),
 ('convoys','Start ground convoys automatically?',YN,'Hunt moving targets on roads.'),
 ('sea','Start ship convoys automatically?',YN,'Use this on maps with sea routes.'),
 ('tic','Allow random Troops in Contact events?',YN,'Friendly units can call for help. The separate manual menu is unchanged.'),
 ('drops','Allow troop drops at infantry missions?',YN,'Yes also enables AI transport operations.'),
 ('bombers','Allow enemy airbase bombers?',YN,'Avoid enemy air starts takes priority.')]),
 ('Performance',[
 ('pc','What kind of PC are you flying on?', [('high','High-end simulator • no reductions'),('mid','Mid-range • less civilian traffic'),('low','Low-end • fewer background flights'),('potato','Potato • minimal background traffic')],
  'Mid-range disables random civilian traffic. Low-end also removes random large military traffic, the static CVN deck template and landing-triggered fighters. Potato also disables random fighter traffic, Blue fighter spawns and splash damage.')])
]


def label(text,style=''):
    w=QLabel(text)
    w.setWordWrap(True)
    if style:
        w.setObjectName(style)
    return w


class Quickstart(QWidget):
    def __init__(self,window):
        super().__init__()
        self.window=window
        self.session=None
        self.plan=None
        self.inputs={}
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        info=QFrame(objectName='panel')
        guidance=QHBoxLayout(info)
        guidance.setContentsMargins(12,8,12,8)
        guidance.setSpacing(10)
        icon=QLabel('i',objectName='kicker')
        icon.setAlignment(Qt.AlignCenter)
        icon.setFixedSize(18,18)
        icon.setStyleSheet('font-size:13px; font-weight:700; letter-spacing:0; border:1px solid; border-radius:9px; padding:0;')
        guidance.addWidget(icon,0,Qt.AlignTop)
        copy=QVBoxLayout()
        copy.setSpacing(3)
        copy.addWidget(QLabel('Recommended Experience',objectName='kicker'))
        copy.addWidget(label(
            'Try the TTI mission defaults first for a balanced, immersive flight. '
            'No single preset fits every pilot’s hardware, flying style and preferences. '
            'This optional wizard gives you a starting point as you learn TTI. '
            'You can review and customize every suggestion before exporting your mission.'))
        guidance.addLayout(copy,1)
        root.addWidget(info)
        choice=QHBoxLayout()
        root.addLayout(choice)
        self.manual=QPushButton('Keep Defaults or Customize Manually')
        self.opt_in=QPushButton('Use Quickstart Wizard')
        for button,enabled in ((self.manual,False),(self.opt_in,True)):
            button.setCheckable(True)
            button.clicked.connect(lambda _,active=enabled:self.set_active(active))
            choice.addWidget(button,1)
        self.manual.setToolTip('Turn off the wizard and clear its answers. All edits already in the editor stay in place.')
        self.opt_in.setToolTip('Preview a few suggested edits before applying them to the regular workspaces.')
        self.status=QLabel(objectName='kicker')
        choice.addSpacing(6)
        choice.addWidget(self.status)
        self.form=QWidget()
        root.addWidget(self.form,1)
        self.fade=QGraphicsOpacityEffect(self.form)
        self.form.setGraphicsEffect(self.fade)
        root=QVBoxLayout(self.form)
        root.setContentsMargins(0,0,0,0)
        top=QHBoxLayout()
        root.addLayout(top)
        self.steps=[]
        self.pages=QStackedWidget()
        for i,(title,questions) in enumerate(PAGES+[('Review',[])]):
            b=QPushButton(f'{i+1}  {title}')
            b.setCheckable(True)
            b.clicked.connect(lambda _,n=i:self.show_step(n))
            self.steps.append(b)
            top.addWidget(b,1)
            if not questions:
                continue
            scroll=QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            body=QFrame(objectName='panel')
            layout=QVBoxLayout(body)
            layout.setContentsMargins(16,12,16,12)
            layout.setSpacing(12)
            for key,title,options,helptext in questions:
                row=QHBoxLayout()
                block=QVBoxLayout()
                question=label(title)
                question.setStyleSheet('font-weight:600;')
                block.addWidget(question)
                block.addWidget(label(helptext,'muted'))
                row.addLayout(block,3)
                combo=MenuCombo()
                combo.setAccessibleName(title)
                combo.setToolTip(helptext)
                combo.setSizePolicy(QSizePolicy.Ignored,QSizePolicy.Fixed)
                combo.addItem('Keep current' if key not in ('air_start','ground_start') else 'Use role or current',None)
                for value,name in options:
                    combo.addItem(name,value)
                combo.currentIndexChanged.connect(self.invalidate)
                self.inputs[key]=combo
                row.addWidget(combo,2)
                layout.addLayout(row)
            if i==3:
                layout.addSpacing(8)
                layout.addWidget(label('Before reducing activity','kicker'))
                layout.addWidget(label('Disabling traffic, deck crews and background aircraft can make the living world feel much quieter. These are suggestions, not measured performance estimates. Try one level at a time. High-end leaves performance settings untouched.'))
            layout.addStretch()
            scroll.setWidget(body)
            self.pages.addWidget(scroll)
        review=QFrame(objectName='panel')
        layout=QVBoxLayout(review)
        self.summary=label('')
        warnings=QScrollArea()
        warnings.setFrameShape(QFrame.NoFrame)
        warnings.setWidgetResizable(True)
        warnings.setMaximumHeight(103)
        warnings.setWidget(self.summary)
        layout.addWidget(warnings)
        self.table=QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(['Area','Editor setting','Current','Proposed'])
        head=self.table.horizontalHeader()
        head.setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        layout.addWidget(self.table,1)
        self.pages.addWidget(review)
        root.addWidget(self.pages,1)
        bar=QHBoxLayout()
        root.addLayout(bar)
        self.reset_button=QPushButton('Clear answers')
        self.reset_button.clicked.connect(self.reset)
        bar.addWidget(self.reset_button)
        bar.addStretch()
        self.back=QPushButton('Back')
        self.back.clicked.connect(lambda:self.show_step(self.pages.currentIndex()-1))
        bar.addWidget(self.back)
        self.next=QPushButton()
        self.next.clicked.connect(self.advance)
        bar.addWidget(self.next)
        self.set_active(False)

    def set_active(self,active):
        self.manual.setChecked(not active)
        self.opt_in.setChecked(active)
        self.form.setEnabled(active)
        self.fade.setOpacity(1.0 if active else 0.55)
        self.fade.setEnabled(not active)
        self.status.setText('Wizard on' if active else 'Wizard off')
        self.status.setToolTip('Turning the wizard off clears your answers. All edits already in the editor stay in place.')
        if not active:
            self.reset()
        for b in (self.manual,self.opt_in):
            b.setStyleSheet('font-weight:700; border:2px solid #67c9ef;' if b.isChecked() else '')

    def bind(self):
        if self.session is not self.window.session:
            self.session=self.window.session
            self.set_active(False)
        elif self.pages.currentIndex()==len(PAGES):
            self.show_step(len(PAGES))

    def invalidate(self):
        self.plan=None

    def reset(self):
        for combo in self.inputs.values():
            combo.setCurrentIndex(0)
        self.plan=None
        self.table.setRowCount(0)
        self.show_step(0)

    def show_step(self,n):
        self.pages.setCurrentIndex(n)
        for i,b in enumerate(self.steps):
            b.setChecked(i==n)
        self.back.setEnabled(n>0)
        self.next.setEnabled(True)
        if n<len(PAGES):
            self.next.setText('Review changes' if n==len(PAGES)-1 else 'Next  →')
            return
        self.next.setText('Apply to editor')
        self.next.setEnabled(False)
        self.plan=None
        self.table.setRowCount(0)
        answers={key:c.currentData() for key,c in self.inputs.items() if c.currentData()}
        try:
            self.plan=Proposal(self.session,answers,self.window.player_class)
        except (ValueError,KeyError,IndexError) as exc:
            self.summary.setText('Could not prepare this mission. '+str(exc))
            return
        p=self.plan
        p.rows.sort(key=lambda row:row[0]=='Player Aircraft')
        self.table.setRowCount(len(p.rows))
        for i,row in enumerate(p.rows):
            for j,value in enumerate(row):
                cell=QTableWidgetItem(value)
                cell.setToolTip(value)
                self.table.setItem(i,j,cell)
        self.table.scrollToTop()
        title=(f'{len(p.rows)} proposed changes • Apply as one undo step. Export a new MIZ when ready.'
               if p.rows else 'No changes proposed. Choose a preference or keep the original experience.')
        self.summary.setText('\n'.join([*p.errors,title,*p.notes]))
        if p.errors:
            self.summary.setStyleSheet('color:#ffbc87')
            self.next.setText('Check choices')
        else:
            self.summary.setStyleSheet('')
        self.next.setEnabled(bool(p.rows) and not p.errors)

    def advance(self):
        if not self.form.isEnabled():
            return
        n=self.pages.currentIndex()
        if n<len(PAGES):
            self.show_step(n+1)
            return
        w=self.window
        if not self.plan or self.session is not w.session:
            self.bind()
            return
        w.capture_edits()
        try:
            self.plan.apply()
        except ValueError as exc:
            self.show_step(n)
            QMessageBox.information(self,'Review Quickstart',str(exc))
            return
        w.capture_edits()
        self.session.current.title='Quickstart setup'
        w.update_history()
        w.sync_edit_status()
        w.refresh_validation()
        self.set_active(False)
        w.review_changes()
        w.statusBar().showMessage('Quickstart applied. Continue editing, Undo, or export a new MIZ.',7000)
