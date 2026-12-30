from tti.dropdowns import MenuCombo, SectionCombo, StartCellDelegate
import re,sys,json,pathlib,traceback,copy
from tti.inputs import IntegerField, DecimalField
from PySide6.QtCore import Qt, QSize, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import *
from tti.core import Mission,fields,quote,unquote,ROOT
from tti.presentation import human,choices,display,aircraft
from tti.pool_tools import countries, metadata
from tti.classification import artwork_class
from tti.rosters import pool_name,pool_side
from tti.operations import rat_group, rat_side, Liveries
from tti.carrier_settings import AUDIENCES, WIND_LABELS
from tti.operation_ui import WindDialog, LiveryDialog
from tti.player_eras import ERA_NOTE, matches_era
from tti.band_references import REFERENCE_KEYS
from tti.player_types import PlayerTypeFilter, player_order, player_type
from tti.carrier_slots import SHIPS, blocked_slots
from tti.carrier_ui import availability, lock_decks, slot_checkbox, USCarrierPicker
from tti.catalog import era_index,unit,player_era,origin,unit_type
from tti.photos import player_picture,unit_picture
from tti.datapack import empty,load,setting,decorate,player_details
from tti.pack_editor import PackEditor
from tti.categories import category
from tti.qol import *
from tti.compatibility import VERSION
from tti import native_jtac, tic
from tti.lua_audit import notices
from tti.identity import identity,briefing,fallback,ERAS,era_field,current_era
from PySide6.QtCore import QSignalBlocker
from tti.bands import COLORS as BAND_COLORS, FIELD_ORDER
from tti.classification import CLASSES,classify,flag_paths,origin_text
from tti.unit_icons import unit_pixmap
from tti.custom_images import cached_photo
from PySide6.QtGui import QPainter,QColor
from PySide6.QtCore import QRect
from tti.custom_images import choose_photo
from tti.recap import snapshot,report,PAGE_NAMES
from tti.edit_session import EditSession, AREAS
from tti.setting_finder import SettingFinder, favorite_id
from PySide6.QtCore import QEvent
from tti.menu_bar import WorkspaceMenus

STYLE="""
QWidget {background:#101722;color:#d9e5f1;font-size:14px;}
QMainWindow,QStackedWidget {background:#101722;}
QLabel#brand {font-size:24px;font-weight:800;color:#5ed4e5;}
QLabel#missionHeading {font-size:21px;font-weight:700;color:#f1f7ff;}
QLabel#heading {font-size:28px;font-weight:700;color:#f1f7ff;}
QLabel#muted {color:#8ea4ba;}
QFrame#panel {background:#192638;border:1px solid #2a3e53;border-radius:9px;}
QPushButton {background:#22364c;border:1px solid #39536e;padding:10px 14px;border-radius:5px;font-weight:600;}
QPushButton:hover {background:#31516c;} QPushButton#primary {background:#137c91;color:white;border:1px solid #34b1c3;}
QListWidget,QTableWidget,QPlainTextEdit {background:#162231;border:1px solid #2b4055;border-radius:5px;alternate-background-color:#1b293a;selection-background-color:#24556b;}
QListWidget::item {padding:11px;} QListWidget#compactRoster::item {padding:3px;} QListWidget::item:selected {background:#244b62;color:#8ee8f3;}
QHeaderView::section {background:#25374b;color:#a8c5d9;padding:8px;border:none;border-bottom:1px solid #3a536a;}
QComboBox {combobox-popup: 0;}
QLineEdit,QComboBox {background:#1a2a3c;padding:8px;border:1px solid #385068;border-radius:5px;}
QCheckBox::indicator {width:18px;height:18px;border:1px solid #7791a8;border-radius:3px;background:#182535;}
QCheckBox::indicator:checked {background:#39b7c8;border:2px solid #9be7ec;}
QStatusBar {color:#a5bbc9;}
QSpinBox::up-button,QDoubleSpinBox::up-button {width:20px;background:#456078;}
QSpinBox::down-button,QDoubleSpinBox::down-button {width:20px;background:#456078;}
QSpinBox::up-arrow,QDoubleSpinBox::up-arrow {image:url(assets/up.svg);width:12px;height:12px;}
QSpinBox::down-arrow,QDoubleSpinBox::down-arrow {image:url(assets/down.svg);width:12px;height:12px;}
QSpinBox,QDoubleSpinBox {background:#1a2a3c;color:#d9e5f1;border:1px solid #385068;padding:3px;}
QSlider::groove:horizontal {height:5px;background:#344d64;border-radius:2px;}
QSlider::handle:horizontal {background:#5ed4e5;width:14px;margin:-5px 0;border-radius:7px;}
QScrollBar:vertical {background:#162231;width:11px;margin:0;border:none;}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical,
QScrollBar::add-page:horizontal,QScrollBar::sub-page:horizontal {background:#162231;border:none;}
QScrollBar::handle:vertical:hover,QScrollBar::handle:horizontal:hover {background:#6998b9;}
QAbstractScrollArea::corner {background:#162231;}
QScrollBar::handle:vertical {background:#456078;border-radius:5px;min-height:25px;}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0px;}
QScrollBar:horizontal {background:#162231;height:11px;margin:0;border:none;}
QScrollBar::handle:horizontal {background:#456078;border-radius:5px;min-width:25px;}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0px;}
"""
from tti.appearance import WorkspaceDelegate, add_scroll_fades, configure_fonts, decorate_navigation, shadow
from tti.window_frame import ConfiguratorFrame
from tti.flightdeck import FlightDeck, THEME
from tti import themes
STYLE += THEME


def install_theme(app):
    # Keep Qt's native Windows hover/focus plates out of the custom dark theme.
    app.setStyle('Fusion')
    configure_fonts(app)
    app.setStyleSheet(themes.configured_style(STYLE, themes.saved()))

def label(text,name=''):
    w=QLabel(text); w.setObjectName(name); w.setWordWrap(True); return w
BRAND = ROOT / 'assets' / 'brand'

def logo(filename, width, fallback):
    widget = QLabel(fallback)
    widget.setAccessibleName(fallback)
    if filename == 'banner.webp':
        widget.setStyleSheet('background: qradialgradient(cx:0.53,cy:0.54,radius:0.46,fx:0.53,fy:0.54,stop:0 rgba(239,246,255,165),stop:0.62 rgba(225,235,245,105),stop:1 transparent);')
    pixmap = QPixmap(str(BRAND / filename))
    if not pixmap.isNull():
        # Keep a high-resolution copy for displays running at 150–200% scaling.
        scaled = pixmap.scaledToWidth(width * 2, Qt.SmoothTransformation)
        scaled.setDevicePixelRatio(2)
        widget.setPixmap(scaled)
        widget.setFixedSize(scaled.deviceIndependentSize().toSize())
    return widget

class TicNumber(DecimalField):
    def textFromValue(self,value):
        return self.locale().toString(value,'f',self.decimals()).rstrip('0').rstrip(self.locale().decimalPoint()) if self.decimals() else super().textFromValue(value)


class OriginDelegate(QStyledItemDelegate):
    """Keep the flag column in step with the country names, including three-way origins."""
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        # Keep the original height of the stacked flags even when the table
        # uses a smaller default icon size for the aircraft column.
        sizes = option.icon.availableSizes()
        if sizes:
            option.decorationSize = sizes[0]


def origin_icon(text, line_height):
    flags = [flag_paths(name) for name in text.split('\n')]
    if not any(flags):
        return QIcon()
    pix = QPixmap(19, line_height * len(flags))
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    for i, paths in enumerate(flags):
        if paths:
            y = i * line_height + (line_height - 13) // 2
            painter.drawPixmap(QRect(0, y, 19, 13), QPixmap(str(paths[0])))
    painter.end()
    return QIcon(pix)


class RosterItem(QListWidgetItem):
    def __lt__(self, other):
        return self.text().casefold() < other.text().casefold()

def data_pack_path():
    # Older installations may have a customized pack next to the executable.
    if getattr(sys, 'frozen', False):
        legacy = pathlib.Path(sys.executable).with_name('TTI-data.json')
        if legacy.is_file():
            return legacy
        return ROOT / 'TTI-data.json'
    return ROOT / 'data' / 'TTI-data.json'


class WorkspaceStack(QStackedWidget):
    """Hidden pages (especially Weather) should not force a taller window."""
    def minimumSizeHint(self):
        page = self.currentWidget()
        return page.minimumSizeHint().expandedTo(page.minimumSize()) if page else QSize()


class WorkspaceNavigation:
    # Keep stable page IDs for filters, presets, recap jumps and keyboard navigation.
    order=(0,1,16,2,3,10,4,5,13,6,7,8,9,11,14,12,15)
    def __init__(self,view):
        self.view=view

    def addItems(self,titles):
        self.view.addItems([titles[i] for i in self.order])
        decorate_navigation(self.view, self.order)

    def currentRow(self):
        row=self.view.currentRow()
        return self.order[row] if row>=0 else -1

    def setCurrentRow(self,page):
        self.view.setCurrentRow(self.order.index(page) if page>=0 else -1)

    def item(self,page):
        return self.view.item(self.order.index(page))

    def count(self):
        return self.view.count()


class DefenseCombo(MenuCombo):
    """Keep exact IDs in the expanded list while the closed control shows the name."""
    def initStyleOption(self, option):
        super().initStyleOption(option)
        option.currentText = option.currentText.partition('  ·  ')[0]


class Window(ConfiguratorFrame):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f'TTI Mission Configurator · v{VERSION}')
        self.setWindowIcon(QIcon(str(BRAND / 'tti.ico')))
        self.install_frame()
        self.setAcceptDrops(True)
        self.notice = QStatusBar()
        self.notice.setSizeGripEnabled(False)
        self.notice.hide()
        self.notice.messageChanged.connect(lambda text: self.notice.setVisible(bool(text)))
        self.pack = empty()
        # A sidecar data pack works with both source and PyInstaller builds.
        sidecar=data_pack_path()
        if sidecar.is_file():
            try:self.pack=load(sidecar)
            except Exception as e:self.notice.showMessage("Data Pack ignored: "+str(e))
        self.saved_pack = copy.deepcopy(self.pack)
        from tti.header_updates import HeaderUpdates
        self.header_updates = HeaderUpdates(self)
        self.build_workspace()
        self.fit_opening_window()

    def fit_opening_window(self):
        # Size the window for every workspace before the first paint.
        screen = self.screen().availableGeometry()
        nav = self.nav.view
        self.ensurePolished()
        for widget in self.rail.findChildren(QWidget):
            widget.ensurePolished()
        layout = self.rail.layout()
        layout.invalidate()
        fixed = layout.sizeHint().height() - nav.sizeHint().height()
        rows = sum(nav.sizeHintForRow(i) for i in range(nav.count()))
        height = fixed + rows + 2*nav.frameWidth()
        self.resize(min(1350,screen.width()-24), min(height,screen.height()-(24 if self.window_controls else 48)))

    def build_workspace(self):
        self.model = None
        self.exported_state = None
        self.last_export = None
        self.rows = []
        self.collapsed = set()
        self.era_index = {}
        self.mission_identity = None
        self.briefing_data = self.briefing_source = None
        self.selected_unit = None
        self.__dict__.pop('roster_source', None)
        self.deck=FlightDeck()
        self.session = None
        self.validation = None
        self.pins = set(self.deck.settings.value('settings/favorites', [], type=list) or [])
        from tti.welcome import Welcome, MissionDownload, OpenMissionButton
        self.welcome = Welcome(self)
        shell = QWidget()
        self.setCentralWidget(shell)
        self.position_controls()
        layout=QHBoxLayout(shell)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        self.rail=rail=QFrame()
        rail.setObjectName('rail')
        rail.setFixedWidth(246)
        layout.addWidget(rail)
        screen = self.screen().availableGeometry()
        side=QVBoxLayout(rail)
        short = screen.height() < 760
        side.setContentsMargins(14,5 if short else 16,14,5 if short else 14)
        if short:
            rail.setStyleSheet('QFrame#rail QPushButton {padding-top:2px; padding-bottom:2px;}')
        side.setSpacing(2 if short else 4 if screen.height() < 900 else 5)
        self.badge = logo('jet.webp', 75 if short else 106 if screen.height() < 900 else 146, 'Through The Inferno')
        side.addWidget(self.badge, 0, Qt.AlignHCenter)
        self.skin_logo=QLabel()
        self.skin_logo.setAccessibleName('Through The Inferno')
        self.skin_logo.hide()
        side.addWidget(self.skin_logo,0,Qt.AlignHCenter)
        self.app_version = QLabel(self.windowTitle(), objectName='muted')
        self.app_version.setAlignment(Qt.AlignCenter)
        self.app_version.setMinimumHeight(16)
        self.app_version.setStyleSheet('font-size:12px; font-weight:500; letter-spacing:0px;')
        side.addLayout(self.header_updates.version_row(self.app_version, 'app', centered=True))
        self.open_button = launch = OpenMissionButton(self.welcome.choose_mission, sidebar=True)
        side.addWidget(launch)
        side.addSpacing(0 if short else 6)
        self.workspace_title=label('WORKSPACE','kicker')
        side.addWidget(self.workspace_title)
        self.workspace_title.setVisible(not short)
        navigation=QListWidget()
        # Pick a fixed density at startup. Manual resizing never changes row spacing.
        if screen.height() < 1016:
            navigation.setStyleSheet('QListWidget#navigation::item {padding-top:1px;padding-bottom:1px;}')
        navigation.setObjectName('navigation')
        navigation.setItemDelegate(WorkspaceDelegate(navigation))
        navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        side.addWidget(navigation,1)
        self.nav=WorkspaceNavigation(navigation)
        self.nav.addItems(['Mission Overview','Documentation','Player Aircraft','General Mission Settings','Air-to-Air Missions','Air-to-Ground Missions','Random Air Traffic','Carrier Settings','CTLD & CSAR','AI Unit Loadouts & Liveries','Mission Map Editor','Weather & Time','Zeus Commands Workshop','Ground Mission Zones','Standard Mission Options','Kneeboard Workshop','Quickstart Config Wizard'])
        rail.setFixedWidth(max(246,navigation.sizeHintForColumn(0)+navigation.verticalScrollBar().sizeHint().width()+34))
        self.nav.view.currentRowChanged.connect(lambda _:self.page(self.nav.currentRow()))
        self.data_pack_button = data = QPushButton('Data Pack')
        data.hide()
        menu=QMenu(data)
        for title,fn in [('Edit / export data pack',self.edit_pack),('Save data pack',self.save_pack),('Load Data Pack',self.load_pack)]:
            menu.addAction(title,fn)
        menu.addSeparator()
        menu.addAction('Edit Supplied AI Liveries…',lambda: self.standalone_liveries(False))
        menu.addAction('Open AI Livery Lua…',lambda: self.standalone_liveries(True))
        data.setMenu(menu)
        side.addWidget(data)

        self.footer_download = MissionDownload(self.deck)
        self.footer_download.setIconSize(QSize(14, 14))
        self.footer_download.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.deck.controls.layout().addWidget(self.footer_download)
        QWidget.setTabOrder(self.deck.support, self.footer_download)
        side.addSpacing(4)
        self.dcs_button = QPushButton('Launch DCS', objectName='photoControl')
        self.dcs_button.setToolTip('Start DCS World. Choose the installation folder on first use or change it in App Settings.')
        self.dcs_button.clicked.connect(self.launch_dcs)
        side.addWidget(self.dcs_button)

        # Keep the same navigation rail while switching only the right pane.
        self.screens = WorkspaceStack()
        self.screens.addWidget(self.welcome)
        self.screens.addWidget(self.deck)
        right = QVBoxLayout()
        right.setSpacing(0)
        right.addWidget(self.screens,1)
        right.addWidget(self.notice)
        layout.addLayout(right,1)
        self.menu_bar = WorkspaceMenus(self)
        main=QVBoxLayout(self.deck)
        main.setContentsMargins(24,18,24,14)
        main.setSpacing(10)
        header=QFrame(); header.setObjectName('missionHeader'); hh=QHBoxLayout(header)
        hh.setContentsMargins(16,8,16,8)
        hh.setSpacing(12)
        self.mission_image=QLabel(); self.mission_image.setFixedSize(138,68); hh.addWidget(self.mission_image)
        info=QVBoxLayout(); info.setSpacing(4)
        self.mission_name = label('No mission loaded', 'missionHeading')
        self.mission_meta = label('Open a mission to begin', 'muted')
        self.mission_meta.setWordWrap(False)
        info.addWidget(self.mission_name)
        info.addLayout(self.header_updates.version_row(self.mission_meta, 'mission'))
        hh.addLayout(info, 1)
        self.compatibility_status=label('','muted')
        self.compatibility_status.setProperty('compatibility',True)
        self.compatibility_status.setTextFormat(Qt.PlainText)
        info.addWidget(self.compatibility_status)
        hh.addLayout(self.header_updates.controls(header))
        self.header_updates.refresh()
        era_box = QVBoxLayout()
        era_box.setSpacing(4)
        self.era_heading = label('CURRENT MISSION ERA', 'metricLabel')
        self.era_heading.setWordWrap(False)
        era_box.addWidget(self.era_heading)
        self.current_era_combo = MenuCombo()
        for k,v in ERAS.items():self.current_era_combo.addItem(v,k)
        self.current_era_combo.setEnabled(False); self.current_era_combo.currentIndexChanged.connect(self.change_current_era); era_box.addWidget(self.current_era_combo); hh.addLayout(era_box)
        self.status_timer = QTimer(header)
        self.status_timer.setInterval(450)
        self.status_timer.timeout.connect(self.sync_edit_status)
        self.validation_timer = QTimer(header)
        self.validation_timer.setSingleShot(True)
        self.validation_timer.setInterval(350)
        self.validation_timer.timeout.connect(self.refresh_validation)
        self.header=header; main.addWidget(header)
        shadow(header)
        top=QHBoxLayout(); self.title=label('Mission Overview','heading'); self.title.setWordWrap(True); top.addWidget(self.title,1)
        top.setSpacing(8)
        self.edit_status = QPushButton('Review Changes', objectName='photoControl')
        self.edit_status.clicked.connect(self.menu_bar.review.trigger)
        self.export_button = QPushButton(self.menu_bar.export.text(), objectName='primary')
        self.export_button.clicked.connect(self.menu_bar.export.trigger)
        self.export_button.setToolTip(self.menu_bar.export.toolTip())
        self.export_button.setAccessibleDescription(self.menu_bar.export.toolTip())
        shadow(self.export_button, 10, 2)
        for button in (self.edit_status, self.export_button):
            button.setMinimumSize(148, 33)
            top.addWidget(button)
        self.actions_bar=QWidget(objectName="missionActions"); self.actions_bar.setLayout(top); top.setContentsMargins(0,0,0,0); main.addWidget(self.actions_bar)
        self.zone_tabs=QTabBar()
        self.zone_tabs.setObjectName('workspaceTabs')
        self.zone_tabs.setExpanding(False)
        self.zone_tabs.setDrawBase(False)
        self.zone_tabs.addTab('Distance Bands')
        self.zone_tabs.addTab('Check and Manage Zones')
        self.zone_tabs.currentChanged.connect(self.refresh_page)
        main.addWidget(self.zone_tabs)
        self.ai_tabs = QTabBar()
        self.ai_tabs.setObjectName('workspaceTabs')
        self.ai_tabs.setAccessibleName('AI aircraft editor')
        self.ai_tabs.setExpanding(False)
        self.ai_tabs.setDrawBase(False)
        self.ai_tabs.addTab('Loadouts')
        self.ai_tabs.addTab('Liveries')
        self.ai_tabs.currentChanged.connect(self.refresh_page)
        main.addWidget(self.ai_tabs)
        self.subtitle=label('Import a TTI mission to begin. Your original mission will never be modified.','muted'); main.addWidget(self.subtitle)
        self.source_panel = QFrame(objectName='panel')
        source_layout = QHBoxLayout(self.source_panel)
        source_layout.setContentsMargins(12, 6, 12, 6)
        self.source_check = QCheckBox('Use External Lua Settings in DCS')
        self.source_check.setToolTip('Choose where DCS reads settings when the mission starts. This does not import files into the Configurator.')
        self.source_check.clicked.connect(self.toggle_source)
        source_layout.addWidget(self.source_check)
        source_layout.addSpacing(16)
        self.source_hint = label('', 'muted')
        self.source_hint.setTextFormat(Qt.PlainText)
        self.source_hint.setTextInteractionFlags(Qt.TextSelectableByMouse)
        source_layout.addWidget(self.source_hint, 1)
        access = QPushButton('DCS File Access…')
        access.setToolTip('Review, enable or restore the DCS installation settings for trusted missions.')
        access.clicked.connect(self.file_access)
        source_layout.addWidget(access)
        setup = QPushButton('Setup Instructions')
        setup.clicked.connect(self.source_help)
        source_layout.addWidget(setup)
        main.addWidget(self.source_panel)
        self.search=QLineEdit(); self.search.setPlaceholderText('Search by setting, template, aircraft, or description…'); self.search.textChanged.connect(self.filter)
        self.search_row = QHBoxLayout()
        self.search_row.addWidget(self.search, 1)
        main.addLayout(self.search_row)
        self.settings_toolbar=QWidget(); toolbar=QHBoxLayout(self.settings_toolbar); toolbar.setContentsMargins(0,0,0,0); main.addWidget(self.settings_toolbar)
        self.advanced=QCheckBox('Advanced Settings'); self.advanced.setChecked(self.deck.settings.value('settings/advanced',False,type=bool))
        self.advanced.toggled.connect(self.refresh_page)
        self.advanced.toggled.connect(self.update_advanced)
        self.advanced.clicked.connect(self.change_advanced)
        toolbar.addWidget(self.advanced)
        self.modified=QCheckBox('Modified Only'); self.modified.toggled.connect(lambda _:self.filter(self.search.text())); toolbar.addWidget(self.modified)
        for name,fn in [('Global Search…',self.global_search),('Reset Selected',self.reset_selected),('Reset Section',self.reset_section)]:
            b=QPushButton(name); b.clicked.connect(fn); toolbar.addWidget(b)
            if name=='Reset Selected':self.reset_selected_button=b
        self.my_modules=QPushButton('My Modules…')
        self.my_modules.clicked.connect(self.choose_modules)
        self.search_row.addWidget(self.my_modules)
        self.my_only=QCheckBox('My Aircraft Only')
        self.my_only.toggled.connect(lambda _:self.filter(self.search.text()))
        toolbar.addWidget(self.my_only)
        self.match_era = QCheckBox('Match Mission Era')
        self.match_era.setToolTip('Show slots tagged for the current mission era. Hidden aircraft keep their checkmarks.')
        self.match_era.toggled.connect(lambda _: self.filter(self.search.text()))
        toolbar.addWidget(self.match_era)
        self.quick_bar = QFrame(objectName='quickBar')
        quick = QHBoxLayout(self.quick_bar)
        quick.setContentsMargins(0,0,0,0)
        quick.setSpacing(0)
        for page,caption in [(0,'OVERVIEW'),(2,'AIRCRAFT'),(3,'MISSION'),(11,'WEATHER'),(13,'ZONES'),(15,'KNEEBOARD')]:
            shortcut = QPushButton(caption)
            shortcut.setCheckable(True)
            shortcut.setProperty('page',page)
            shortcut.clicked.connect(lambda checked,p=page:self.nav.setCurrentRow(p))
            shortcut.clicked.connect(lambda:themes.skins.update_shortcuts(self))
            quick.addWidget(shortcut)
        main.insertWidget(0,self.quick_bar)
        self.quick_bar.hide()
        self.main_layout = main
        toolbar.setSpacing(9)
        toolbar.addStretch()
        self.collapse=QPushButton('Collapse Section'); self.collapse.clicked.connect(self.toggle_section)
        self.filters=QWidget(); fl=QHBoxLayout(self.filters); fl.setContentsMargins(0,0,0,0)
        self.section=SectionCombo(); self.section.setFixedWidth(165); self.era=MenuCombo(); self.era.addItems(['Modern','Cold War','Korean War','WW2']); self.era.setToolTip('Browse a different era without changing the mission era'); self.section.currentTextChanged.connect(self.refresh_page); self.era.currentTextChanged.connect(self.refresh_page)
        self.rat_side=MenuCombo()
        self.rat_side.addItems(['Blue','Red'])
        self.rat_side.setAccessibleName('RAT coalition')
        self.rat_era=MenuCombo()
        self.rat_era.addItems(['Modern','Cold War','Korean War','WW2','Carrier'])
        self.rat_era.setAccessibleName('RAT pool era')
        self.rat_era.setToolTip('Browse pools without changing the mission era. Carrier pools are shared across eras.')
        self.rat_side.currentIndexChanged.connect(self.refresh_page)
        self.rat_era.currentIndexChanged.connect(self.refresh_page)
        self.wind_button=QPushButton('Wind over Deck…')
        self.wind_button.setObjectName('primary')
        self.wind_button.clicked.connect(self.edit_wind)
        from tti.defenses import DefensePool
        self.defense_pool=DefensePool(self)
        self.defense_table=QPushButton('Settings Table', checkable=True)
        self.defense_table.toggled.connect(lambda _: self.search.clear())
        self.defense_table.toggled.connect(self.refresh_page)
        fl.addWidget(self.section)
        fl.addWidget(self.defense_pool.era)
        fl.addWidget(self.defense_table)
        fl.addWidget(self.rat_side)
        fl.addWidget(self.rat_era)
        fl.addWidget(self.wind_button)
        self.band_button=QPushButton('Open Full Map…',objectName='primary')
        self.band_button.clicked.connect(self.show_bands)
        self.band_table = QPushButton('Settings Table')
        self.band_table.setCheckable(True)
        self.band_table.toggled.connect(self.refresh_page)
        self.band_view = MenuCombo()
        self.band_view.setAccessibleName('Show distance bands')
        self.band_view.setMinimumWidth(175)
        self.band_view.currentIndexChanged.connect(lambda: self.band_editor.change_view())
        fl.addWidget(self.band_view)
        fl.addWidget(self.band_table)
        fl.addWidget(self.band_button)
        fl.addWidget(self.collapse); fl.addStretch()
        self.pin_button = QPushButton('☆ Pin')
        self.pin_button.setToolTip('Add or remove the selected setting in Favorites (Ctrl+D).')
        self.pin_button.clicked.connect(lambda:self.toggle_pin(self.selected_setting()))
        self.help_button = QPushButton('Setting Help…')
        self.help_button.setToolTip('Review the selected setting, original value and requirements (F1).')
        self.help_button.setShortcut('F1')
        self.help_button.clicked.connect(lambda:self.global_search(selected=self.selected_setting()))
        for b in (self.pin_button, self.help_button):
            fl.addWidget(b)
            b.hide()
        main.addWidget(self.filters)
        self.us_carrier_picker = USCarrierPicker(self)
        main.addWidget(self.us_carrier_picker)
        self.rat_carrier_note = QLabel(objectName='muted')
        self.rat_carrier_note.setWordWrap(True)
        self.rat_carrier_note.hide()
        main.addWidget(self.rat_carrier_note)
        self.player_types = PlayerTypeFilter()
        self.mod_button = QPushButton('Add Mod Aircraft…')
        self.mod_button.setToolTip('Drop a mod ZIP, folder or reference MIZ onto Player Aircraft, or click to browse.')
        self.mod_button.clicked.connect(self.add_mod_aircraft)
        self.search_row.addWidget(self.mod_button)
        self.player_types.changed.connect(lambda: self.filter(self.search.text()))
        main.addWidget(self.player_types)
        self.player_types.hide()
        self.availability_buttons = []
        self.bulk=QWidget(objectName="slotActions"); bl=QHBoxLayout(self.bulk); bl.setContentsMargins(0,0,0,0)
        for title,enabled in [("Enable Visible Slots",True),("Disable Visible Slots",False)]:
            b = QPushButton(title)
            b.clicked.connect(lambda _, v=enabled: self.bulk_slots(v))
            b.setToolTip('Change availability only for visible, editable slots.')
            self.availability_buttons.append(b)
            bl.addWidget(b)
        bl.addWidget(QLabel('Visible Starts'))
        for mode in ('Cold','Hot','Original'):
            b=QPushButton('Restore Original' if mode=='Original' else mode)
            b.setToolTip('Apply to visible player starts only. Locations stay unchanged.')
            b.clicked.connect(lambda _,value=mode:self.bulk_temperature(value))
            bl.addWidget(b)
        move_aircraft = QPushButton('Move to Airbase…')
        move_aircraft.setToolTip('Mission zones and assets are placed around the original Blue base. Moving a slot can change flight times and exposure to enemy spawns.')
        move_aircraft.clicked.connect(self.open_airbase_map)
        bl.addWidget(move_aircraft)
        self.class_filter=MenuCombo(self); self.class_filter.hide(); self.class_filter.addItems(['All Classifications',*CLASSES]); self.class_filter.currentTextChanged.connect(lambda _:self.filter(self.search.text())); self.slot_count=label(""); bl.addWidget(self.slot_count,1); main.addWidget(self.bulk); self.bulk.hide()
        self.stack=WorkspaceStack(); self.stack.currentChanged.connect(lambda _: self.stack.updateGeometry()); main.addWidget(self.stack,1); main.addWidget(self.deck.controls)
        self.overview=QWidget(); self.ov=QVBoxLayout(self.overview); self.overview_scroll=QScrollArea(); self.overview_scroll.setWidgetResizable(True); self.overview_scroll.setFrameShape(QFrame.NoFrame); self.overview_scroll.setWidget(self.overview); self.overview_tabs=QTabWidget(); self.overview_tabs.addTab(self.overview_scroll,'Overview')
        self.recap_trees=[]; self.recap_details=[]
        for title in ('Settings Recap','Changes'):
            panel=QWidget(); lay=QVBoxLayout(panel); tools=QHBoxLayout(); lay.addLayout(tools)
            for text,fn in [('Expand all',lambda checked=False:self.recap_trees[self.overview_tabs.currentIndex()-1].expandAll()),('Collapse all',lambda checked=False:self.recap_trees[self.overview_tabs.currentIndex()-1].collapseAll()),('Copy summary',self.copy_recap),('Export text report…',self.export_recap)]:
                b=QPushButton(text);b.clicked.connect(fn);tools.addWidget(b)
            tree=QTreeWidget(); tree.setHeaderLabels(['Setting / Mission Type','Configured Value','Details']); tree.setAlternatingRowColors(True); tree.setWordWrap(True);tree.itemActivated.connect(self.recap_jump);lay.addWidget(tree,1);self.recap_trees.append(tree)
            detail=QPlainTextEdit();detail.setReadOnly(True);detail.setMaximumHeight(110);detail.setPlaceholderText('Select a row for details. Press Enter or double-click a linked entry to edit.')
            tree.currentItemChanged.connect(lambda item,old,d=detail:d.setPlainText(item.toolTip(2) or item.text(2) if item else ''))
            lay.addWidget(detail);self.recap_details.append(detail)
            self.overview_tabs.addTab(panel,title)
        self.overview_tabs.setDocumentMode(True)
        self.overview_tabs.tabBar().setObjectName('workspaceTabs')
        self.overview_tabs.tabBar().setExpanding(False)
        self.overview_tabs.tabBar().setDrawBase(False)
        self.overview_tabs.currentChanged.connect(self.overview_changed); self.stack.addWidget(self.overview_tabs)
        self.table=QTableWidget(); self.table.setAlternatingRowColors(True); self.table.setSelectionBehavior(QAbstractItemView.SelectRows); self.table.verticalHeader().hide(); self.table.itemChanged.connect(self.change); self.table_page=QWidget(); tl=QHBoxLayout(self.table_page); tl.setContentsMargins(0,0,0,0); tl.addWidget(self.table,1)
        self.table.setObjectName('missionFields')
        self.table.currentCellChanged.connect(self.update_pin)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.setting_menu)
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.table_resize = QTimer(self.deck, singleShot=True, interval=50)
        self.table_resize.timeout.connect(self.resize_table_rows)
        self.table.horizontalHeader().sectionResized.connect(self.schedule_table_resize)
        self.table.setItemDelegateForColumn(3, StartCellDelegate(self.table))
        self.table.setItemDelegateForColumn(4, OriginDelegate(self.table))
        self.sorts = {}
        self.table.horizontalHeader().setSectionsClickable(True)
        self.table.horizontalHeader().sectionClicked.connect(self.sort_column)
        self.detail=QFrame(); self.detail.setObjectName('panel'); self.detail.setFixedWidth(240); dl=QVBoxLayout(self.detail); dl.addWidget(label('AIRCRAFT INTELLIGENCE','muted')); self.detail_name=label('Select an aircraft','heading'); dl.addWidget(self.detail_name); self.detail_image=QLabel(); self.detail_image.setAlignment(Qt.AlignCenter); self.detail_image.setPixmap(QPixmap(str(ROOT/'assets/aircraft.svg')).scaled(180,180,Qt.KeepAspectRatio,Qt.SmoothTransformation)); dl.addWidget(self.detail_image); self.detail_credit=label('','muted'); dl.addWidget(self.detail_credit); self.air_photo=QPushButton('Change Photo…'); self.air_photo.clicked.connect(lambda:self.change_photo(True)); dl.addWidget(self.air_photo); self.detail_flags=QLabel(); dl.addWidget(self.detail_flags); self.detail_info=label(''); dl.addWidget(self.detail_info); dl.addStretch(); self.detail_scroll=QScrollArea(); self.detail_scroll.setFixedWidth(250); self.detail_scroll.setWidgetResizable(True); self.detail_scroll.setFrameShape(QFrame.NoFrame); self.detail_scroll.setWidget(self.detail); tl.addWidget(self.detail_scroll); self.table.itemSelectionChanged.connect(self.detail_update); self.stack.addWidget(self.table_page)
        self.slot_options=QPushButton('Aircraft Options…')
        self.slot_options.setEnabled(False)
        self.slot_options.clicked.connect(self.open_slot_options)
        dl.insertWidget(2,self.slot_options)
        from tti.guide import Guide
        self.doc = Guide(self)
        self.doc.dev.toggled.connect(self.data_pack_button.setVisible)
        self.stack.addWidget(self.doc)
        self.roster_page=QWidget(); rl=QVBoxLayout(self.roster_page); rl.setContentsMargins(0,0,0,0)
        self.pool=SectionCombo()
        pool_bar=QHBoxLayout()
        self.pool_era_label = label('POOL ERA','muted')
        pool_bar.addWidget(self.pool_era_label)
        pool_bar.addWidget(self.era)
        pool_bar.addWidget(label('SPAWN POOL','muted'))
        pool_bar.addWidget(self.pool,1)
        self.roster_order=MenuCombo()
        self.roster_order.addItems(['Default Order','Unit A–Z','Unit Z–A'])
        self.roster_order.setAccessibleName('Sort both roster lists')
        self.roster_order.currentIndexChanged.connect(self.sort_rosters)
        pool_bar.addWidget(self.roster_order)
        rl.addLayout(pool_bar)
        self.pool.currentIndexChanged.connect(self.refresh_roster)
        self.roster_info=label('','muted'); rl.addWidget(self.roster_info); self.convoy_controls=QWidget(); self.convoy_layout=QFormLayout(self.convoy_controls); rl.addWidget(self.convoy_controls)
        from tti.pool_ui import PoolFilters
        self.pool_filters = PoolFilters(self,pool_bar)
        lists=QHBoxLayout(); rl.addLayout(lists,1)
        for attr,title in [('included','CURRENT ROSTER'),('available','AVAILABLE UNITS')]:
            col=QVBoxLayout()
            lists.addLayout(col,1)
            header=QHBoxLayout()
            heading = label(title,'muted')
            header.addWidget(heading,1)
            if attr=='available':
                header.addWidget(self.pool_filters.filter_button)
                header.addWidget(self.pool_filters.clear)
            else:
                heading.setMinimumHeight(self.pool_filters.filter_button.sizeHint().height())
            col.addLayout(header)
            box=QListWidget(); box.setSelectionMode(QAbstractItemView.ExtendedSelection); box.setObjectName("compactRoster"); box.setIconSize(QSize(76,32)); box.setWordWrap(True); box.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); box.currentItemChanged.connect(lambda item,old:self.roster_detail(item)); setattr(self,attr,box); col.addWidget(box,1)
            b=QPushButton('− Remove Selected' if attr=='included' else '+ Add Selected'); b.clicked.connect(lambda _,a=attr:self.change_roster(a=='available')); actions = QHBoxLayout()
            actions.addWidget(b,1)
            if attr=='available':
                actions.addWidget(self.pool_filters.add)
            col.addLayout(actions)
        self.unit_panel=QFrame(); self.unit_panel.setObjectName("panel"); ul=QVBoxLayout(self.unit_panel); self.unit_panel.setFixedWidth(250); self.unit_title=label("Select a unit","heading"); ul.addWidget(self.unit_title); self.unit_image=QLabel(); self.unit_image.setAlignment(Qt.AlignCenter); ul.addWidget(self.unit_image); self.unit_flags=QLabel(); ul.addWidget(self.unit_flags); self.unit_text=label(""); ul.addWidget(self.unit_text); self.unit_credit=label("","muted"); ul.addWidget(self.unit_credit); self.ground_photo=QPushButton('Change Photo…'); self.ground_photo.clicked.connect(lambda:self.change_photo(False)); ul.addWidget(self.ground_photo); ul.addStretch(); self.unit_scroll=QScrollArea(); self.unit_scroll.setFixedWidth(260); self.unit_scroll.setWidgetResizable(True); self.unit_scroll.setFrameShape(QFrame.NoFrame); self.unit_scroll.setWidget(self.unit_panel); lists.addWidget(self.unit_scroll)
        self.stack.addWidget(self.roster_page)
        from tti.ai_panel import AIPanel
        from tti.weather_ui import WeatherPanel
        from tti.mission_ui import OptionsPanel
        self.options_panel=OptionsPanel()
        self.stack.addWidget(self.options_panel)
        self.weather_panel = WeatherPanel()
        self.stack.addWidget(self.weather_panel)
        self.livery_panel = None
        self.ai_panel=AIPanel(self);self.stack.addWidget(self.ai_panel)
        from tti.zeus_ui import ZeusPanel
        self.zeus_panel = ZeusPanel()
        self.stack.addWidget(self.zeus_panel)
        from tti.kneeboard_ui import Workshop
        from tti.map_ui import MapEditor
        self.map_panel = MapEditor()
        self.blue_panel = self.map_panel.bullseye
        self.map_panel.edited.connect(self.capture_edits)
        self.stack.addWidget(self.map_panel)
        self.kneeboard_panel = Workshop(self.deck.settings)
        self.stack.addWidget(self.kneeboard_panel)
        from tti.zone_ui import ZonePanel
        self.zone_panel=ZonePanel()
        self.stack.addWidget(self.zone_panel)
        from tti.band_editor import BandEditor
        self.band_editor = BandEditor(self)
        self.stack.addWidget(self.band_editor)
        self.stack.addWidget(self.defense_pool)
        from tti.ctld_ui import BuildablesPanel
        self.ctld_panel = BuildablesPanel(self)
        self.stack.addWidget(self.ctld_panel)
        from tti.quickstart_ui import Quickstart
        self.quickstart = Quickstart(self)
        self.stack.addWidget(self.quickstart)
        add_scroll_fades(shell)
        self.nav.setCurrentRow(0)

        themes.refresh(self, themes.saved(self.deck.settings))
        self.apply_map_background()

    def apply_map_background(self):
        from tti import relief
        from tti.zone_map import ZoneMap
        preference = relief.preference(self.deck.settings)
        for chart in self.findChildren(ZoneMap):
            chart.map_background = preference
            chart.update()

    def app_settings(self, section=None):
        gallery = themes.Gallery(self, STYLE)
        if section == 'themes':
            gallery.tabs.setCurrentIndex(1)
        elif section in ('font', 'backgrounds'):
            control = gallery.font_choice if section == 'font' else gallery.map_background
            control.setFocus()
            gallery.tabs.widget(0).ensureWidgetVisible(control)
        gallery.exec()
        gallery.deleteLater()

    def mission_key(self):
        return self.mission_identity[0]+' | '+self.mission_identity[2]
    def mission_pixmap(self):
        p=QPixmap()
        custom=self.pack.get('mission_images',{}).get(self.mission_key())
        if custom:p.load(str(cached_photo(custom)))
        if p.isNull() and self.briefing_data:p.loadFromData(self.briefing_data)
        if p.isNull():p.load(str(fallback(self.mission_identity[2])))
        return p
    def image_credit(self):
        if self.pack.get('mission_images',{}).get(self.mission_key()):return 'User-supplied mission image'
        return 'Embedded mission briefing artwork: '+self.briefing_source if self.briefing_source else 'Original illustrative terrain artwork (not a map or screenshot)'
    def sync_header(self):
        if not self.model:return
        name,version,terrain=self.mission_identity
        c=self.model.compatibility
        version=c.build or version
        color={'Compatible':'#74e1bc','Compatible test build':'#ffcd79'}.get(c.state,'#ffb578')
        self.compatibility_status.setStyleSheet('color:'+color)
        self.compatibility_status.setText(c.state+('   •   '+c.detail if c.version else '   •   No version declaration'))
        source=self.model.source.paths.get('Mission Settings.lua','Embedded DO SCRIPT')
        details=f'{self.model.path}\nSettings source: {source}\n{c.detail}'
        if self.model.revision_warning:
            self.compatibility_status.setText('Test revision mismatch  •  See Validate Mission')
            details += '\n' + self.model.revision_warning
        self.compatibility_status.setToolTip(details)
        self.mission_name.setToolTip(str(self.model.path))
        if not c.version:
            self.compatibility_status.setText('Unverified   •   No declaration in this copy. Hover for the file path.')
        self.mission_name.setText(name); self.mission_meta.setText(f'Terrain: {terrain}   •   Version: {version}')
        key=current_era(self.model)
        self.current_era_combo.blockSignals(True); self.current_era_combo.setEnabled(True); self.current_era_combo.setCurrentIndex(self.current_era_combo.findData(key)); self.current_era_combo.blockSignals(False)
        if key!=self._synced_era:
            self.era.blockSignals(True); self.era.setCurrentText(ERAS.get(key,'Modern')); self.era.blockSignals(False); self._synced_era=key
        self.mission_image.setPixmap(self.mission_pixmap().scaled(138,68,Qt.KeepAspectRatio,Qt.SmoothTransformation))
    def change_current_era(self,*args):
        if not self.model:return
        key=self.current_era_combo.currentData()
        if not key:return
        n,f=era_field(self.model); self.store(n,f,quote(key)); self.refresh_page()
    def change_mission_image(self):
        def work():
            value=choose_photo(self)
            if value is not None:
                self.pack.setdefault('mission_images',{})[self.mission_key()]=value; self.sync_header(); self.refresh_overview()
        self.run(work)
    def reset_mission_image(self):
        self.pack.get('mission_images',{}).pop(self.mission_key(),None); self.sync_header(); self.refresh_overview()
    def unit_class(self,typ,role,domain,key=''):
        return classify(role,domain,key,self.pack['units'].get(typ,{}).get('classification',''),typ)
    def player_class(self,slot):
        _,role,_,_=player_details(self.pack,slot)
        return self.unit_class(slot.aircraft,role,'air')
    def flag_icon(self,country):
        return self.unit_icon(None,country)
    def unit_icon(self,cls,country):
        flags = flag_paths(country)[:3]
        width = (76 if flags else 32) if cls else max(20, 20*len(flags))
        pix=QPixmap(width,32); pix.fill(Qt.transparent); painter=QPainter(pix)
        if cls:
            icon=unit_pixmap(cls)
            if not icon.isNull():
                painter.drawPixmap((32-icon.width())//2,(32-icon.height())//2,icon)
        for i,path in enumerate(flags):painter.drawPixmap(QRect((34 if cls else 0)+i*(14 if cls else 20),8,13 if cls else 19,13),QPixmap(str(path)))
        painter.end(); return QIcon(pix)
    def edit_pack(self):
        if not self.model:return self.error("Open a mission first.")
        dialog=PackEditor(self,self.model,self.era_index,self.pack)
        if dialog.exec():self.pack=dialog.pack; self.page(self.nav.currentRow(),False)
    def save_pack(self):
        from tti.datapack import save
        sidecar=data_pack_path()
        path,_=QFileDialog.getSaveFileName(self,'Save data & photos',str(sidecar),'JSON (*.json)')
        if path:
            try:
                save(path,self.pack)
                self.saved_pack = copy.deepcopy(self.pack)
                return True
            except Exception as e:
                self.error(e)
        return False
    def load_pack(self):
        path,_=QFileDialog.getOpenFileName(self,"Load presentation data pack","","JSON (*.json)")
        if path:
            def work():
                self.pack=load(path); self.saved_pack=copy.deepcopy(self.pack); self.page(self.nav.currentRow(),False)
            self.run(work)
    def error(self,e): QMessageBox.critical(self,'TTI Configurator',str(e))
    def run(self,fn):
        try: return fn()
        except Exception as e: self.error(e)
    def has_pending_edits(self):
        return self.model is not None and self.model.pending_state(freeze=False) != self.exported_state

    def eventFilter(self, obj, event):
        # Refresh history before Qt decides if an immediate undo/redo is enabled.
        if (event.type() == QEvent.ShortcutOverride and event.key() in (Qt.Key_Z, Qt.Key_Y)
                and event.modifiers() & Qt.ControlModifier and self.isActiveWindow()):
            self.capture_edits()
        # Separate consecutive clicks even if both happen between status refreshes.
        if event.type() in (QEvent.MouseButtonPress, QEvent.KeyPress) and self.isActiveWindow():
            if event.type() == QEvent.MouseButtonPress or event.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Tab):
                self.capture_edits()
        return False

    def sync_edit_status(self):
        if not self.model:
            return
        self.capture_edits()
        if self.has_pending_edits():
            title = '● Pending edits'
            colors = ('#ffb052', '#422711', '#593411')
            hint = 'Your latest changes have not been exported to a MIZ.'
        elif self.last_export:
            title = '✓ MIZ exported'
            colors = ('#71e6a0', '#103526', '#174a33')
            hint = f'Current edits match {self.last_export}.'
        else:
            title = 'Review Changes'
            colors = None
            hint = 'No changes from the imported mission.'
        tip = hint + '\nReview differences from the imported mission (Ctrl+Shift+R).'
        if self.edit_status.text() != title or self.edit_status.toolTip() != tip:
            self.edit_status.setText(title)
            # Keep status colors independent of theme accents. Inherit the neutral button.
            style = ''
            if colors:
                ink, fill, hover = colors
                style = (f'QPushButton {{color:{ink}; background:{fill}; border:1px solid {ink};}}'
                         f'QPushButton:hover {{background:{hover};}}'
                         'QPushButton:focus {border-color:white;}'
                         f'QPushButton:pressed {{color:{fill}; background:{ink};}}')
            self.edit_status.setStyleSheet(style)
            self.edit_status.setToolTip(tip)
            self.edit_status.setAccessibleDescription(tip)

    def show_overview(self):
        self.nav.setCurrentRow(0)
        self.overview_tabs.setCurrentIndex(0)

    def review_changes(self):
        self.nav.setCurrentRow(0)
        self.overview_tabs.setCurrentIndex(2)
        tree = self.recap_trees[1]
        tree.expandToDepth(1)
        tree.setFocus()
        first = tree.topLevelItem(0)
        if first:
            if first.childCount() and first.child(0).childCount():
                first = first.child(0).child(0)
            tree.setCurrentItem(first)
            tree.scrollToItem(first)

    def mark_exported(self, path):
        self.exported_state = self.model.pending_state()
        self.last_export = pathlib.Path(path).name
        self.sync_edit_status()

    def confirm_changes(self, action):
        if not self.has_pending_edits():
            return True
        box = QMessageBox(QMessageBox.Warning, action, 'Export your changes before continuing?', parent=self)
        box.setInformativeText('Continuing will discard changes that haven’t been exported to a MIZ. Your original mission and previous exports will stay on disk.')
        export = box.addButton('Export New MIZ…', QMessageBox.AcceptRole)
        discard = box.addButton('Discard Changes', QMessageBox.DestructiveRole)
        cancel = box.addButton(QMessageBox.Cancel)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        return box.clickedButton() == discard or (box.clickedButton() == export and bool(self.export()))

    def closeEvent(self, event):
        if not self.confirm_changes('Close Configurator'):
            event.ignore()
            return
        QApplication.instance().removeEventFilter(self)
        self.status_timer.stop()
        self.validation_timer.stop()
        super().closeEvent(event)

    def open(self):
        p,_=QFileDialog.getOpenFileName(self,'Import TTI Mission','','DCS mission (*.miz)')
        if p and self.confirm_changes('Open another mission'):
            self.run(lambda:self.import_path(p))

    def unload_mission(self):
        if not self.model or not self.confirm_changes('Unload Mission'):
            return
        QApplication.instance().removeEventFilter(self)
        self.status_timer.stop()
        self.validation_timer.stop()
        self.weather_panel.cancel()
        if self.ai_panel.reference:
            self.ai_panel.reference.close()
        # Recreate all bound panels together. Keep this window and its custom
        # data pack, and drop mission-specific timers, filters and callbacks.
        self.table_resize.stop()
        self.notice.clearMessage()
        old = self.takeCentralWidget()
        old.hide()
        old.deleteLater()
        self.build_workspace()
        self.notice.showMessage('Mission unloaded', 3500)

    def import_path(self,p):
        destination = self.nav.currentRow() if self.model is None and self.nav.currentRow() > 1 else 0
        m=Mission(p)
        from tti.kneeboard import MODES
        m.kneeboard = MODES[0]
        # An immediate export must use the preference even before visiting the workshop.
        m.kneeboard_style = self.kneeboard_panel.styles.currentData()
        self.exported_state = m.pending_state()
        self.kneeboard_panel.model = None
        if self.ai_panel.reference:
            self.ai_panel.reference.close()
        self.weather_panel.cancel()
        if self.livery_panel is not None:
            self.stack.removeWidget(self.livery_panel)
            self.livery_panel.deleteLater()
            self.livery_panel = None
        with QSignalBlocker(self.ai_tabs):
            self.ai_tabs.setCurrentIndex(0)
        self.welcome.release()
        self.last_export = None
        with QSignalBlocker(self.advanced):
            self.advanced.setChecked(self.deck.settings.value('settings/advanced', False, type=bool))
        self.pool_filters.reset(refresh=False)
        self.model=m; self.era_index=era_index(m); self.mission_identity=identity(m); self.briefing_data,self.briefing_source=briefing(m); self._synced_era=None; self.sync_header()
        self.header_updates.opened()
        self.session = EditSession(m)
        self.menu_bar.mission_opened()
        self.validation_timer.stop()
        self.update_history()
        self.refresh_validation()
        QApplication.instance().installEventFilter(self)
        self.sync_edit_status()
        self.status_timer.start()
        self.overview_tabs.setCurrentIndex(0)
        with QSignalBlocker(self.player_types):
            self.player_types.clear()
        with QSignalBlocker(self.match_era):
            self.match_era.setChecked(False)
        if self.nav.currentRow() == destination:
            self.page(destination)
        else:
            self.nav.setCurrentRow(destination)
    def updates(self):
        from tti.update_ui import show_updates
        show_updates(self)

    def launch_dcs(self):
        from tti.dcs import launch
        launch(self)

    def file_access(self):
        from tti import dcs, dcs_access
        folder = self.deck.settings.value(dcs.FOLDER, '', type=str)
        if not dcs.executable(folder):
            folder = dcs.choose(self,folder)
            if not folder:
                return
            self.deck.settings.setValue(dcs.FOLDER,folder)
        dcs_access.open_access(self,folder)

    def mission_updates(self):
        from tti.mission_updates import MissionUpdates
        dialog = MissionUpdates(self)
        dialog.exec()
        dialog.deleteLater()

    def refresh_overview(self):
        while self.ov.count():
            item=self.ov.takeAt(0); w=item.widget()
            if w:w.hide(); w.deleteLater()
        m=self.model
        self.overview_tabs.tabBar().setVisible(bool(m))
        self.ov.setContentsMargins(0,12,0,8)
        self.ov.setSpacing(12)
        self.ov.addStretch(2)
        if not m:
            return
        hero=QFrame()
        hero.setObjectName('panel')
        hero.setProperty('hero',True)
        line=QHBoxLayout(hero)
        line.setContentsMargins(16,14,16,14)
        image=QLabel()
        image.setPixmap(self.mission_pixmap().scaled(196,108,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        image.setToolTip(self.image_credit())
        line.addWidget(image)
        info=QVBoxLayout()
        info.addWidget(label('LOADED MISSION','kicker'))
        loaded=label(m.path.name)
        loaded.setToolTip(str(m.path))
        info.addWidget(loaded)
        if not m.compatibility.version:
            path=label('Loaded from '+str(m.path.parent),'muted')
            path.setTextFormat(Qt.PlainText)
            path.setTextInteractionFlags(Qt.TextSelectableByMouse)
            info.addWidget(path)
        info.addWidget(label(self.image_credit(),'muted'))
        line.addLayout(info,1)
        edit_map=QPushButton('Open Mission Map Editor…')
        edit_map.clicked.connect(lambda: self.open_mission_map())
        line.addWidget(edit_map)
        photo=QPushButton('Mission Image')
        menu=QMenu(photo)
        menu.addAction('Change Mission Image…',self.change_mission_image)
        menu.addAction('Restore Default Image',self.reset_mission_image)
        photo.setMenu(menu)
        line.addWidget(photo)
        self.ov.addWidget(hero)
        if m:
            metrics=QWidget(objectName='metrics'); ml=QHBoxLayout(metrics); ml.setContentsMargins(0,0,0,0)
            for title,value in [('MISSION FILES',m.entries),('LUA SECTIONS',len(m.scripts)),('CLIENT SLOTS',sum(s.count for s in m.slots if s.group_id not in m.disabled)),('MODIFIED ENTRIES', m.edit_count())]:
                panel=QFrame(); panel.setObjectName('panel'); pl=QVBoxLayout(panel); pl.addWidget(label(str(value),'heading')); pl.addWidget(label(title,'metricLabel')); ml.addWidget(panel,1)
            self.ov.addWidget(metrics)
            self.ov.addWidget(self.profile_card(m))
            themes.skins.overview(self,self.theme_key)
        self.refresh_recap()

    def overview_changed(self,index):
        self.deck.set_editing(index != 0 or self.nav.currentRow()!=0)
        self.refresh_recap()

    def profile_card(self,m):
        panel=QFrame()
        panel.setObjectName('panel')
        row=QHBoxLayout(panel)
        row.setContentsMargins(16,14,16,14)
        info=QVBoxLayout()
        vals={f.key:m.changes.get(n,{}).get(f.line,f.value) for n,s in m.scripts.items() for f in fields(s) if f.kind!='pool'}
        state='On' if vals.get('tti_enableMissionZonePersistence')=='true' else 'Off'
        added=sum(len(k) for pools in m.additions.values() for k in pools.values())
        findings = notices(m)
        summary = 'Structural checks passed'
        if findings:
            summary = f'Validate Mission to review {len(findings)} Lua notice(s)'
        if m.validate():
            summary = 'Review validation issues'
        info.addWidget(label(summary))
        info.addWidget(label(f'Persistence  {state}     •     Added templates  {added}','muted'))
        row.addLayout(info,1)
        validate = QPushButton('Validate Mission')
        validate.clicked.connect(lambda: self.run(self.validate))
        row.addWidget(validate)
        panel.setToolTip('At least one player slot must remain for export. Verify mission behavior in DCS.')
        return panel
    def refresh_recap(self,*args):
        if not self.model or not hasattr(self,'recap_trees'):return
        entries,bands,warnings=snapshot(self.model,self.pack)
        for ix,tree in enumerate(self.recap_trees):
            tree.clear(); tree.setHeaderLabels(['Setting / Mission Type','Imported Default' if ix else 'Configured Value','Current Value / Details' if ix else 'Details'])
            tree.setColumnWidth(0,390);tree.setColumnWidth(1,200)
            if not ix:
                if warnings:
                    root=QTreeWidgetItem(tree,['Review before export',str(len(warnings))+' notice(s)'])
                    for warning in warnings:
                        item = QTreeWidgetItem(root, [warning])
                        item.setFirstColumnSpanned(True)
                        item.setToolTip(0, warning)
                    root.setExpanded(True)
                root=QTreeWidgetItem(tree,['Mission distance bands','Nautical miles','Configured limits for each mission type'])
                maximum=max([hi for _,lo,hi,ignore in bands]+[1])
                for name,lo,hi,ignore in bands:
                    item=QTreeWidgetItem(root,[name,'Limits ignored' if ignore else f'{lo:g} – {hi:g} NM'])
                    if not ignore and 0<=lo<=hi:
                        bar=QWidget(); bar.setMinimumHeight(22); hl=QHBoxLayout(bar);hl.setContentsMargins(0,4,0,4);hl.setSpacing(0)
                        if lo:hl.addStretch(max(1,int(lo*1000/maximum)))
                        band=QFrame();band.setStyleSheet('background:'+BAND_COLORS[name]+';border-radius:3px;');hl.addWidget(band,max(1,int((hi-lo)*1000/maximum)))
                        if maximum>hi:hl.addStretch(max(1,int((maximum-hi)*1000/maximum)))
                        tree.setItemWidget(item,2,bar)
                    else:item.setText(2,'Distance limits ignored' if ignore else 'Invalid range')
                root.setExpanded(True)
            groups={}
            for e in entries:
                if ix and not e.changed:continue
                if e.page not in groups:groups[e.page]=QTreeWidgetItem(tree,[PAGE_NAMES[e.page]])
                key=(e.page,e.section)
                if key not in groups:groups[key]=QTreeWidgetItem(groups[e.page],[e.section])
                item=QTreeWidgetItem(groups[key],[e.label,e.original if ix else e.current,e.current if ix else e.note.split('\n')[0]])
                item.setData(0,Qt.UserRole,e.target);item.setToolTip(2,e.note)
                if e.note:QTreeWidgetItem(item,['Details','',e.note.replace('\n', ' • ')])
                if e.changed:item.setForeground(1,QColor('#5ed4e5'))
            if ix and not any(e.changed for e in entries):QTreeWidgetItem(tree,['No changes from imported defaults'])
            for i in range(tree.topLevelItemCount()):tree.topLevelItem(i).setExpanded(True)
    def copy_recap(self):
        if self.model:QApplication.clipboard().setText(report(self.model,self.pack,self.overview_tabs.currentIndex()==2))
    def export_recap(self):
        if not self.model:return
        path,_=QFileDialog.getSaveFileName(self,'Export mission summary','TTI-mission-summary.txt','Text (*.txt)')
        if path:self.run(lambda:pathlib.Path(path).write_text(report(self.model,self.pack,self.overview_tabs.currentIndex()==2),encoding='utf-8'))
    def recap_jump(self,item,col):
        self.jump_target(item.data(0,Qt.UserRole))

    def jump_target(self, target):
        if not target:return
        if target[0]=='page':
            self.nav.setCurrentRow(target[1])
            return
        if target[0]=='kneeboard':
            self.nav.setCurrentRow(15)
            return
        if target[0]=='ctld':
            self.nav.setCurrentRow(8)
            self.section.setCurrentText('CTLD Buildables')
            self.collapsed.discard(self.section_key())
            self.refresh_page()
            return
        if target[0]=='map':
            self.open_mission_map(*target[1:])
            return
        if target[0]=='bullseye':
            self.open_mission_map('Blue Bullseye')
            return
        if target[0]=='zones':
            self.nav.setCurrentRow(13)
            self.zone_tabs.setCurrentIndex(1)
            return
        if target[0]=='source':
            self.show_overview()
            self.source_check.setFocus()
            return
        if target[0]=='options':
            self.nav.setCurrentRow(14)
            self.options_panel.search.setText(target[1])
            return
        if target[0]=='weather':
            self.nav.setCurrentRow(11)
            self.weather_panel.tabs.setCurrentIndex(0)
            return
        if target[0]=='livery':
            self.open_ai('Liveries')
            self.livery_panel.modified.setChecked(False)
            self.livery_panel.side.setCurrentText(target[1].split('_')[0].title())
            self.livery_panel.search.setText(target[1])
            return
        if target[0]=='us_carrier':
            self.open_setting(('', 'us_carrier'))
            return
        if target[0]=='wind':
            self.nav.setCurrentRow(7)
            self.edit_wind()
            return
        if target[0]=='ai':
            self.open_ai('Loadouts')
            self.ai_panel.modified.setChecked(False)
            self.ai_panel.side.setCurrentText('Blue' if '_Blue_' in target[1] else 'Red')
            self.ai_panel.search.setText(target[2])
            return
        self.search.clear(); self.modified.setChecked(False)
        if target[0]=='slot':
            self.nav.setCurrentRow(2)
            self.my_only.setChecked(False)
            self.match_era.setChecked(False)
            self.player_types.clear()
            for r,(f,_,_) in enumerate(self.rows):
                if f.group_id==target[1]:self.table.selectRow(r);self.table.scrollToItem(self.table.item(r,1));break
        elif target[0]=='setting':
            _,n,k=target;p,sec=location(n,k)
            if advanced(k) and p not in (8,13):
                self.advanced.setChecked(True)
            if p==13:self.zone_tabs.setCurrentIndex(0)
            if sec=='Home Airfield Defenses':
                self.search.clear()
                self.defense_table.setChecked(True)
            if p==6:self.rat_side.setCurrentText(rat_side(k))
            self.nav.setCurrentRow(p);self.section.setCurrentText(sec);self.collapsed.discard((p,sec));self.refresh_page()
            if self.stack.currentWidget()==self.band_editor:
                self.band_editor.focus_key(k)
                return
            if self.stack.currentWidget()==self.roster_page:
                dest='RED_SEACONVOY' if 'sea' in k.lower() or 'ship' in k.lower() else 'RED_GROUNDCONVOY'
                for i in range(self.pool.count()):
                    if dest in self.pool.itemData(i):self.pool.setCurrentIndex(i);break
            else:
                for r,(f,_,source) in enumerate(self.rows):
                    if f.key==k and source==n:self.table.selectRow(r);self.table.scrollToItem(self.table.item(r,1));break
        else:
            _,n,t=target;p=4 if n.startswith('Air Mission') else 5 if n.startswith('Ground Mission') else 6 if n.startswith('RAT') else 8
            sec='Aircraft Spawn Pools' if p==4 else 'Convoy Settings & Rosters' if p==5 and 'CONVOY' in t.upper() else 'Ground Unit Spawn Pools' if p==5 else 'Traffic Spawn Pools' if p==6 else 'CSAR Hostile Spawn Pools'
            self.nav.setCurrentRow(p);self.section.setCurrentText(sec);self.collapsed.discard((p,sec))
            if p==6:
                side,era=rat_group(t)
                self.rat_side.setCurrentText(side)
                self.rat_era.setCurrentText(era)
            if p in (4,5):self.era.setCurrentText(n.split(' - ')[-1].removesuffix('.lua'))
            elif p==8:
                for era in ERAS.values():
                    if t.endswith(era.replace(' ','').upper()):self.era.setCurrentText(era);break
            self.refresh_page();self.pool.setCurrentIndex(self.pool.findData(t))
    def sort_rosters(self, order):
        if order == 0:
            self.refresh_roster()
            return
        for box in (self.included, self.available):
            box.sortItems(Qt.AscendingOrder if order == 1 else Qt.DescendingOrder)

    def sort_column(self, column):
        page = self.nav.currentRow()
        if self.stack.currentWidget() != self.table_page or (column == 0 and page != 2):
            return
        key = self.section_key()
        previous, descending = self.sorts.get(key, (None, False))
        if previous == column and descending:
            self.sorts.pop(key)
        else:
            self.sorts[key] = (column, previous == column)
        row = self.table.currentRow()
        selected = self.rows[row][0] if 0 <= row < len(self.rows) else None
        self.refresh_page()
        for index, (obj, _, _) in enumerate(self.rows):
            if obj == selected and not self.table.isRowHidden(index):
                self.table.selectRow(index)
                break
        else:
            self.table.scrollToTop()

    def schedule_table_resize(self, column, old, new):
        if self.stack.currentWidget() == self.table_page and old != new:
            self.table_resize.start()

    def resize_table_rows(self):
        # The last column may stretch again after the page and scrollbar appear.
        if self.stack.currentWidget() == self.table_page:
            self.table.resizeRowsToContents()

    def order_rows(self, page):
        # The table, editor callbacks and self.rows must share the same order.
        column, descending = self.sorts.get(self.section_key(), (None, False))
        header = self.table.horizontalHeader()
        header.setSortIndicatorShown(column is not None)
        if page == 2:
            self.rows.sort(key=player_order)
        if column is not None:
            header.setSortIndicator(column, Qt.DescendingOrder if descending else Qt.AscendingOrder)
            if column == 0:
                self.rows.sort(key=lambda row: row[0].group_id in self.model.disabled, reverse=descending)
            else:
                self.rows.sort(key=lambda row: row[1][column-1].casefold(), reverse=descending)
        for idx in range(self.table.columnCount()):
            if idx == 0 and page != 2:
                continue
            hint = 'Available first' if idx == 0 else 'A–Z'
            note = ERA_NOTE + '\n\n' if page == 2 and idx == 2 else ''
            default = 'fighters first, A–Z within each type' if page == 2 else 'original order'
            self.table.horizontalHeaderItem(idx).setToolTip(note +
                f'Click to sort ({hint}), click again to reverse, then click to restore {default}.')

    def standalone_liveries(self, choose):
        path=None
        if choose:
            name,_=QFileDialog.getOpenFileName(self,'Open AI Livery File','','TTI livery script (*.lua)')
            if not name:
                return
            path=pathlib.Path(name)
        def open_editor():
            skins=Liveries(source_path=path)
            if not skins.entries:
                raise ValueError('No Blue or Red TTI livery variables found.')
            if self.model:
                skins.types.update(self.model.liveries.types)
            LiveryDialog(self,skins).exec()
        self.run(open_editor)

    def open_ai(self, tab):
        self.nav.setCurrentRow(9)
        self.ai_tabs.setCurrentIndex(int(tab == 'Liveries'))

    def edit_wind(self):
        if self.model and WindDialog(self).exec():
            self.refresh_page()

    def temperature(self, gid, mode):
        if mode in ('Original',self.model.starts[gid].mode):
            self.model.start_changes.pop(gid,None)
        else:
            self.model.start_changes[gid]=mode

    def choose_modules(self):
        from tti.modules_ui import Modules
        if self.model and Modules(self,self.model).exec():
            self.refresh_page()

    def dragEnterEvent(self, event):
        from tti.mod_aircraft_ui import dropped_mod
        if self.model and self.nav.currentRow() == 2 and dropped_mod(event):
            event.setDropAction(Qt.CopyAction)
            event.accept()

    def dropEvent(self, event):
        from tti.mod_aircraft_ui import dropped_mod
        if self.model and self.nav.currentRow() == 2 and (path := dropped_mod(event)):
            event.setDropAction(Qt.CopyAction)
            event.accept()
            QTimer.singleShot(0, lambda: self.add_mod_aircraft(path=path))

    def add_mod_aircraft(self, *, path=None):
        if not self.model:
            return
        from tti.mod_aircraft_ui import AddModAircraft
        self.capture_edits()
        dialog = AddModAircraft(self, self.model)
        if path:
            dialog.read_package(path)
        if dialog.exec():
            self.capture_edits()
            self.refresh_page()
            if dialog.mod.player:
                self.jump_target(('slot', self.model.slots[-1].group_id))
                self.table.scrollToItem(self.table.currentItem(), QAbstractItemView.PositionAtCenter)
            self.sync_edit_status()
            tip = ' Choose it in compatible spawn pools under Available Units.' if dialog.mod.templates() else ''
            self.notice.showMessage(dialog.mod.label + ' added to the next MIZ export.' + tip, 9000)
        dialog.deleteLater()

    def open_slot_options(self):
        from tti.player_ui import PlayerOptions
        r=self.table.currentRow()
        if self.model and self.nav.currentRow()==2 and 0<=r<len(self.rows):
            slot=self.rows[r][0]
            if slot.pending:
                return
            self.run(lambda:PlayerOptions(self,self.model,slot).exec())
            self.detail_update()

    def open_mission_map(self, layer='', key=None):
        self.nav.setCurrentRow(10)
        if layer and self.model:
            self.map_panel.layer.setCurrentText(layer)
            if key is not None and self.map_panel.layer.currentText() == layer:
                items = self.map_panel.item
                index = next((i for i in range(items.count()) if items.itemData(i)==key), None)
                if index is not None:
                    items.setCurrentIndex(index)

    def open_airbase_map(self):
        r=self.table.currentRow()
        gid=self.rows[r][0].group_id if 0<=r<len(self.rows) else None
        self.open_mission_map('Move Aircraft to Airbase',gid)

    def bulk_temperature(self, mode):
        if not self.model or self.nav.currentRow()!=2:
            return
        for r,(slot,_,_) in enumerate(self.rows):
            if not self.table.isRowHidden(r) and slot.group_id in self.model.starts:
                self.temperature(slot.group_id,mode)
        self.refresh_page()
        self.capture_edits()

    def change_temperature(self, row, gid, mode):
        self.temperature(gid,mode)
        text=('Ramp' if self.model.map_plan and gid in self.model.map_plan.aircraft else self.model.starts[gid].location)+' · '+mode
        self.rows[row][1][2]=text
        self.table.item(row,3).setText(text)
        self.filter(self.search.text())

    def show_bands(self):
        from tti.mission_ui import BandDialog
        solo = self.band_view.currentData() if self.stack.currentWidget()==self.band_editor else None
        BandDialog(self,snapshot(self.model,self.pack)[1],solo).exec()

    def refresh_page(self,*args):
        self.page(self.nav.currentRow(),False)
    def page(self,i,reset=True):
        if i<0:return
        # Release the zone page's minimum height before revealing other toolbars.
        if self.stack.currentWidget() == self.zone_panel and (i != 13 or reset or self.zone_tabs.currentIndex() == 0):
            self.stack.setCurrentWidget(self.table_page)
        self.pin_button.hide()
        self.help_button.hide()
        if self.model is None and i != 1:
            if not self.welcome.finished:
                self.deck.timer.stop()
            self.welcome.pending.setText(f'Open a MIZ to use {self.nav.item(i).text()}' if i else '')
            self.welcome.pending.setVisible(i != 0)
            self.screens.setCurrentWidget(self.welcome)
            # Lay out the hidden editor with only its overview controls.
            # Showing every toolbar on first use would force a wider window.
            i = 0
        else:
            self.screens.setCurrentWidget(self.deck)
            if self.deck.mode == 'Rotate' and self.deck.wallpaper.isNull() and not self.deck.timer.isActive():
                self.deck.timer.start()
        self.deck.set_editing(i != 0 or self.overview_tabs.currentIndex() != 0)
        self.header.setVisible(bool(self.model))
        if hasattr(self,'quick_bar'):
            themes.skins.update_shortcuts(self)
        self.sync_source(i)
        self.actions_bar.setVisible(i != 1 and (bool(self.model) or i != 0))
        self.subtitle.setVisible(i not in (0,1))
        if reset and i==13:
            with QSignalBlocker(self.zone_tabs):
                self.zone_tabs.setCurrentIndex(0)
        self.zone_tabs.setVisible(i==13 and bool(self.model))
        self.ai_tabs.setVisible(i==9 and bool(self.model))
        editing_zones = i==13 and self.zone_tabs.currentIndex()==1
        bands = i==13 and not editing_zones and bool(self.model)
        self.settings_toolbar.setVisible(i not in (0,1,9,10,11,12,14,15) and not editing_zones)
        self.stack.show()
        self.sync_header()
        if i != 2 or not self.model:
            self.player_types.hide()
        # Remove the outgoing controls before measuring the incoming toolbar.
        if i == 2:
            self.advanced.hide()
        self.my_modules.setVisible(i==2)
        self.mod_button.setVisible(i == 2 and bool(self.model))
        self.my_only.setVisible(i==2)
        self.match_era.setVisible(i==2)
        self.advanced.setVisible(i not in (2,13))
        if reset:
            self.pool_filters.reset(refresh=False)
            self.search.blockSignals(True); self.search.clear(); self.search.blockSignals(False)
            self.section.blockSignals(True); self.section.clear()
            self.section.addItems(SECTIONS.get(i,[]))
            self.section.blockSignals(False); self.section.update_height()
            self.section.update_height()
        self.rat_side.setVisible(i==6)
        self.rat_era.setVisible(i==6 and self.is_roster())
        defenses=i==5 and self.section.currentText()=='Home Airfield Defenses' and bool(self.model)
        pool=defenses and not self.defense_table.isChecked()
        self.defense_table.setVisible(defenses)
        self.defense_table.setText('Unit pool' if self.defense_table.isChecked() else 'Settings Table')
        self.defense_pool.era.setVisible(pool)
        self.modified.setVisible(not pool)
        self.reset_selected_button.setVisible(not pool)
        if pool:self.advanced.hide()
        inline_search = bands or pool or i == 3
        if inline_search and self.search_row.indexOf(self.search) >= 0:
            self.settings_toolbar.layout().insertWidget(0, self.search, 1)
        elif not inline_search and self.search_row.indexOf(self.search) < 0:
            self.search_row.insertWidget(0, self.search, 1)
            self.search.setPlaceholderText('Search by setting, template, aircraft, or description…')
        if i == 3:self.search.setPlaceholderText('Search this section…')
        if bands:self.search.setPlaceholderText('Find a band or reference…')
        if pool:self.search.setPlaceholderText('Find a unit, origin or template ID…')
        self.collapse.setVisible(True)
        self.section.setVisible(i!=13)
        self.band_view.setVisible(bands and not self.band_table.isChecked())
        self.band_button.setVisible(bands)
        self.band_table.setVisible(bands)
        self.band_table.setText('Visual editor' if self.band_table.isChecked() else 'Settings Table')
        self.wind_button.setVisible(i==7)
        self.us_carrier_picker.bind(self.model.us_carrier if i == 7 and self.model else None)
        self.sync_carrier_traffic()
        self.wind_button.setEnabled(bool(self.model))
        self.wind_button.setText('Wind over Deck • edited' if self.model and self.model.wind else 'Wind over Deck…')
        if i==6:
            self.rat_era.model().item(4).setEnabled(self.rat_side.currentIndex()==0)
            if self.rat_side.currentIndex() and self.rat_era.currentIndex()==4:
                self.rat_era.blockSignals(True)
                self.rat_era.setCurrentIndex(0)
                self.rat_era.blockSignals(False)
        self.title.setText(self.nav.item(i).text()); self.filters.setVisible(i in SECTIONS and not editing_zones); self.era.setVisible(i in (4,5,8) and self.is_roster())
        self.pool_era_label.setVisible(not self.era.isHidden())
        self.search.setVisible(2<=i<9 or bands)
        if i != 2 or not self.model:
            self.bulk.hide()
        if i==0:
            self.subtitle.setText('Configure your mission and export a new copy. Original files stay untouched.'); self.stack.setCurrentIndex(0); self.refresh_overview(); return
        if i==1:
            self.stack.setCurrentWidget(self.doc)
            self.doc.sync()
            return
        if not self.model:self.stack.setCurrentIndex(0); return
        if i==16:
            self.settings_toolbar.hide()
            self.collapse.hide()
            self.title.setText('Quickstart')
            self.subtitle.setText('Optional • A shortcut to the same settings you can change by hand.')
            self.stack.setCurrentWidget(self.quickstart)
            self.quickstart.bind()
            return
        if i==10:
            self.stack.setCurrentWidget(self.map_panel)
            self.map_panel.bind(self.model)
            self.subtitle.setText(self.map_panel.description())
            return
        if i==8:
            self.advanced.hide()
            if self.section.currentText()=='CTLD Buildables':
                self.detail_scroll.hide()
                self.search.hide()
                self.modified.hide()
                self.reset_selected_button.hide()
                self.subtitle.setText('Edit the F10 construction menu. Choose up to eight Blue units in the order pilots should see them.')
                self.stack.setCurrentWidget(self.ctld_panel)
                self.ctld_panel.bind()
                self.update_collapse()
                return
        if i==15:
            self.subtitle.setText('Preview a page or add aircraft start guides. Save the current JPG or use Export New MIZ to include all selected pages.')
            self.stack.setCurrentWidget(self.kneeboard_panel)
            self.kneeboard_panel.bind(self.model)
            return
        if i==14:
            self.subtitle.setText('Choose which DCS settings to enforce when you export the MIZ.')
            self.stack.setCurrentWidget(self.options_panel)
            self.options_panel.bind(self.model.options)
            return
        if editing_zones:
            self.subtitle.setText('Drag to pan and scroll to zoom. Move and reshape zones in the DCS Mission Editor.')
            self.stack.setCurrentWidget(self.zone_panel)
            self.zone_panel.bind(self.model)
            return
        if i==12:
            self.subtitle.setText('Click a row to copy. In DCS, place an F10 map marker, paste the command, then remove the marker to run it.')
            self.stack.setCurrentWidget(self.zeus_panel)
            self.zeus_panel.bind(self.model,self.pack)
            return
        if i==11:
            self.subtitle.setText('Export New MIZ saves these edits. Weather reports never change mission date or time.')
            self.stack.setCurrentWidget(self.weather_panel)
            self.weather_panel.bind(self.model)
            return
        if i==9 and self.ai_tabs.currentIndex()==1:
            self.subtitle.setText('Choose liveries from any country for Blue or Red AI aircraft.')
            if self.livery_panel is None:
                self.livery_panel = LiveryDialog(self)
                self.livery_panel.setWindowFlags(Qt.Widget)
                self.livery_panel.close_button.hide()
                self.livery_panel.heading.hide()
                self.livery_panel.layout().setContentsMargins(0,0,0,0)
                self.livery_panel.layout().setSpacing(8)
                add_scroll_fades(self.livery_panel)
                self.stack.addWidget(self.livery_panel)
            self.stack.setCurrentWidget(self.livery_panel)
            self.livery_panel.refresh()
            return
        if i==9:
            self.search.hide();self.subtitle.setText("Edit AI templates only. Player aircraft remain unchanged.");self.stack.setCurrentWidget(self.ai_panel);self.ai_panel.refresh();return
        if i in SECTIONS and self.is_roster():
            self.open_roster(i); return
        self.detail_scroll.setVisible(i==2)
        self.stack.setCurrentIndex(1); self.table.blockSignals(True); self.table.setRowCount(0); self.table.clear(); self.rows=[]
        if i==2:
            self.bulk.show()
            blocked = blocked_slots(self.model)
            self.subtitle.setText(ERA_NOTE)
            headers=['Available','Aircraft','Era','Start Location','Origin','Type']
            for slot in self.model.slots:
                name,role,country,era=player_details(self.pack,slot,player_era(self.model,slot,self.era_index))
                start=self.model.starts.get(slot.group_id)
                start_location=(start.location+' · '+self.model.start_changes.get(slot.group_id,start.mode)) if start else 'As authored'
                if slot.aircraft in self.model.mod_types:
                    start_location = 'Air start · Mod'
                if self.model.map_plan and slot.group_id in self.model.map_plan.aircraft:
                    start_location='Ramp · '+self.model.start_changes.get(slot.group_id,start.mode)
                category = player_type(self.player_class(slot))
                self.rows.append((slot,[name,era,start_location,country,category],None))
            self.player_types.bind(self.rows)
            self.player_types.show()
        else:
            sec=self.section.currentText()
            self.subtitle.setText('Select a setting for help or pin it to Favorites. Modified Only shows changes from the imported mission.')
            if i==8:
                self.subtitle.setText('All logistics controls are visible. Choose CTLD Buildables to edit the F10 unit menu.')
            if i==6:
                self.subtitle.setText('Shared traffic rules appear for both coalitions. Choose Traffic Spawn Pools to browse by era.')
            names={13:['Mission Settings.lua'],3:['Mission Era.lua','Mission Settings.lua'],4:['Mission Settings.lua'],5:['Mission Settings.lua'],6:['RAT Settings.lua'],7:['Carrier and Airboss Settings.lua','Mission Settings.lua'],8:['CTLD and CSAR Settings.lua','Mission Settings.lua']}[i]
            headers=['Value','Setting','Category','Description']
            for n in names:
                for f in fields(self.model.scripts[n]):
                    shared = i == 7 and n == 'Mission Settings.lua' and f.key in REFERENCE_KEYS
                    if f.kind=='pool' or (not shared and location(n,f.key)!=(i,sec)):continue
                    if i==6 and rat_side(f.key) not in ('Shared',self.rat_side.currentText()):
                        continue
                    display_name,description=setting(self.pack,n,f.key,human(f.key),f.context)
                    if i==6 and rat_side(f.key)=='Shared':
                        display_name='Shared • '+display_name
                    group=tic.CONTROLS[f.key][0] if f.key in tic.CONTROLS else n.replace('.lua','')
                    if f.key in native_jtac.KEYS:
                        group=native_jtac.GROUP
                    self.rows.append((f,[display_name,group,description],n))
            if defenses and pool:
                if self.defense_pool.bind(self.model, self.rows):
                    self.table.blockSignals(False)
                    self.stack.setCurrentWidget(self.defense_pool)
                    self.subtitle.setText('Select a Blue unit and assign it to a position. Browsing eras leaves the current mission era unchanged.')
                    self.update_collapse()
                    return
                self.defense_table.hide()
                self.defense_pool.era.hide()
                self.modified.show()
                self.reset_selected_button.show()
            if sec=='Home Airfield Defenses':
                self.subtitle.setText('Enable each position separately. TTI uses the Blue air defense group chosen for the mission era.' if self.rows else 'This mission has no home airfield defense settings in Mission Settings.lua.')
            if sec==tic.SECTION:
                from tti.zones import current
                try:
                    count=sum(bool(re.fullmatch(r'TroopsInContactZone-(?:[1-9]\d?|100)',z.name)) for z in current(self.model).all)
                    note=('1 TIC zone found.' if count==1 else f'{count} TIC zones found.' if count
                          else 'No TIC zones found. Add TroopsInContactZone-1 in DCS before using ZONE.')
                except (ValueError,KeyError,IndexError):
                    note='TIC zones could not be checked.'
                self.subtitle.setText('Select one or more spawn references. '+note if self.rows else 'This mission has no Troops in Contact settings. Open a mission with TIC settings in Mission Settings.lua.')
        if bands:
            self.rows.sort(key=lambda row: FIELD_ORDER.get(row[0].key, len(FIELD_ORDER)))
        if bands and not self.band_table.isChecked():
            if self.band_editor.bind(self.model, self.rows):
                self.table.blockSignals(False)
                self.stack.setCurrentWidget(self.band_editor)
                self.subtitle.setText('How far from your airbase or carrier should TTI look for ground missions? Drag either limit or move the entire range.')
                self.update_collapse()
                return
            self.band_table.hide()
            self.band_view.hide()
            self.subtitle.setText('This mission has missing or nonstandard band settings. Review the available fields below.')
        self.table.setColumnCount(len(headers)); self.table.setHorizontalHeaderLabels(headers); self.table.setRowCount(len(self.rows)); self.table.verticalHeader().setDefaultSectionSize(36 if i==2 else 39); self.table.setIconSize(QSize(76,32))
        self.order_rows(i)
        for r,(obj,cols,n) in enumerate(self.rows):
            v=QTableWidgetItem()
            if i==2:
                slot_checkbox(v, obj, self.model, blocked)
            else:
                val=self.model.changes.get(n,{}).get(obj.line,obj.value)
                if obj.kind=='carrier_notice':
                    combo=MenuCombo()
                    for raw, label in AUDIENCES.items():
                        combo.addItem(label,raw)
                    if val not in AUDIENCES:
                        combo.addItem(val,val)
                    combo.setCurrentIndex(combo.findData(val))
                    combo.currentIndexChanged.connect(lambda _,c=combo,f=obj,source=n:self.store(source,f,c.currentData()))
                    self.table.setCellWidget(r,0,combo)
                elif obj.kind in ('bool','pool'):
                    v.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable|Qt.ItemIsUserCheckable); v.setCheckState(Qt.Checked if val=='true' else Qt.Unchecked)
                else:
                    defense = obj.key.startswith('mainAirbaseAntiAirType_')
                    opts = self.model.airbase_defenses() if defense else choices(obj.key)
                    if opts:
                        combo=DefenseCombo() if defense else MenuCombo()
                        current=unquote(val) if obj.kind=='string' else val
                        for opt in dict.fromkeys([*opts,current]):
                            if defense and opt in self.model.database:
                                typ = self.model.database[opt][2]
                                name = unit(self.model,opt,self.era_index)[0]
                                if '_sam_' not in opt:
                                    name = self.pack['units'].get(typ,{}).get('name') or name
                                combo.addItem(f'{name}  ·  {opt}',opt)
                            else:
                                combo.addItem(display(opt),opt)
                        if defense:
                            combo.currentTextChanged.connect(combo.setToolTip)
                            combo.setToolTip(combo.currentText())
                        combo.setCurrentIndex(combo.findData(current)); combo.currentIndexChanged.connect(lambda _,c=combo,f=obj,source=n:self.store(source,f,quote(c.currentData()) if f.kind=='string' else c.currentData()))
                        self.table.setCellWidget(r,0,combo)
                    elif obj.kind=='number' and obj.key==native_jtac.FREQUENCY:
                        spin=DecimalField()
                        spin.setAccessibleName(cols[0])
                        spin.setDecimals(3)
                        # Never clamp the existing channel on a band change. The pair
                        # is validated together in the live status and before export.
                        spin.setRange(-1000000,1000000)
                        spin.setSuffix(' MHz')
                        spin.setValue(float(val))
                        spin.valueChanged.connect(lambda value,f=obj,source=n:self.store(source,f,f'{value:.3f}'))
                        self.table.setCellWidget(r,0,spin)
                    elif obj.kind=='number' and obj.key in tic.CONTROLS:
                        suffix,minimum=tic.CONTROLS[obj.key][3:]
                        decimal=suffix in (' min',' NM',' sec','%')
                        spin=TicNumber() if decimal else IntegerField()
                        if decimal:spin.setDecimals(3)
                        spin.setRange(minimum,100 if obj.key==tic.URBAN else 1000000000)
                        spin.setSuffix(suffix)
                        spin.setValue(float(val) if decimal else int(float(val)))
                        spin.valueChanged.connect(lambda value,f=obj,source=n:self.store(source,f,
                            f'{value:g}' if f.key==tic.URBAN else str(value)))
                        self.table.setCellWidget(r,0,spin)
                    elif obj.kind=='number' and ('seconds' in obj.context.lower() or obj.key in {'sam_respawn_time','constantAirSpawnDelayAfterKilled','carrier_ref_point_update_time','carrier_hold_scan_interval','heloTransportDelayTime'} or 'respawn_time_' in obj.key):
                        holder=QWidget(); h=QHBoxLayout(holder); h.setContentsMargins(0,0,0,0)
                        mins=IntegerField(); mins.setRange(0,10000000); mins.setSuffix(' min'); mins.setValue(int(float(val))//60)
                        secs=IntegerField(); secs.setRange(0,59); secs.setSuffix(' sec'); secs.setValue(int(float(val))%60)
                        for sp in (mins,secs):
                            sp.valueChanged.connect(lambda _,m=mins,s=secs,f=obj,source=n:self.store(source,f,str(m.value()*60+s.value()))); h.addWidget(sp)
                        self.table.setCellWidget(r,0,holder)
                    elif obj.kind=='number':
                        decimal = obj.key in WIND_LABELS or '.' in obj.value or '.' in val
                        spin=DecimalField() if decimal else IntegerField()
                        if decimal and 'MissionDist_' in obj.key:
                            spin.setDecimals(3)
                        if obj.key in WIND_LABELS:
                            spin.setRange(0,10000)
                        else:
                            spin.setRange(0 if 'MissionDist_' in obj.key else -1000000000,1000000000)
                        spin.setValue(float(val) if decimal else int(float(val)))
                        spin.valueChanged.connect(lambda value,f=obj,source=n:self.store(source,f,str(value)))
                        if 'MissionDist_' in obj.key:
                            holder=QWidget(); h=QHBoxLayout(holder); h.setContentsMargins(0,0,0,0); spin.setSuffix(' NM'); h.addWidget(spin); self.table.setCellWidget(r,0,holder)
                        else:self.table.setCellWidget(r,0,spin)
                    else:v.setText(unquote(val))
            self.table.setItem(r,0,v)
            for c,x in enumerate(cols,1):
                item=QTableWidgetItem(x); item.setToolTip(x+('\nLua key: '+obj.key if n else '')); item.setFlags(Qt.ItemIsEnabled|Qt.ItemIsSelectable)
                if i==2 and c==1:
                    item.setToolTip(f'{x}\nDCS type: {obj.aircraft}\nMission slot: {obj.name}')
                if c==5 and i==2:
                    item.setIcon(self.unit_icon(artwork_class(self.player_class(obj),obj.aircraft),''))
                if c==4 and i==2:
                    text = origin_text(x)
                    item.setText(text)
                    item.setToolTip(text)
                    item.setIcon(origin_icon(text, self.table.fontMetrics().lineSpacing()))
                self.table.setItem(r,c,item)
                if i==2 and c==3 and obj.group_id in self.model.starts:
                    start=self.model.starts[obj.group_id]
                    combo=MenuCombo()
                    combo.setStyleSheet('QComboBox {padding:4px;}')
                    for mode in ('Cold','Hot'):
                        combo.addItem(start.location+' · '+mode,mode)
                    combo.setCurrentIndex(combo.findData(self.model.start_changes.get(obj.group_id,start.mode)))
                    combo.currentIndexChanged.connect(lambda _,w=combo,g=obj.group_id,row=r:self.change_temperature(row,g,w.currentData()))
                    combo.setToolTip('Change engine state only. Original start is '+start.mode+'.')
                    self.table.setCellWidget(r,c,combo)
        header=self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        # Keep the existing start and origin delegates on their logical columns.
        if i == 2:
            header.moveSection(header.visualIndex(5), 2)
        header.setStretchLastSection(i != 2)
        widths = (82, 178, 82, 140, 146, 125) if i == 2 else (212, 262, 120)
        for column, width in enumerate(widths):
            self.table.setColumnWidth(column, width)
        if i == 2:
            header.setSectionResizeMode(1, QHeaderView.Stretch)
            header.setSectionResizeMode(4, QHeaderView.Stretch)
        self.table.setWordWrap(True)
        self.table.resizeRowsToContents()
        self.table.blockSignals(False); self.apply_dependencies(); self.filter(self.search.text()); self.update_collapse()
        if i != 2 and not bands:
            self.pin_button.show()
            self.help_button.show()
            self.update_pin()
        if i == 2:
            self.clear_player_detail()
    def open_roster(self,i):
        self.stack.setCurrentIndex(3); self.rows=[]
        self.roster_source='CTLD and CSAR Settings.lua' if i==8 else 'RAT Settings.lua' if i==6 else f'{"Air" if i==4 else "Ground"} Mission Spawns - {self.era.currentText()}.lua'
        previous=self.pool.currentData(); self.pool.blockSignals(True); self.pool.clear()
        for t in dict.fromkeys(f.table for f in fields(self.model.scripts[self.roster_source]) if f.kind=='pool'):
            if i==6 and rat_group(t)!=(self.rat_side.currentText(),self.rat_era.currentText()):
                continue
            if i==5 and ('CONVOY' in t.upper()) != (self.section.currentText()=='Convoy Settings & Rosters'):continue
            if i==8 and not t.endswith(self.era.currentText().replace(' ','').upper()):continue
            self.pool.addItem(pool_name(t) if i!=6 else pool_name(t).replace('Rat Red ','').replace('Rat ','').replace('Large Civ','Large civilian').replace('Large Mil','Large military'),t)
        self.pool.setCurrentIndex(max(0,self.pool.findData(previous))); self.pool.blockSignals(False); self.pool.update_height()
        self.pool.update_height()
        self.subtitle.setText('Browse by coalition and era. Carrier pools are shared across eras and appear under Blue.' if i==6 else 'Choose a spawn pool. Add units from the right or remove them from the left.'); self.refresh_roster(); self.update_collapse()
    def refresh_roster(self,*args):
        if not self.model or not hasattr(self,'roster_source'):return
        self.pool_filters.labels()
        self.pool_filters.add.setEnabled(False)
        if not self.pool.currentData():
            self.included.clear()
            self.available.clear()
            self.roster_info.setText('No matching pools in this mission.')
            return
        n,t=self.roster_source,self.pool.currentData()
        current=self.model.roster(n,t); candidates=self.model.roster_candidates(n,t); baseline=original_roster(self.model,n,t); self.build_convoy_controls()
        side=pool_side(t,[f.key for f in fields(self.model.scripts[n]) if f.table==t])
        unavailable = len(current-self.model.database.keys())
        search=self.search.text().casefold()
        for widget,keys in [(self.included,current),(self.available,candidates-current)]:
            widget.clear()
            for k in sorted((keys & (current ^ baseline)) if self.modified.isChecked() else keys,key=lambda x:self.model.database.get(x,('','',x))[2].casefold()):
                info = metadata(self,k)
                typ,name,role,country,era,cls = info
                if widget is self.available and not self.pool_filters.accepts(info):continue
                if k not in self.model.database and "unavailable" not in role:role+=" • template unavailable"
                text=f'{name} ({cls})\n{origin_text(country)}'
                if search and search not in (text+" "+country+" "+role+" "+era+" "+k).casefold():continue
                item=RosterItem(self.unit_icon(artwork_class(cls,typ),country),text)
                item.setToolTip(text+'\n'+role+' • '+era+'\nActual DCS type: '+unit_type(self.model,k))
                item.setData(Qt.UserRole,k); widget.addItem(item)
        summary = [f'{(side or "Unknown").title()} coalition',f'{len(current)} in this pool',
                   f'{self.available.count()} of {len(candidates-current)} available units shown']
        if unavailable:
            summary.append(f'{unavailable} unavailable')
        if not self.pool_filters.clear.isHidden():
            filters = self.pool_filters.filter_button.toolTip()
            summary.append(filters if len(filters)<75 else 'Filters active')
        self.roster_info.setText('  •  '.join(summary))
        self.pool_filters.add.setText(f'Add All Shown ({self.available.count()})')
        self.pool_filters.add.setEnabled(bool(self.available.count()))
        if self.roster_order.currentIndex():
            self.sort_rosters(self.roster_order.currentIndex())
        self.selected_unit=None; self.ground_photo.setEnabled(False); self.unit_title.setText('Select a unit'); self.unit_image.clear(); self.unit_flags.clear(); self.unit_text.clear(); self.unit_credit.clear()
    def roster_detail(self,item):
        if not item or not self.model:return
        k=item.data(Qt.UserRole)
        if not k:return
        self.selected_unit=k; self.ground_photo.setEnabled(True)
        name,role,country,era,domain=unit(self.model,k,self.era_index)
        name,role,country,era=decorate(self.pack,unit_type(self.model,k),name,role,country,era)
        if k not in self.model.database and "unavailable" not in role:role+=" • template unavailable"
        typ=unit_type(self.model,k)
        image,credit=unit_picture(self.pack,typ,domain,self.unit_class(typ,role,domain,k))
        uses = ', '.join(sorted(countries(typ))) or 'No DCS listing'
        self.unit_title.setText(name); self.unit_image.setPixmap(image); self.unit_flags.setPixmap(self.flag_icon(country).pixmap(76,32)); self.unit_text.setText(f'{role}\n\nOrigin\n{origin_text(country)}\n\nRecommended era: {era}\n\nDCS Use\n{uses}'); self.unit_credit.setText(credit)
    def change_photo(self,player):
        if not self.model:return
        row=self.table.currentRow()
        key=None if player else getattr(self,'selected_unit',None)
        if player and not 0<=row<len(self.rows):return
        if not player and not key:return
        typ=self.rows[row][0].aircraft if player else unit_type(self.model,key)
        def work():
            value=choose_photo(self)
            if value is None:return
            self.pack['units'].setdefault(typ,{})['photo']=value
            self.page(self.nav.currentRow(),False)
            if player:self.table.selectRow(row)
            else:
                for widget in (self.included,self.available):
                    for i in range(widget.count()):
                        if widget.item(i).data(Qt.UserRole)==key:widget.setCurrentRow(i);break
            self.notice.showMessage('Photo updated. Export your data pack to retain or share it.')
        self.run(work)
    def change_roster(self,add):
        if not self.pool.currentData():return
        widget=self.available if add else self.included
        def work():
            for item in widget.selectedItems():self.model.set_roster_unit(self.roster_source,self.pool.currentData(),item.data(Qt.UserRole),add)
            self.refresh_roster()
        self.run(work)
    def clear_player_detail(self):
        self.table.clearSelection()
        self.table.setCurrentCell(-1, -1)
        self.slot_options.setEnabled(False)
        self.air_photo.setEnabled(False)
        self.detail_image.clear()
        self.detail_flags.clear()
        self.detail_name.setText("Select an aircraft")
        self.detail_info.clear()
        self.detail_credit.clear()

    def detail_update(self):
        r=self.table.currentRow()
        if self.nav.currentRow()!=2 or not 0<=r<len(self.rows) or self.table.isRowHidden(r):return
        self.air_photo.setEnabled(True); slot=self.rows[r][0]
        self.slot_options.setEnabled(slot.safe and slot.count==1 and not slot.pending)
        self.slot_options.setText('Aircraft Options…' + (' • edited' if self.model.player_options.get(slot.group_id) else ''))
        name,role,country,era=player_details(self.pack,slot,player_era(self.model,slot,self.era_index))
        image, credit = player_picture(self.pack, slot.aircraft, self.player_class(slot))
        image.setDevicePixelRatio(self.devicePixelRatioF())
        size = (QSize(215, 160) if credit else QSize(108, 108)) * self.devicePixelRatioF()
        self.detail_image.setPixmap(image.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.detail_credit.setText(credit)
        note = 'This aircraft slot can be disabled.' if slot.safe else 'Mixed AI/client group; availability is locked.'
        if slot.pending:
            note = 'Air start near the Blue base. Export and reopen the new MIZ to edit individual aircraft options.'
        if slot.group_id in self.model.deck_slots:
            ship = self.model.deck_slots[slot.group_id]
            note = (f'Cannot spawn without {ship}. Enable it in Carrier Settings first.'
                    if slot.group_id in blocked_slots(self.model) else f'Deck slot on {ship}.')
        self.detail_name.setText(name); self.detail_flags.setPixmap(self.flag_icon(country).pixmap(76,32)); self.detail_info.setText(f'Recommended era: {era}\n\n{role}\n{origin_text(country)}\n\n'+note)
    def update_slot_count(self):
        visible = [slot for r, (slot, _, _) in enumerate(self.rows) if not self.table.isRowHidden(r)]
        shown = sum(slot.count for slot in visible)
        count = sum(s.count for s in self.model.slots if s.group_id not in self.model.disabled)
        limited = len(visible) < len(self.rows)
        for button in self.availability_buttons:
            button.setEnabled(any(s.safe for s in visible))
        summary = f'{count} aircraft slots available' if count else 'No player aircraft available. Enable at least one before export.'
        if limited:
            summary = (f'{shown} shown' if shown else 'No matching aircraft') + '  •  ' + (f'{count} available overall' if count else summary)
        self.slot_count.setText(summary)
        self.slot_count.setStyleSheet("color: #ff9f85; font-weight: bold;" if not count else "")

    def bulk_slots(self,enabled):
        if not self.model or self.nav.currentRow()!=2:
            return
        visible = {slot.group_id for r,(slot,_,_) in enumerate(self.rows)
                   if slot.safe and not self.table.isRowHidden(r)}
        old = self.model.disabled
        availability(self, self.model, old - visible if enabled else old | visible)
        self.refresh_page()
        self.capture_edits()

    def filter(self,s):
        if hasattr(self,'defense_pool') and self.stack.currentWidget()==self.defense_pool:
            self.defense_pool.filter()
            return
        if hasattr(self,'band_editor') and self.stack.currentWidget()==self.band_editor:
            self.band_editor.filter()
            return
        if hasattr(self,'roster_page') and self.stack.currentWidget()==self.roster_page:self.refresh_roster(); return
        if self.stack.currentWidget() != self.table_page:
            return
        players = self.nav.currentRow() == 2
        from tti.modules_ui import favorites
        user_types = favorites() if players and self.my_only.isChecked() else None
        selected = self.player_types.selected() if players else set()
        era = current_era(self.model) if players and self.match_era.isChecked() else None
        for r,(obj,cols,n) in enumerate(self.rows):
            wrong_type = bool(selected) and cols[-1] not in selected
            if era and not matches_era(cols[1], era):
                wrong_type = True
            if user_types is not None and obj.aircraft not in user_types:
                wrong_type=True
            search_key = obj.aircraft if players else getattr(obj,'key','')
            match = s.casefold() in (' '.join(cols)+' '+search_key).casefold()
            advanced_only = n and self.nav.currentRow()!=8 and not self.advanced.isChecked() and advanced(obj.key)
            unchanged = self.modified.isChecked() and not (different(self.model,n,obj) if n else obj.pending or obj.group_id in self.model.disabled or obj.group_id in self.model.start_changes or obj.group_id in self.model.player_options or (self.model.map_plan and obj.group_id in self.model.map_plan.aircraft))
            self.table.setRowHidden(r, bool(wrong_type or not match or advanced_only or unchanged))
        self.table_resize.start()
        self.update_pin()
        if players:
            if self.table.currentRow() >= 0 and self.table.isRowHidden(self.table.currentRow()):
                self.clear_player_detail()
            self.update_slot_count()
    def sync_carrier_traffic(self):
        from tti.carrier_types import traffic_note
        visible = (self.model and self.nav.currentRow() == 6 and self.rat_side.currentText() == 'Blue'
                   and (not self.is_roster() or self.rat_era.currentText() == 'Carrier'))
        note = traffic_note(self.model) if visible else ''
        self.rat_carrier_note.setText(note)
        self.rat_carrier_note.setVisible(bool(note))

    def store(self,n,obj,val):
        self.model.changes.setdefault(n,{})[obj.line]=val
        if not different(self.model,n,obj):reset_field(self.model,n,obj)
        if obj.key in SHIPS and val == 'false':
            lock_decks(self, self.model)
        if obj.key in ('cv_cvn_enable', 'mission_era') and self.nav.currentRow() == 7:
            self.us_carrier_picker.bind(self.model.us_carrier)
        if self.nav.currentRow() == 6:
            self.sync_carrier_traffic()
        if self.stack.currentWidget() not in (self.band_editor,self.defense_pool):
            self.apply_dependencies()
        if obj.key=="mission_era":self.sync_header()
        if self.modified.isChecked() and self.stack.currentWidget()==self.table_page:self.filter(self.search.text())
        if obj.kind in ('bool','string','carrier_notice'):
            self.capture_edits()
    def change(self,item):
        if item.column()!=0 or not self.model or item.row()>=len(self.rows):return
        obj,_,n=self.rows[item.row()]
        if self.nav.currentRow()==2:
            if obj.safe:
                ids = {obj.group_id}
                old = self.model.disabled
                availability(self, self.model, old - ids if item.checkState()==Qt.Checked else old | ids)
                blocked = blocked_slots(self.model)
                with QSignalBlocker(self.table):
                    for row,(slot,_,_) in enumerate(self.rows):
                        if slot.group_id in blocked or slot is obj:
                            slot_checkbox(self.table.item(row,0), slot, self.model, blocked)
                self.detail_update()
                self.update_slot_count()
                if self.modified.isChecked():self.filter(self.search.text())
                self.capture_edits()
        elif n:
            if obj.kind in ('bool','pool'):self.store(n,obj,'true' if item.checkState()==Qt.Checked else 'false')
            elif obj.kind=='string' and not choices(obj.key):self.store(n,obj,quote(item.text()))
    def is_roster(self):
        return self.section.currentText().casefold().endswith('spawn pools') or self.section.currentText()=='Convoy Settings & Rosters'
    def section_key(self):return (self.nav.currentRow(),self.section.currentText())
    def update_collapse(self):
        collapsed=self.section_key() in self.collapsed
        self.collapse.setText('Expand Section' if collapsed else 'Collapse Section')
        self.stack.setVisible(not collapsed)
    def toggle_section(self):
        k=self.section_key()
        if k in self.collapsed:self.collapsed.remove(k)
        else:self.collapsed.add(k)
        self.update_collapse()
    def apply_dependencies(self):
        if not self.model or self.nav.currentRow()<3:return
        radio = {}
        issue = ''
        if self.section_key() == (5,'Mission Settings'):
            radio = {key:self.session.value(self.session.keys[key]) for key in native_jtac.KEYS
                     if key in self.session.keys}
            if radio:
                radio['mission_era'] = quote(current_era(self.model))
                status = native_jtac.status(radio)
                issue = native_jtac.channel_error(radio)
                self.subtitle.setText('Invalid JTAC channel  •  '+issue if issue else status)
        self.table.blockSignals(True)
        for r,(f,cols,n) in enumerate(self.rows):
            if not n or not dependencies(f.key):continue
            blocked = self.session.requirements((n,f.key), self.pack, blocked_only=True)
            reason = 'Inactive • Requires ' + ', '.join(blocked) if blocked else ''
            if issue and f.key in native_jtac.RADIO:
                reason = '\n'.join(filter(None,(issue,reason)))
            widget=self.table.cellWidget(r,0)
            if widget:
                if f.key==native_jtac.FREQUENCY and isinstance(widget, DecimalField):
                    widget.setSingleStep(0.001 if radio.get(native_jtac.MODULATION)=='"AM"' else 0.025)
                widget.setEnabled(not blocked)
                hint = widget.currentText() if isinstance(widget, DefenseCombo) else ''
                widget.setToolTip('\n'.join(filter(None, (hint,reason))))
            item=self.table.item(r,0)
            if item and f.kind=='bool':
                item.setFlags(Qt.ItemIsSelectable | (Qt.ItemIsEnabled|Qt.ItemIsUserCheckable if not blocked else Qt.NoItemFlags))
            for column in (1,2,3):
                cell = self.table.item(r,column)
                if not cell:continue
                text = cols[column-1]
                if reason and column == 3:
                    text = reason + '\n' + text
                cell.setText(text)
                cell.setToolTip('\n'.join(filter(None,(reason,cols[column-1],'Lua key: '+f.key))))
                if issue and f.key in native_jtac.RADIO and column==1:
                    cell.setForeground(QColor('#ffb454'))
                else:
                    cell.setData(Qt.ForegroundRole, QColor('#99aabd') if blocked and column!=3 else None)
        self.table_resize.start()
        self.table.blockSignals(False)
    def convoy_field_keys(self,pool):
        if 'RED_GROUNDCONVOY' in pool:return {'convoy_missions_autostart','convoy_map_markers','redGroundConvoyMaxUnits'}
        if 'RED_SEACONVOY' in pool:return {'ship_convoy_missions_autostart','ship_convoy_map_markers','redSeaConvoyMaxUnits'}
        return set()
    def build_convoy_controls(self):
        while self.convoy_layout.rowCount():self.convoy_layout.removeRow(0)
        visible=self.section.currentText()=='Convoy Settings & Rosters'; self.convoy_controls.setVisible(visible)
        if not visible:return
        n='Mission Settings.lua'
        self.convoy_layout.addRow(label('Shared mission settings • apply to all eras','muted'))
        pool=self.pool.currentData() or ''
        for f in fields(self.model.scripts[n]):
            if f.kind=='pool' or (location(n,f.key)!=(5,'Convoy Settings & Rosters') and f.key not in ('convoy_missions_autostart','ship_convoy_missions_autostart')):continue
            if f.key not in self.convoy_field_keys(pool):continue
            if self.modified.isChecked() and not different(self.model,n,f):continue
            if not self.advanced.isChecked() and advanced(f.key):continue
            name,desc=setting(self.pack,n,f.key,human(f.key),f.context)
            val=self.model.changes.get(n,{}).get(f.line,f.value)
            if f.kind=='bool':
                w=QCheckBox(); w.setChecked(val=='true'); w.toggled.connect(lambda v,f=f:self.store(n,f,'true' if v else 'false'))
            elif f.kind=='number':
                w=IntegerField(); w.setRange(0,1000000); w.setValue(int(float(val))); w.valueChanged.connect(lambda v,f=f:self.store(n,f,str(v)))
            else:continue
            w.setToolTip(desc); row=QWidget(); layout=QHBoxLayout(row); layout.setContentsMargins(0,0,0,0); layout.addWidget(w); b=QPushButton('Reset'); b.clicked.connect(lambda _,f=f:(reset_field(self.model,n,f),self.refresh_roster())); layout.addWidget(b); layout.addStretch(); self.convoy_layout.addRow(name,row)
        self.convoy_layout.addRow(label('Friendly convoy quantity and reinforcement roster are not exposed in the supplied settings. Reinforcement quantities are editable.','muted'))
    def reset_selected(self):
        if not self.model:return
        if self.stack.currentWidget()==self.band_editor:
            self.band_editor.reset()
            return
        if self.stack.currentWidget()==self.roster_page:
            n,t=self.roster_source,self.pool.currentData()
            if not t:return
            selected={x.data(Qt.UserRole) for w in (self.included,self.available) for x in w.selectedItems()}
            for f in fields(self.model.scripts[n]):
                if f.table==t and f.key in selected:reset_field(self.model,n,f)
            self.model.additions.get(n,{}).get(t,set()).difference_update(selected)
            self.refresh_roster();return
        r=self.table.currentRow()
        if self.stack.currentWidget()==self.table_page and 0<=r<len(self.rows):
            f,_,n=self.rows[r]
            if n:
                reset_field(self.model,n,f)
                if f.key in SHIPS:lock_decks(self, self.model)
            else:
                if f.group_id not in blocked_slots(self.model):self.model.disabled.discard(f.group_id)
                self.model.start_changes.pop(f.group_id,None)
            self.refresh_page()
    def reset_section(self):
        if not self.model or self.nav.currentRow()<2:return
        prompt = ('Restore slot availability and start types? Aircraft Options and map positions will stay as edited.' if self.nav.currentRow()==2
                  else 'Restore all distance bands and starting references, including hidden bands?' if self.nav.currentRow()==13
                  else 'Restore this section to the imported mission values?')
        if QMessageBox.question(self,'Reset Section',prompt)!=QMessageBox.Yes:return
        if self.stack.currentWidget()==self.ctld_panel:
            self.model.ctld.reset()
            self.ctld_panel.refresh()
            return
        if self.nav.currentRow()==7:
            self.model.wind.clear()
            if self.model.us_carrier:
                self.model.us_carrier = self.model.us_carrier.reset()
        if self.stack.currentWidget()==self.roster_page:
            n,t=self.roster_source,self.pool.currentData()
            for f in fields(self.model.scripts[n]):
                if f.table==t:reset_field(self.model,n,f)
            self.model.additions.get(n,{}).pop(t,None)
            if self.section.currentText()=='Convoy Settings & Rosters':
                for f in fields(self.model.scripts['Mission Settings.lua']):
                    if f.key in self.convoy_field_keys(t):reset_field(self.model,'Mission Settings.lua',f)
        else:
            blocked = blocked_slots(self.model)
            for f,_,n in self.rows:
                if n:reset_field(self.model,n,f)
                else:
                    if f.group_id not in blocked:self.model.disabled.discard(f.group_id)
                    self.model.start_changes.pop(f.group_id,None)
            if self.nav.currentRow()==7:lock_decks(self, self.model)
        self.refresh_page()
    def capture_edits(self):
        if not self.model or not self.session or self.session.model is not self.model:
            return
        if self.session.capture(self.pack):
            self.update_history()
            self.validation_timer.start()

    def update_history(self):
        history = self.session
        for action, stack, title in ((self.menu_bar.undo, history.undo, 'Undo'), (self.menu_bar.redo, history.redo, 'Redo')):
            action.setEnabled(bool(stack))
            detail = history.current.title if action is self.menu_bar.undo else stack[-1].title if stack else ''
            action.setToolTip(f'{title} {detail}' if stack else f'Nothing to {title.lower()}')
        self.update_advanced()

    def update_advanced(self):
        hidden = list(self.session.hidden_advanced()) if self.session and not self.advanced.isChecked() else []
        self.advanced.setText('Advanced Settings' + (f' ({len(hidden)} hidden)' if hidden else ''))
        self.advanced.setToolTip('Hidden edits across this mission\n' +
            '\n'.join(self.session.describe(ref,self.pack)[0] for ref in hidden) if hidden else
            'Show technical settings. This preference is saved on this computer.')

    def step_history(self, forward=False):
        if not self.model:
            return
        self.capture_edits()
        title = self.session.step(forward)
        if not title:
            return
        self.update_history()
        selected = self.selected_setting()
        self.refresh_page()
        if selected:
            for row, (f, _, source) in enumerate(self.rows):
                if source and (source, f.key) == selected and not self.table.isRowHidden(row):
                    self.table.selectRow(row)
                    break
        self.sync_edit_status()
        self.validation_timer.stop()
        self.refresh_validation()
        self.notice.showMessage(('Redid ' if forward else 'Undid ') + title, 3500)

    def refresh_validation(self):
        if not self.model:
            return
        issues = {}
        try:
            self.model.validate(by_page=issues)
        except (ValueError, KeyError, IndexError) as exc:
            issues = {0:[str(exc)]}
        if issues == self.validation:
            return
        self.validation = issues
        for page in self.nav.order:
            item = self.nav.item(page)
            messages = issues.get(page, [])
            item.setToolTip('\n'.join(messages))
            item.setData(Qt.AccessibleDescriptionRole, item.toolTip())
        view = self.nav.view
        view.validation_pages = set(issues)
        decorate_navigation(view, self.nav.order, *view.nav_colors)

    def selected_setting(self):
        row = self.table.currentRow()
        if self.stack.currentWidget() == self.table_page and 0 <= row < len(self.rows) and not self.table.isRowHidden(row):
            field, _, source = self.rows[row]
            if source:
                return source, field.key

    def setting_menu(self, point):
        row = self.table.rowAt(point.y())
        if row < 0 or row >= len(self.rows) or not self.rows[row][2]:
            return
        self.table.selectRow(row)
        ref = self.selected_setting()
        if not ref:
            return
        menu = QMenu(self.table)
        menu.addAction('Setting Help…', lambda: self.global_search(selected=ref))
        menu.addAction('Remove from favorites' if favorite_id(ref) in self.pins else 'Add to favorites',
                       lambda: self.toggle_pin(ref))
        menu.exec(self.table.viewport().mapToGlobal(point))
        menu.deleteLater()

    def update_pin(self, *args):
        ref = self.selected_setting()
        self.pin_button.setEnabled(bool(ref))
        self.pin_button.setText('★ Unpin' if ref and favorite_id(ref) in self.pins else '☆ Pin')
        self.pin_button.setShortcut('Ctrl+D')

    def toggle_pin(self, ref):
        if not ref:
            return
        self.pins.symmetric_difference_update([favorite_id(ref)])
        self.deck.settings.setValue('settings/favorites', sorted(self.pins))
        self.update_pin()

    def change_advanced(self, checked):
        self.deck.settings.setValue('settings/advanced', checked)
        self.update_advanced()

    def open_setting(self, ref):
        source, key = ref
        if not source:
            if key == 'additions':
                self.review_changes()
                return
            if key in ('loadouts','liveries'):
                self.open_ai('Liveries' if key=='liveries' else 'Loadouts')
                return
            if key in ('positions','bullseye'):
                self.open_mission_map('Blue Bullseye' if key=='bullseye' else 'Enemy CAP')
                return
            self.nav.setCurrentRow(AREAS[key][1])
            self.search.clear()
            self.modified.setChecked(False)
            if key == 'zones':
                self.zone_tabs.setCurrentIndex(1)
            elif key == 'buildables':
                self.section.setCurrentText('CTLD Buildables')
            elif key == 'wind':
                self.edit_wind()
            elif key == 'us_carrier':
                self.us_carrier_picker.ship.setFocus()
            elif key == 'use_saved':
                self.overview_tabs.setCurrentIndex(0)
            return
        if source == 'CTLD':
            self.nav.setCurrentRow(8)
            self.section.setCurrentText('CTLD Buildables')
            self.collapsed.discard(self.section_key())
            self.refresh_page()
            self.ctld_panel.grid.setCurrentCell(int(key), 0)
            return
        self.jump_target(('setting', source, key))

    def browse_settings(self):
        self.capture_edits()
        pinned = any(favorite_id(ref) in self.pins for ref in self.session.index)
        self.global_search(tab=1 if pinned else 2 if self.session.recent else 0)

    def global_search(self, checked=False, *, selected=None, tab=0):
        if not self.model:
            return
        self.capture_edits()
        dialog = SettingFinder(self, selected)
        dialog.tabs.setCurrentIndex(tab)
        if dialog.exec():
            self.open_setting(dialog.ref())
        dialog.deleteLater()

    def validate(self):
        if not self.model:raise ValueError('Import a mission first.')
        errs=self.model.validate()
        if errs:raise ValueError('\n'.join(errs))
        notes = notices(self.model)
        count = len(self.model.database)
        summary = f'Structural checks passed. Found {count} database templates.'
        if notes:
            summary += '\n\nReview before export\n' + '\n'.join('• '+note for note in notes)
        else:
            summary += '\nAll active roster entries resolve to mission templates.'
        summary += '\n\nDCS runtime behavior is not verified.'
        QMessageBox.information(self,'Mission validation',summary)
    def reset(self):
        if self.model and QMessageBox.question(self,'Reset','Discard all configuration edits?')==QMessageBox.Yes:
            from tti.kneeboard import MODES
            self.model.kneeboard = MODES[0]
            self.model.startup_guides = self.model.original_guides
            self.model.use_saved = self.model.source.original
            self.model.start_changes.clear()
            self.model.options.changes.clear()
            self.model.player_options.clear()
            self.model.zone_edit=None
            if self.model.map_plan:self.model.map_plan.reset()
            self.model.bullseye=None
            self.model.weather.changes.clear()
            self.model.wind.clear()
            if self.model.us_carrier:
                self.model.us_carrier = self.model.us_carrier.reset()
            self.model.ctld.reset()
            self.model.liveries.changes.clear()
            self.model.ai.changes.clear()
            if self.model.mods:
                from tti.mod_aircraft import stage
                stage(self.model, ())
            self.model.changes.clear();self.model.disabled.clear();self.model.additions.clear();self.page(self.nav.currentRow())
            self.sync_edit_status()
    def save(self):
        if not self.model:return
        p,_=QFileDialog.getSaveFileName(self,'Save Settings Preset','','TTI preset (*.json)')
        if p and self.run(lambda:pathlib.Path(p).write_text(json.dumps(self.model.preset(),indent=2),encoding='utf-8')):
            self.notice.showMessage('Settings preset saved. Use Save Aircraft Profile for aircraft options.', 5500)
    def load(self):
        if not self.model:return
        p,_=QFileDialog.getOpenFileName(self,'Load Preset','','TTI preset (*.json)')
        if not p:return
        if self.has_pending_edits() and QMessageBox.question(self, 'Load settings preset',
            'Replace settings, slot availability and start types with this preset? Map edits and aircraft options will stay as edited.',
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
            return
        self.run(lambda:(self.model.load_preset(json.loads(pathlib.Path(p).read_text(encoding='utf-8-sig'))),self.page(self.nav.currentRow())))
    def sync_source(self, page):
        m = self.model
        self.source_panel.setVisible(bool(m) and page == 0)
        if not m:
            return
        self.source_check.setChecked(m.use_saved)
        self.source_check.setEnabled(not m.source.issue or m.use_saved)
        if m.source.issue:
            hint = m.source.issue
        elif m.use_saved:
            hint = f'{len(m.scripts)} Lua files required • DCS File Access required\n{m.source.directory}'
        else:
            hint = 'Current source • Embedded MIZ settings' if m.source.paths else 'Current source • Embedded DO SCRIPT settings'
        self.source_hint.setText(hint)

    def toggle_source(self, checked):
        self.model.use_saved = checked
        self.sync_source(self.nav.currentRow())
        if self.nav.currentRow()==0:
            self.refresh_overview()
        if checked:
            self.source_help()

    def source_help(self):
        m = self.model
        if not m:
            return
        if m.source.issue:
            self.error(m.source.issue)
            return
        location = ('This mission uses a manual folder override.' if m.source.manual else
                    'Use your active DCS profile. For DCS.openbeta, replace DCS with DCS.openbeta.')
        box = QMessageBox(self)
        box.setWindowTitle('Saved Games Setup')
        box.setIcon(QMessageBox.Warning)
        box.setTextFormat(Qt.PlainText)
        box.setText(f'All {len(m.scripts)} Lua files must be directly inside this folder\n\n'
                    +m.source.directory+'\\\n\n'+location)
        box.setInformativeText(
            '1. For trusted missions only, close DCS and review DCS File Access. The default '
            'loader needs lfs. Saving progress also needs io. Enabling these affects every mission '
            'in the selected DCS installation. See Documentation → DCS File Access.\n\n'
            '2. Choose File → Export Lua to Saved Games and select the parent profile folder. '
            'If you export elsewhere, copy the entire settings folder to the path above.\n\n'
            '3. Fly the exported MIZ with this option enabled. External files override the '
            'embedded settings. Missing files can stop mission initialization. '
            'Uncheck the option to use the MIZ alone.')
        box.setDetailedText('\n'.join(sorted(m.scripts)))
        box.exec()

    def export(self):
        if not self.model:return
        from tti.mission_save import MissionSave
        p=MissionSave(self,self.model.path,model=self.model).choose()
        if p:
            def work():
                self.model.export(p, tag_briefing=True)
                if self.model.use_saved:
                    prompt = ('The MIZ is configured for Saved Games. Export the matching Lua files now?\n\n'
                              +self.model.source.directory+'\\\n\nDCS persistence file access is required.')
                    if QMessageBox.question(self,'MIZ exported',prompt)==QMessageBox.Yes:
                        if not self.saved(companion=False):
                            return False
                else:
                    QMessageBox.information(self,'Export complete',p)
                self.mark_exported(p)
                return True
            return self.run(work)
        return False

    def saved(self, _clicked=False, *, companion=True):
        if not self.model:return
        if self.model.mod_types and QMessageBox.question(self, 'Mod aircraft in Saved Games',
                'Player slots and the mod database travel in the exported MIZ. Using these pool settings with '
                'a stock mission can leave aircraft missing. Continue with matching modded missions only?',
                QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel) != QMessageBox.Yes:
            return
        p=QFileDialog.getExistingDirectory(self,'Select the DCS profile folder or a staging directory')
        if p:
            def work():
                out=self.model.save_games(p)
                message = (f'Exported {len(self.model.scripts)} Lua files to\n{out}\n\nRequired location for this mission\n'
                    +self.model.source.directory+'\\\n\nUse your active profile. DCS must allow the file access used by persistence. '
                    'Only load trusted Lua files.')
                ship = self.model.us_carrier
                if companion and ship and ship.changed:
                    from tti.carrier_types import SHIPS as US_SHIPS
                    message += ('\n\nSaved Games Lua files cannot change the CVN-7X ship. '
                                f'Export a companion MIZ with {US_SHIPS[ship.selected]} now?')
                    if QMessageBox.question(self, 'Lua settings exported', message,
                                            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes) != QMessageBox.Yes:
                        return True
                else:
                    QMessageBox.information(self,'Settings exported',message)
                if companion:
                    from tti.mission_save import MissionSave
                    target=MissionSave(self,self.model.path,True,model=self.model).choose()
                    if target:
                        self.model.export(target,saved=True,tag_briefing=True)
                        if self.model.use_saved:
                            self.mark_exported(target)
                return True
            return self.run(work)
if __name__=='__main__':
    app=QApplication(sys.argv); install_theme(app); w=Window(); w.show()
    if sys.argv[1:] == ['--tti-package-check']:
        from PySide6.QtGui import QImageReader
        from PySide6.QtNetwork import QSslSocket
        from tti.kneeboard_ui import startup_jpeg
        from tti.startup import GUIDES
        import ssl
        formats = {bytes(f) for f in QImageReader.supportedImageFormats()}
        ok = ({b'jpeg', b'png', b'webp', b'svg', b'bmp'} <= formats and
              QSslSocket.supportsSsl() and ssl.create_default_context().check_hostname and
              all(startup_jpeg(GUIDES['fa-18c'], 'vintage', i)
                  for i in range(len(GUIDES['fa-18c'].pages))) and
              all(not photo.isNull() for photo in w.deck.images) and
              not w.grab().isNull())
        # Decode a real frame from the bundled video in the Windows smoke test.
        from PySide6.QtCore import QElapsedTimer
        elapsed = QElapsedTimer()
        elapsed.start()
        while w.welcome.frame.isNull() and elapsed.elapsed() < 10000:
            app.processEvents()
            if not w.welcome.motion.isVisible():
                break
            from time import sleep
            sleep(0.01)
        ok = ok and not w.welcome.frame.isNull() and not w.welcome.poster.isNull()
        w.close()
        sys.exit(0 if ok else 1)
    from tti.update_ui import startup
    if len(sys.argv)>1 and sys.argv[1] not in ('--tti-updated', '--tti-restored'):
        w.run(lambda:w.import_path(sys.argv[1]))
    startup(w, sys.argv[1:])
    sys.exit(app.exec())
