"""Local visual preferences. No mission state or exported assets are involved."""
from dataclasses import dataclass
import re

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QLinearGradient
from PySide6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from tti.appearance import decorate_navigation
from tti.core import ROOT
from tti import skins, relief, dcs
from tti.inputs import Choice
from tti.compatibility import VERSION
from tti.update_ui import AUTO
from PySide6.QtWidgets import QCheckBox, QTabWidget, QFormLayout, QTableWidget

KEY = 'appearance/theme'


@dataclass(frozen=True)
class Theme:
    name: str
    base: str
    panel: str
    accent: str
    secondary: str
    font: str = 'Inter'
    radius: int = 6
    mark: str = ''
    paper: str = ''


THEMES = {
    'original': Theme('TTI Classic', '#091321', '#192f48', '#65caff', '#ffad24', 'DM Sans'),
    'ops': Theme('TTI Operations', '#1b2024', '#30383d', '#9bc7db', '#e4b971', 'Segoe UI', 2),
    'dark': Theme('Dark', '#070709', '#232429', '#d5d9e1', '#a1b5cc'),
    'bright': Theme('Bright', '#14263e', '#284767', '#72cbff', '#ffc458', paper='#f3f8ff'),
    'red': Theme('Red', '#190c11', '#43212b', '#ff8282', '#ffc399'),
    'redblack': Theme('Red & Black', '#050505', '#241113', '#ff5259', '#ff8b82'),
    'green': Theme('Green', '#061913', '#164134', '#6de6ac', '#caf691'),
    'blue': Theme('Blue', '#060f2b', '#143773', '#7aaaff', '#66ecff'),
    'yellow': Theme('Yellow', '#191709', '#3a341c', '#ffdb40', '#ffa442'),
    'brown': Theme('Brown', '#1c110b', '#483126', '#edb078', '#ffe3ac'),
    'pink': Theme('Pink', '#210f20', '#492342', '#ff91c9', '#ecc1ff'),
    'dcs': Theme('DCS Launcher', '#0e1218', '#30363f', '#f7b234', '#ffda85', 'Bahnschrift', 2, 'OPS'),
    'steam': Theme('Steam', '#171a21', '#203e57', '#66c0f4', '#b5e25c', 'Segoe UI', 3, 'LIBRARY'),
    'msfs': Theme('MSFS 2024', '#05263f', '#105278', '#41e4ff', '#faffff', 'Segoe UI', 1, 'FLIGHT   /   24', '#e6f7ff'),
    'bms': Theme('Falcon BMS 4.37', '#293741', '#425461', '#8efa82', '#c9e8ff', 'Tahoma', 0, '4.37   /   TE'),
    'janes': Theme("Jane’s Fighters Anthology", '#17181c', '#404552', '#ffca55', '#94e9e4', 'Tahoma', 0, 'FIGHTERS  /  97'),
    'arma': Theme('Arma 3', '#141611', '#35392e', '#c3ce7c', '#f0e9bf', 'Bahnschrift', 0, '///   NATO'),
    'lomac': Theme('Lock On · LOMAC', '#091424', '#294669', '#99d8ff', '#ffac4c', 'Verdana', 1, 'MISSIONS'),
    'blizzard': Theme('Blizzard Launcher', '#101521', '#202d48', '#38acff', '#86e4ff', 'Segoe UI', 8, 'DESKTOP'),
    'ru': Theme('Russian Fighter', '#080505', '#311013', '#ff5353', '#ffb2a1', 'Bahnschrift', 2, 'БОРТ  27'),
    'cm': Theme('Assetto Corsa · CM', '#121214', '#252529', '#ff6255', '#ff8b64', 'Segoe UI', 0, 'DRIVE'),
    'wt': Theme('War Thunder', '#141d23', '#32404b', '#ff734f', '#ffce82', 'Arial Narrow', 1, 'HANGAR'),
    'fort': Theme('Fortnite', '#072883', '#104bb6', '#ffdf32', '#fff172', 'Impact', 13, 'LOBBY'),
    'arc': Theme('ARC Raiders', '#151b1c', '#323932', '#ffdb57', '#ff764b', 'Bahnschrift', 3, 'EXPEDITION'),
    'sky': Theme('Skyrim', '#101415', '#282e31', '#e6eaee', '#c0d4dc', 'Georgia', 0, 'NORTH'),
    'lol': Theme('League of Legends', '#031220', '#092338', '#dfbf78', '#66e5ec', 'Georgia', 0, 'RIFT'),
    'pip': Theme('Fallout 3 · Pip-Boy','#041409','#102e18','#83fc8e','#c7ffbb','Consolas',6,'DATA'),
    'win95': Theme('Windows 95','#171d28','#30394d','#c0c0c0','#eeeeee','Tahoma',0,'CLASSIC','#c0c0c0'),
    'mac': Theme('macOS','#162132','#324665','#79b5ff','#cfdbff','Segoe UI',10,'DESKTOP','#eceff5'),
    'slack': Theme('Slack','#26122e','#48214f','#8fe5c5','#ffc568','Segoe UI',6,'CHANNELS'),
    'f18': Theme('F/A-18C Hornet','#07110e','#132720','#77ec91','#bcff94','Consolas',2,'DDI'),
    'f16': Theme('F-16C Viper','#0d161d','#1b2f3e','#83f7cd','#faf399','Bahnschrift',1,'MFD'),
    'f14': Theme('F-14 Tomcat','#141715','#26312a','#c1ef80','#ffbb4d','Consolas',3,'TID'),
    'su27': Theme('Su-27 Flanker','#082027','#17444e','#83f8ee','#ffb774','Bahnschrift',3,'СУ-27'),
    'term': Theme('Classified Terminal','#100f08','#2e2715','#ffc349','#ffe196','Consolas',0,'RESTRICTED'),
    'cs': Theme('Counter-Strike 1.6','#232922','#48543f','#edcd76','#d6dfb9','Tahoma',0,'SERVER'),
    'blocks': Theme('Minecraft','#131b13','#32432a','#99da5b','#d6f2be','Consolas',0,'WORLD'),
    'ron': Theme('Ready or Not','#101317','#292d32','#ff7357','#edcc89','Bahnschrift',1,'BRIEFING'),
    'axolotl': Theme('Axolotl','#062538','#10465d','#ff9eb2','#72f5ed','Trebuchet MS',14,'LAGOON'),
    'gun': Theme('Gun Nut', '#171710', '#383529', '#edc184', '#ff9232', 'Consolas', 2, 'ARMORY'),
}


GROUPS = (
    ('ORIGINAL', ('original','ops','dark','bright','red','redblack','green','blue','yellow','brown','pink')),
    ('SIMULATORS & LAUNCHERS', ('dcs','steam','msfs','bms','janes','arma','lomac','blizzard','cm')),
    ('AIRCRAFT', ('f18','f16','f14','su27')),
    ('GAMES', ('pip','cs','blocks','ron','wt','fort','arc','sky','lol')),
    ('DESKTOP', ('win95','mac','slack','term')),
    ('SPECIAL EDITIONS', ('axolotl','ru')),
)


def saved(settings=None):
    settings = settings or QSettings('Through The Inferno', 'Mission Configurator')
    key = settings.value(KEY, 'original', type=str)
    return key if key in THEMES else 'original'


def mix(a, b, amount):
    channels = zip(QColor(a).getRgb()[:3], QColor(b).getRgb()[:3])
    return QColor(*(round(x + (y-x)*amount) for x,y in channels)).name()


def gradient(a, b, vertical=0):
    return f'qlineargradient(x1:0,y1:0,x2:{1-vertical},y2:{vertical},stop:0 {a},stop:1 {b})'


def stylesheet(source, key):
    source = source.replace('url(assets/', 'url(' + (ROOT / 'assets').as_posix() + '/')
    if key == 'original':
        # Use the native DM Sans spacing for Classic, including its dialogs.
        return source + """
        QWidget {font-family:"DM Sans","Inter","Segoe UI";font-size:15px;}
        QLabel#heading, QLabel#missionHeading, QLabel#heroTitle, QLabel#guideCover,
        QLabel#guideSection {letter-spacing:0px;}
        QListWidget#navigation, QLabel#muted, QLabel#credit, QPushButton, QTabBar::tab,
        QHeaderView::section, QPushButton#missions, QToolTip {font-size:14px;}
        QListWidget#navigation::item {padding:8px;}
        QTabBar::tab {padding:6px 14px;}
        QWidget#missionActions QPushButton {padding-top:6px;padding-bottom:6px;}
        QLabel#kicker, QLabel#metricLabel {font-size:12px;}
        QLabel#metricLabel, QLabel#kicker {letter-spacing:0px;}
        QPushButton#photoControl, #editorFooter QPushButton#missions,
        #editorFooter QPushButton#photoControl {font-size:13px;}
        QWidget#missionActions QPushButton, QWidget#slotActions QPushButton {
            font-size:13px;padding-left:6px;padding-right:6px;}
        QFrame#rail QPushButton {font-size:12px;padding-left:5px;padding-right:5px;}
        """
    t = THEMES[key]
    base, panel, a = t.base, t.panel, t.accent
    border = mix(panel, a, .35)
    hover = mix(panel, a, .2)
    pale = mix(a, '#ffffff', .72)
    # Recolour only the global chrome. Leave map symbols and mission warnings alone.
    colors = {}
    for value, old in (
        (base, '101722 0e1b2c 091321 0a1626 102337 0e1d31'),
        (mix(base,panel,.43), '101f33 162231 101e30 14263a 1a2a3c 142236 182535'),
        (panel, '253c55 192e44 192f48 16273b 20354d 192638 22364c 1b293a 25374b 1b3047 1c344c 2a4056'),
        (hover, '2a4c69 244465 31516c 24556b 244b62 1b4462 15304c 193850'),
        (mix(panel,a,.32), '225073 245a7a'),
        (border, '304259 334861 405a72 415b74 3c526a 3b536c 344c63 364b61 22354a 405771 3b536d 2a3e53 39536e 2b4055 385068 344d64 456078'),
        (a, '65caff 84d8ff 61d1ff 60ccff 76d3ff 5ed4e5 83ddff 4bbafa 9fe3ff 39b7c8'),
        (pale, 'a4e4ff b5e8ff 8ee8f3 a1e6ff 8cdbff ace7ff'),
        (mix(pale,'#ffffff',.64), 'd9e5f1 e9f1fb f6f9ff f1f7ff'),
        (mix(pale,'#999999',.38), 'b9cde1 aec6da cfdeef c7def0'),
    ):
        colors.update(('#'+c,value) for c in old.split())
    css = re.sub('#[0-9a-f]{6}', lambda m:colors.get(m[0],m[0]), source)
    for rgba, color in [('13,28,46,235',panel),('10,24,40,210',base),('10,23,40,215',base)]:
        css = css.replace('rgba('+rgba+')',color)
    css = re.sub(r'border-radius:(?:5|6|9|10)px',f'border-radius:{t.radius}px',css)
    rail = t.paper or gradient(panel,base,1)
    ink = base if t.paper else pale
    kicker = base if t.paper else a
    primary = gradient(a, mix(a,t.secondary,.32),1)
    if key in ('steam','msfs'):
        primary = gradient(a,t.secondary)
    if key in ('arma','bms','dcs','blizzard','ru'):
        primary = a
    css += f"""
    QFrame#rail {{background:{rail};border-right:1px solid {border};}}
    QFrame#rail QLabel#muted,QListWidget#navigation {{color:{ink};}}
    QFrame#rail QLabel#kicker {{color:{kicker};}}
    QListWidget#navigation::item:hover {{background:{panel};color:white;}}
    QListWidget#navigation::item:selected {{background:{panel};border-left:3px solid {a};color:{pale};}}
    QLabel#heading,QLabel#missionHeading,QLabel#kicker,QPushButton#primary,QTabBar::tab,
    QListWidget#navigation {{font-family:"{t.font}","Inter";}}
    QPushButton#primary {{background:{primary};color:#0a1420;border:1px solid {a};}}
    QPushButton#primary:hover {{background:{pale};}}
    QPushButton#primary:pressed {{background:{t.secondary};}}
    QPushButton#primary:disabled {{background:{panel};color:#acb5c0;}}
    QPushButton#missions {{background:{panel};border-color:{border};color:{pale};}}
    QTableView::item:selected,QTreeView::item:selected {{background:{hover};color:white;}}
    """
    if key in ('janes','lomac'):
        css += f'QPushButton,QTabBar::tab {{border:2px outset {border};background:{gradient(hover,base,1)};}} QPushButton:pressed {{border-style:inset;}}'
    if key in ('arma','bms','msfs'):
        css += f'QListWidget#navigation::item:selected,QTabBar::tab:selected {{background:{a};color:{base};}}'

    if key == 'bright':
        css += f'''
        QFrame#panel,QWidget#settings {{background:{t.paper};}}
        QFrame#panel QLabel,QWidget#settings QLabel,
        QFrame#panel QCheckBox,QWidget#settings QCheckBox,QFrame#panel QRadioButton,
        QFrame#panel QGroupBox,QWidget#settings QGroupBox {{color:{base};}}
        QFrame#panel QLabel#kicker,QFrame#panel QLabel#metricLabel {{color:#0063a0;}}
        '''
    if key == 'ops':
        css += '''
        QWidget#cardOptions {background:#252c30;border-left:1px solid #566168;}
        QFrame#rail {background:#20262a;border-right:1px solid #424b50;}
        QFrame#missionHeader {background:#293136;border:0;border-bottom:1px solid #68767c;}
        QFrame#panel,QWidget#settings {background:#252c30;border:1px solid #424b50;}
        QFrame#missionHeader,QFrame#panel,QWidget#settings,QListWidget#navigation::item {border-radius:0;}
        QListWidget#navigation::item {padding:5px 7px;}
        QListWidget#navigation::item:selected {background:#364c57;border-left:3px solid #e7bd75;color:white;}
        QLabel#heading {font:600 22px "Segoe UI";letter-spacing:0;}
        QLabel#missionHeading {font:600 18px "Segoe UI";letter-spacing:0;}
        QLabel#kicker,QLabel#metricLabel {font-size:11px;color:#c7d3d9;letter-spacing:1px;}
        QPushButton,QPushButton#photoControl,QPushButton#missions {background:#343e44;border:1px solid #566168;color:#f0f3f4;border-radius:2px;padding:5px 9px;font-weight:500;}
        QPushButton:hover,QPushButton#photoControl:hover,QPushButton#missions:hover {background:#47565e;border-color:#8baab8;}
        QPushButton:pressed,QPushButton:checked {background:#25353e;border-color:#98bbcd;}
        QPushButton#primary {background:#a5cddd;color:#101c21;border:1px solid #bddcea;border-radius:2px;padding:6px 11px;}
        QPushButton#primary:hover {background:#cce9f5;}
        QPushButton:disabled,QPushButton#photoControl:disabled,QPushButton#primary:disabled {background:#293035;color:#939fa5;border-color:#40494e;}
        QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox {background:#181f23;border:1px solid #505b61;border-radius:2px;padding:5px;}
        QLineEdit:focus,QComboBox:focus,QPushButton:focus,QSpinBox:focus,QDoubleSpinBox:focus {border:1px solid #f0c47b;}
        QTabBar::tab {background:#292f33;border-bottom:2px solid #50595e;padding:7px 14px;}
        QTabBar::tab:selected {background:#34434b;color:#fff;border-bottom:2px solid #e7bd75;}
        QTableView,QTreeWidget,QTextEdit,QListView {background:#20272b;alternate-background-color:#262e33;gridline-color:#374146;selection-background-color:#355563;selection-color:white;}
        QHeaderView::section {background:#374147;color:#e2e9ec;border-right:1px solid #4d595e;padding:6px;}
        '''
    return css + skins.rules(key,t)


FONTS = ('', 'DM Sans', 'Inter', 'Rubik', 'Space Grotesk', 'Segoe UI')
SIZES = ('Compact', 'Standard', 'Large')
DEFAULT_FONT = 'Inter'
DEFAULT_SIZE = 'Compact'


def classic_controls(text_size):
    # Use the sidebar's type scale throughout the editor. Let primary actions,
    # headings and the two custom Open Mission buttons keep their own hierarchy.
    return """
    QLineEdit, QComboBox, QAbstractSpinBox, QCheckBox, QRadioButton,
    QTreeView, QTableView, QListView, QHeaderView::section, QTabBar::tab, QMenu,
    QPushButton, QFrame#rail QPushButton, QWidget#missionActions QPushButton,
    QWidget#slotActions QPushButton {font-size:SIZEpx;letter-spacing:0px;}
    QPushButton {
        color:#e5eff9; font-weight:500; padding:7px 12px; border-radius:5px;
        background:#213851; border:1px solid #30475d;
    }
    QPushButton#photoControl, QPushButton#mapUndo {
        background:#162739; color:#d0dfef; border:1px solid transparent;
    }
    QPushButton#mapSnap {background:#142c40; color:#96dbff; border:1px solid #36617d;}
    QPushButton:hover, QPushButton#photoControl:hover, QPushButton#mapUndo:hover,
    QPushButton#mapSnap:hover {
        color:white; background:#2a4c69; border-color:#5484a9;
    }
    QPushButton:checked {color:#b9ebff; background:#194262; border-color:#4483a7;}
    QPushButton:pressed, QPushButton#photoControl:pressed, QPushButton#mapUndo:pressed,
    QPushButton#mapSnap:pressed {
        background:#12283f; border-color:#395d77;
    }
    QPushButton#mapApply {
        color:#031a2a; background:#67c7f2; font-weight:700; border:1px solid transparent;
        border-radius:6px;
    }
    QPushButton#mapApply:hover {background:#9ce3ff;}
    QPushButton#mapApply:pressed {background:#45afe5;}
    QPushButton:disabled, QPushButton#photoControl:disabled, QPushButton#mapUndo:disabled,
    QPushButton#mapSnap:disabled, QPushButton#mapApply:disabled {
        background:#172636; color:#8da2b9; border-color:transparent;
    }
    QPushButton#primary {
        background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #8bdcff,stop:1 #4db7ef);
        border:1px solid #63c8fa; border-top-color:#b2eaff; border-bottom-color:#2178aa;
        border-radius:9px;
    }
    QPushButton#primary:hover {background:#9ce3ff;border-top-color:#dcf6ff;}
    QPushButton#primary:pressed {background:#45afe5;border-color:#2287bd;}
    QPushButton#primary:disabled {background:#223b52;border-color:#2e475e;color:#96abc0;}
    QPushButton:focus, QPushButton#photoControl:focus, QPushButton#mapUndo:focus,
    QPushButton#mapSnap:focus {
        border-color:#93dcff;
    }
    QPushButton#primary:focus, QPushButton#mapApply:focus {border-color:white;}
    QFrame#rail QPushButton {padding-top:6px; padding-bottom:6px;}
    QWidget#editorFooter > QPushButton {
        background:transparent; border:1px solid transparent; color:#c1d2e3;
        font-weight:500; padding:6px 8px;
    }
    QWidget#editorFooter > QPushButton#missions:!hover:!focus {color:#92d6f8;}
    QWidget#editorFooter > QPushButton:hover, QWidget#editorFooter > QPushButton:focus {
        background:#142940; color:white; text-decoration:underline;
    }
    QWidget#editorFooter > QPushButton:focus {border-color:#93dcff;}
    QWidget#editorFooter > QPushButton:pressed {background:#102337;}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTimeEdit {
        color:#dfedfb; border-radius:8px; selection-background-color:#245a7a;
        background:#102136; border:1px solid #304860; border-top-color:#273d54;
        border-bottom-color:#405970; padding:7px 10px;
    }
    QComboBox {padding-right:6px;}
    QComboBox::drop-down {width:26px; border:none;}
    QComboBox QAbstractItemView {
        background:#14283f; border:1px solid #446079; padding:3px; outline:none;
    }
    QComboBox QAbstractItemView::item {
        min-height:22px; padding:4px 9px; margin:1px; border-radius:5px;
    }
    QComboBox QAbstractItemView::item:selected {background:#244964; color:#c3eeff;}
    QSpinBox, QDoubleSpinBox, QTimeEdit {padding:5px 6px;}
    QSpinBox::up-button, QDoubleSpinBox::up-button {
        width:22px; background:#223c55; border-top-right-radius:7px;
    }
    QSpinBox::down-button, QDoubleSpinBox::down-button {
        width:22px; background:#1b334b; border-bottom-right-radius:7px;
    }
    QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
    QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {background:#315d7d;}
    QLineEdit:hover, QComboBox:hover, QAbstractSpinBox:hover {
        border-color:#557c99; background:#152c44;
    }
    QLineEdit:focus, QComboBox:focus, QComboBox:on, QAbstractSpinBox:focus {
        background:#132941; border-color:#65caff; color:white;
    }
    QComboBox:disabled, QLineEdit:disabled, QAbstractSpinBox:disabled {
        color:#859bb0; background:#102033; border-color:#26394c;
    }
    QAbstractSpinBox QLineEdit, QComboBox QLineEdit {
        background:transparent; padding:0; border:none;
    }
    QHeaderView::section {background:#1c324a; color:#bed3e7; padding:8px;}
    QTableWidget#missionFields::item {padding:4px 5px;}
    QTableWidget, QTreeWidget, QListWidget {color:#d8e6f5;}
    QTableWidget {alternate-background-color:#15263a;}
    QTableWidget QComboBox, QTableWidget QSpinBox, QTableWidget QDoubleSpinBox,
    QTableWidget QLineEdit {
        padding:4px 7px; border-radius:6px; border:1px solid transparent; background:transparent;
    }
    QTableWidget#aiStores {alternate-background-color:#101f33;}
    QTableWidget#aiStores QHeaderView::section {padding:7px 14px;}
    QTableWidget#aiStores QComboBox {
        margin:4px 8px 4px 4px; padding:3px 9px; background:#1a3148;
        border:1px solid #2a465f; border-radius:7px;
    }
    QTableWidget#aiStores QComboBox:hover {background:#213f5b; border-color:#5484a9;}
    QTableWidget#aiStores QComboBox:focus, QTableWidget#aiStores QComboBox:on {
        background:#152e45; border-color:#65caff;
    }
    QTableWidget QComboBox:hover, QTableWidget QSpinBox:hover, QTableWidget QDoubleSpinBox:hover,
    QTableWidget QLineEdit:hover {background:#1e3850; border-color:#355877;}
    QTableWidget QComboBox:focus, QTableWidget QComboBox:on, QTableWidget QSpinBox:focus,
    QTableWidget QDoubleSpinBox:focus, QTableWidget QLineEdit:focus {
        background:#152e45; border-color:#65caff;
    }
    QTableWidget QAbstractSpinBox QLineEdit, QTableWidget QComboBox QLineEdit {
        background:transparent; border:none; padding:0;
    }
    QTableWidget QSpinBox::up-button, QTableWidget QDoubleSpinBox::up-button,
    QTableWidget QSpinBox::down-button, QTableWidget QDoubleSpinBox::down-button {
        background:transparent; border:none; border-radius:4px;
    }
    QTableWidget QSpinBox::up-button:hover, QTableWidget QDoubleSpinBox::up-button:hover,
    QTableWidget QSpinBox::down-button:hover, QTableWidget QDoubleSpinBox::down-button:hover {
        background:#376084;
    }
    QTabBar::tab {padding:7px 13px;border-top-left-radius:6px;border-top-right-radius:6px;}
    QTabBar#workspaceTabs {
        background:transparent; border:none; border-bottom:1px solid #496984;
    }
    QTabBar#workspaceTabs::tab {
        margin:4px 3px 0 0; padding:7px 12px; background:#102237; color:#bbcee2;
        border:1px solid #2e4863; border-bottom-color:#496984;
        border-top-left-radius:6px; border-top-right-radius:6px;
    }
    QTabBar#workspaceTabs::tab:!selected:hover {
        background:#1d3952; color:white; border-color:#4c7291;
    }
    QTabBar#workspaceTabs::tab:selected {
        margin-top:0; padding-top:9px; padding-bottom:9px;
        background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #275879,stop:1 #192f46);
        border-color:#496984; border-bottom-color:#192f46;
        color:#ffffff; font-weight:600;
    }
    """.replace('SIZE', str(text_size))


def configured_style(source, key, settings=None, *, font=None, size=None):
    prefs = settings or QSettings('Through The Inferno', 'Mission Configurator')
    if font is None:
        font = prefs.value('appearance/font', DEFAULT_FONT, type=str)
    if size is None:
        size = prefs.value('appearance/size', DEFAULT_SIZE, type=str)
    css = stylesheet(source, key)
    if font in FONTS and font:
        css += f"""
        QWidget, QLabel, QLabel#heading, QLabel#missionHeading, QLabel#kicker,
        QLabel#heroTitle, QTabBar::tab, QHeaderView::section, QPushButton,
        QPushButton#primary, QListWidget#navigation {{
            font-family:"{font}","DM Sans","Segoe UI";letter-spacing:0px;
        }}
        """
    # Keep the toolbar and footer compact enough for 1280-wide windows.
    step = {'Compact':-1, 'Large':1}.get(size, 0)
    if step:
        base = (15 if key == 'original' else 14) + step
        css += f"""
        QWidget, QLineEdit, QComboBox, QAbstractSpinBox, QAbstractItemView,
        QCheckBox, QRadioButton {{font-size:{base}px;}}
        QListWidget#navigation, QLabel#muted, QLabel#credit {{font-size:{base-1}px;}}
        """
    if key == 'original':
        css += classic_controls(14+step)
    else:
        theme = THEMES[key]
        css += f"""
        QTabBar#workspaceTabs {{border-bottom:1px solid {mix(theme.panel, theme.accent, .35)};}}
        QTabBar#workspaceTabs::tab {{
            margin-right:3px; border-bottom-left-radius:0; border-bottom-right-radius:0;
        }}
        QTabBar#workspaceTabs::tab:!selected {{margin-top:3px;}}
        """
    return css


def refresh(window, key):
    t = THEMES[key]
    window.theme_key = key
    window.deck.tint = None if key == 'original' else t.base
    window.deck.set_wallpaper(key)
    home = window.welcome
    classic = key == 'original'
    for table in window.stack.findChildren(QTableWidget):
        if table.alternatingRowColors():
            table.setShowGrid(not classic)
    window.open_button.set_classic(classic)
    home.open_miz.set_classic(classic)
    home.bottom.setSpacing(19 if classic else -1)
    home.community_bar.layout().setSpacing(9 if classic else -1)
    if classic:
        extra = """
        #welcome QPushButton {font-weight:500;}
        #welcome QPushButton#missions {background:transparent;border-color:transparent;color:#bce4ff;padding:6px 8px;}
        #welcome QPushButton#missions:hover,#welcome QPushButton#missions:focus {background:#205578;border-color:#89d9ff;}
        """
    else:
        extra = f"""
        #welcome QPushButton#openMiz {{background:{gradient(t.accent,t.secondary)};border-radius:{t.radius}px;font-family:"{t.font}","Inter";}}
        #welcome QPushButton#openMiz:hover {{background:white;}}
        #welcome QPushButton#missions {{background:{t.panel};color:white;border-color:{t.accent};}}
        #welcome QPushButton#missions:hover {{background:{mix(t.panel,t.accent,.25)};}}
        """
    home.setStyleSheet(home.original_style + extra)
    home.fit_footer()
    caption = {'slack':'# tti-sp-ops','lomac':'Through The INFERNO','cm':'TTI Configurator'}
    home.caption.setText(caption.get(key,'TTI MISSION CONFIGURATOR'))
    home.caption.setVisible(key in caption)
    window.workspace_title.setText('WORKSPACE' + ('    '+t.mark if t.mark else ''))
    skins.layout(window,key,t)
    # Keep the pending workspace prompt below the same caption as the editor.
    top = window.main_layout.contentsMargins().top()
    home.layout().setContentsMargins(32, top, 30 if classic else 32, 27 if classic else 30)
    nav = window.nav.view
    normal = t.base if t.paper else mix(t.accent,'#ffffff',.5)
    selected = t.base if key in ('arma','msfs','fort','arc','pip','f18','cs','term','slack') else t.accent
    if not classic:
        decorate_navigation(nav, window.nav.order, normal, selected)
    else:
        decorate_navigation(nav, window.nav.order)
    nav.ensurePolished()
    window.rail.setFixedWidth(max(246,nav.sizeHintForColumn(0)+nav.verticalScrollBar().sizeHint().width()+34))


class Tile(QPushButton):
    """Draw a compact preview using the theme's own type, geometry and colours."""
    def __init__(self, key):
        self.theme = THEMES[key]
        self.preview = None
        if key in skins.FACES:
            self.preview = skins.masthead(key,self.theme)
        super().__init__(self.theme.name)
        self.setCheckable(True)
        self.setAutoDefault(False)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(203,76)

    def paintEvent(self, event):
        t = self.theme
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        stroke = t.accent if self.isChecked() else '#ffffff' if self.hasFocus() or self.underMouse() else '#566479'
        p.setPen(QPen(QColor(stroke), 3 if self.isChecked() else 1))
        p.setBrush(QColor(t.base))
        p.drawRoundedRect(self.rect().adjusted(2,2,-2,-2),8,8)
        p.setPen(Qt.NoPen)
        font = QFont('Inter')
        font.setBold(True)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.preview is not None:
            p.setBrush(QColor(t.paper or t.panel))
            p.drawRoundedRect(10,8,152,40,4,4)
            width = round(self.preview.width()*40/self.preview.height())
            p.drawPixmap(10+(152-width)//2,8,width,40,self.preview)
        else:
            p.setBrush(QColor(t.paper or t.panel))
            p.drawRoundedRect(11,10,48,36,3,3)
            for i in range(3):
                p.fillRect(16,16+i*10,34-i*5,3,QColor(t.base if t.paper else t.accent if not i else '#b3c2d1'))
            g = QLinearGradient(67,0,161,0)
            g.setColorAt(0,QColor(t.accent))
            g.setColorAt(1,QColor(t.secondary))
            p.setBrush(g)
            p.drawRoundedRect(67,12,94,14,min(t.radius,7),min(t.radius,7))
            p.setPen(QColor(t.secondary))
            font.setPixelSize(11)
            p.setFont(font)
            p.drawText(67,42,'TTI    /    MIZ')
        if self.isChecked():
            p.setPen(QPen(QColor(t.accent),3))
            p.drawLine(173,21,178,26)
            p.drawLine(178,26,189,14)
        font.setFamily('Inter')
        font.setPixelSize(13)
        p.setFont(font)
        p.setPen(Qt.white)
        p.drawText(12,65,t.name)
        p.end()


class Gallery(QDialog):
    def __init__(self, window, source):
        super().__init__(window)
        self.setWindowTitle('App Settings')
        self.source = source
        self.window = window
        self.before = window.theme_key
        self.prefs = window.deck.settings
        self.original_css = QApplication.instance().styleSheet()
        self.original_size = window.size()
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 14, 18, 14)
        root.setSpacing(12)
        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)
        general = QScrollArea()
        general.setWidgetResizable(True)
        general.setFrameShape(QFrame.NoFrame)
        self.tabs.addTab(general, 'General')
        general.setWidget(self.general_panel())
        gallery = QWidget()
        self.tabs.addTab(gallery, 'Themes')
        layout = QVBoxLayout(gallery)
        layout.setContentsMargins(4, 12, 4, 0)
        layout.addWidget(QLabel('Select a theme to preview it on the welcome screen or your open mission.', objectName='muted'))
        self.font_choice.currentIndexChanged.connect(self.preview_text)
        self.size_choice.currentIndexChanged.connect(self.preview_text)
        self.changes = {}
        options = QHBoxLayout()
        layout.addLayout(options)
        self.sections = Choice()
        self.sections.addItem('All Themes')
        self.sections.setAccessibleName('Theme category')
        options.addWidget(self.sections,1)
        self.photo_button = QPushButton('Choose Screenshot…')
        self.photo_button.setToolTip('Use a local JPG, PNG or WebP file for the selected theme.')
        self.photo_button.clicked.connect(self.choose_photo)
        self.reset_photo = QPushButton('Reset Image')
        self.reset_photo.clicked.connect(lambda:self.set_photo(''))
        options.addWidget(self.photo_button)
        options.addWidget(self.reset_photo)
        scroll = self.scroll = QScrollArea()
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll,1)
        body = QWidget()
        grid = QGridLayout(body)
        grid.setContentsMargins(0,6,4,6)
        grid.setSpacing(6)
        scroll.setWidget(body)
        self.group = QButtonGroup(self)
        self.tiles = {}
        columns = 4 if window.screen().availableGeometry().width() >= 1120 else 3
        row = 0
        groups = list(GROUPS)
        if self.before == 'gun':
            groups.append(('LEGACY', ('gun',)))
        self.categories = []
        grid.setAlignment(Qt.AlignTop)
        for title, keys in groups:
            heading = QLabel(title,objectName='kicker')
            self.categories.append((heading,keys))
            self.sections.addItem(title.title())
            grid.addWidget(heading,row,0,1,columns)
            row += 1
            for i,key in enumerate(keys):
                tile = self.tiles[key] = Tile(key)
                self.group.addButton(tile)
                grid.addWidget(tile,row+i//columns,i%columns)
                tile.clicked.connect(lambda checked,k=key:self.preview(k))
            row += (len(keys)+columns-1)//columns
        self.sections.currentIndexChanged.connect(self.filter_group)
        self.tiles[self.before].setChecked(True)
        self.font_choice.setFocus()
        self.tabs.currentChanged.connect(self.reveal_theme)
        footer = QHBoxLayout()
        root.addLayout(footer)
        self.current = QLabel('Theme  •  '+THEMES[self.before].name)
        footer.addWidget(self.current,1)
        credits = QPushButton('Map Credits')
        credits.setAutoDefault(False)
        credits.clicked.connect(self.art_credits)
        footer.addWidget(credits)
        self.tabs.currentChanged.connect(lambda tab: credits.setText('Art Credits' if tab == 1 else 'Map Credits'))
        for name,action in [('Cancel',self.reject),('Save Settings',self.accept)]:
            button = QPushButton(name)
            button.clicked.connect(action)
            footer.addWidget(button)
        button.setObjectName('primary')
        button.setDefault(True)
        self.resize(710+209*(columns-3),min(700,window.screen().availableGeometry().height()-70))

    def reveal_theme(self, tab):
        if tab == 1 and self.sections.currentIndex() == 0:
            self.scroll.ensureWidgetVisible(self.tiles[self.window.theme_key])

    def general_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(12, 16, 12, 8)
        layout.setSpacing(12)
        note = QLabel('These preferences stay on this computer. They do not change your mission or exported files.', objectName='muted')
        note.setWordWrap(True)
        layout.addWidget(note)

        def section(title):
            frame = QFrame(objectName='panel')
            layout.addWidget(frame)
            form = QFormLayout(frame)
            form.setContentsMargins(16, 12, 16, 14)
            form.setVerticalSpacing(8)
            form.setHorizontalSpacing(24)
            form.addRow(QLabel(title, objectName='kicker'))
            return form

        def choice(form, title, items, value, default):
            box = Choice()
            box.setAccessibleName(title)
            for caption, data in items:
                box.addItem(caption, data)
            index = box.findData(value)
            box.setCurrentIndex(index if index >= 0 else box.findData(default))
            form.addRow(title, box)
            return box

        form = section('TEXT')
        self.font_choice = choice(form, 'Interface Font', [(name or 'Theme Default', name) for name in FONTS],
                                  self.prefs.value('appearance/font', DEFAULT_FONT, type=str), DEFAULT_FONT)
        self.size_choice = choice(form, 'Text Size', [(s,s) for s in SIZES],
                                  self.prefs.value('appearance/size', DEFAULT_SIZE, type=str), DEFAULT_SIZE)
        sample = QLabel('Gudauta    •    F/A-18C    •    16–60 NM    •    251.000 MHz')
        sample.setWordWrap(True)
        form.addRow('Preview', sample)

        form = section('BACKGROUNDS')
        self.map_background = choice(form, 'Map Background',
                                     [('Strong Relief','relief'),('Flat','flat')],
                                     relief.preference(self.prefs),relief.DEFAULT)
        self.map_background.setToolTip('Offline terrain for planning maps. Mission coordinates and distances are unchanged.')
        self.background = choice(form, 'Photos', [('Rotate photos','Rotate'),('Keep current photo','Paused'),
                                                ('Hide photos','Off')], self.window.deck.mode, 'Rotate')
        self.interval = choice(form, 'Change Every', [(f'{s} seconds' if s < 60 else
                               ('1 minute' if s == 60 else '2 minutes'),s) for s in (15,30,45,60,120)],
                               self.window.deck.timer.interval()//1000, 45)
        self.background.currentIndexChanged.connect(self.sync_interval)
        self.background_note = QLabel('This theme uses a fixed image. Select a rotating theme or reset your screenshot to change the interval.', objectName='muted')
        self.background_note.setWordWrap(True)
        form.addRow(self.background_note)
        self.sync_interval()
        form = section('STARTUP')
        self.intro = QCheckBox('Play the intro video at startup')
        self.intro.setChecked(self.prefs.value('startup/intro', True, type=bool))
        self.auto = QCheckBox('Check for Configurator updates at startup')
        self.auto.setChecked(self.prefs.value(AUTO, True, type=bool))
        form.addRow(self.intro)
        form.addRow(self.auto)
        self.auto_missions = QCheckBox('Check for TTI mission updates at startup')
        self.auto_missions.setToolTip('Compare missions as you open them with the public release. Saved Games is scanned only on request.')
        self.auto_missions.setChecked(self.window.header_updates.automatic())
        form.addRow(self.auto_missions)
        form = section('DCS WORLD')
        self.dcs_path = QLabel()
        self.dcs_path.setTextFormat(Qt.PlainText)
        self.dcs_path.setWordWrap(True)
        self.dcs_path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        form.addRow('Installation', self.dcs_path)
        controls = QHBoxLayout()
        controls.setSpacing(8)
        browse = QPushButton('Choose DCS Folder…')
        self.access_button = QPushButton('DCS File Access…')
        self.access_button.setToolTip('Review the installation change and backup options. This is separate from Save Settings.')
        self.clear_dcs = QPushButton('Forget Path')
        for button in (browse, self.access_button, self.clear_dcs):
            button.setAutoDefault(False)
            controls.addWidget(button)
        controls.addStretch()
        form.addRow('', controls)
        browse.clicked.connect(self.choose_dcs)
        self.access_button.clicked.connect(self.dcs_access)
        self.clear_dcs.clicked.connect(lambda: self.set_dcs_folder(''))
        self.set_dcs_folder(self.prefs.value(dcs.FOLDER, '', type=str))
        bottom = QHBoxLayout()
        bottom.addWidget(QLabel(f'TTI Mission Configurator   •   v{VERSION}', objectName='muted'), 1)
        reset = QPushButton('Restore General Defaults', objectName='photoControl')
        reset.setAutoDefault(False)
        reset.clicked.connect(self.reset_general)
        bottom.addWidget(reset)
        layout.addLayout(bottom)
        layout.addStretch()
        return panel

    def set_dcs_folder(self, folder):
        self.dcs_folder = folder
        self.dcs_path.setText(folder or 'Choose a folder here or the first time you select Launch DCS.')
        self.clear_dcs.setEnabled(bool(folder))

    def choose_dcs(self):
        folder = dcs.choose(self, self.dcs_folder)
        if folder:
            self.set_dcs_folder(folder)

    def dcs_access(self):
        from tti.dcs_access import open_access
        if not self.dcs_folder:
            self.choose_dcs()
        if self.dcs_folder:
            open_access(self,self.dcs_folder)

    def reset_general(self):
        self.set_dcs_folder('')
        self.font_choice.setCurrentText(DEFAULT_FONT)
        self.size_choice.setCurrentText(DEFAULT_SIZE)
        self.map_background.setCurrentIndex(self.map_background.findData(relief.DEFAULT))
        self.background.setCurrentIndex(0)
        self.interval.setCurrentIndex(self.interval.findData(45))
        self.intro.setChecked(True)
        self.auto.setChecked(True)
        self.auto_missions.setChecked(True)

    def sync_interval(self):
        fixed = not self.window.deck.wallpaper.isNull()
        self.interval.setEnabled(self.background.currentData() == 'Rotate' and not fixed)
        self.background_note.setVisible(fixed and self.background.currentData() == 'Rotate')

    def preview_text(self):
        self.apply_style(self.window.theme_key)

    def apply_style(self, key):
        css = configured_style(self.source, key, self.prefs, font=self.font_choice.currentData(),
                               size=self.size_choice.currentData())
        QApplication.instance().setStyleSheet(css)
        refresh(self.window,key)
        if key in self.changes:
            self.window.deck.set_wallpaper(key,self.changes[key])
        self.sync_interval()

    def filter_group(self,index):
        for i,(heading,keys) in enumerate(self.categories,1):
            visible = index in (0,i)
            heading.setVisible(visible)
            for key in keys:
                self.tiles[key].setVisible(visible)
        self.scroll.verticalScrollBar().setValue(0)

    def choose_photo(self):
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        file, _ = QFileDialog.getOpenFileName(self,'Screenshot for '+self.current.text(),'',
                                             'Images (*.jpg *.jpeg *.png *.webp)')
        if file:
            if skins.instruments.read_photo(file).isNull():
                QMessageBox.warning(self,'Image unavailable','Select a readable JPG, PNG or WebP up to 64 megapixels.')
                return
            self.set_photo(file)

    def set_photo(self,path):
        key = self.window.theme_key
        self.changes[key] = path
        self.window.deck.set_wallpaper(key,path)
        self.window.welcome.update()
        self.sync_interval()

    def art_credits(self):
        from PySide6.QtWidgets import QPlainTextEdit
        dialog = QDialog(self)
        maps = self.tabs.currentIndex() == 0
        dialog.setWindowTitle('Map Data Credits' if maps else 'Theme Artwork and Licenses')
        layout = QVBoxLayout(dialog)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        source = (relief.DIRECTORY if maps else ROOT/'assets'/'themes')/'CREDITS.txt'
        try:
            text.setPlainText(source.read_text(encoding='utf-8-sig'))
        except OSError:
            text.setPlainText('The credits file is missing or unreadable.')
        layout.addWidget(text)
        close = QPushButton('Close')
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.resize(620,500)
        dialog.exec()
        dialog.deleteLater()

    def preview(self,key):
        if self.window.theme_key != key:
            self.apply_style(key)
            self.current.setText('Theme  •  '+THEMES[key].name)

    def done(self,result):
        if result == QDialog.Accepted:
            prefs = self.window.deck.settings
            prefs.setValue(KEY,self.window.theme_key)
            prefs.setValue('appearance/font', self.font_choice.currentData())
            prefs.setValue('appearance/size', self.size_choice.currentData())
            prefs.setValue('appearance/interval', self.interval.currentData())
            prefs.setValue(relief.KEY, self.map_background.currentData())
            self.window.apply_map_background()
            prefs.setValue('startup/intro', self.intro.isChecked())
            prefs.setValue(AUTO, self.auto.isChecked())
            from tti.header_updates import AUTO_MISSIONS
            self.prefs.setValue(AUTO_MISSIONS, self.auto_missions.isChecked())
            self.window.menu_bar.sync_auto_updates()
            if self.dcs_folder:
                prefs.setValue(dcs.FOLDER, self.dcs_folder)
            else:
                prefs.remove(dcs.FOLDER)
            deck = self.window.deck
            deck.timer.setInterval(1000*self.interval.currentData())
            if deck.mode != self.background.currentData():
                deck.set_mode(self.background.currentData())
            if not self.intro.isChecked() and self.window.welcome.isVisible():
                self.window.welcome.release()
                self.window.welcome.show_photos()
            for key,path in self.changes.items():
                setting = 'appearance/backgrounds/'+key
                if path:
                    prefs.setValue(setting,path)
                else:
                    prefs.remove(setting)
        else:
            self.changes.clear()
            app = QApplication.instance()
            if app.styleSheet() != self.original_css or self.window.theme_key != self.before:
                app.setStyleSheet(self.original_css)
                refresh(self.window,self.before)
                self.window.resize(self.original_size)
            else:
                self.window.deck.set_wallpaper(self.before)
        super().done(result)
