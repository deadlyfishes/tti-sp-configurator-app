"""Local visual preferences. No mission state or exported assets are involved."""
from dataclasses import dataclass
import re

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QLinearGradient
from PySide6.QtWidgets import (QApplication, QButtonGroup, QDialog, QFrame, QGridLayout,
                               QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from tti.appearance import decorate_navigation
from tti.core import ROOT
from tti import skins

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
    'original': Theme('Original', '#091321', '#192f48', '#65caff', '#ffad24'),
    'dark': Theme('Dark', '#070709', '#232429', '#d5d9e1', '#a1b5cc'),
    'bright': Theme('Bright', '#14263e', '#284767', '#72cbff', '#ffc458', paper='#f3f8ff'),
    'red': Theme('Red', '#190c11', '#43212b', '#ff8282', '#ffc399'),
    'green': Theme('Green', '#061913', '#164134', '#6de6ac', '#caf691'),
    'blue': Theme('Blue', '#060f2b', '#143773', '#7aaaff', '#66ecff'),
    'yellow': Theme('Yellow', '#191709', '#3a341c', '#ffdb40', '#ffa442'),
    'brown': Theme('Brown', '#1c110b', '#483126', '#edb078', '#ffe3ac'),
    'pink': Theme('Pink', '#210f20', '#492342', '#ff91c9', '#ecc1ff'),
    'dcs': Theme('DCS Launcher', '#0e1218', '#30363f', '#f7b234', '#ffda85', 'Bahnschrift', 2, 'DCS   /   OPS'),
    'steam': Theme('Steam', '#171a21', '#203e57', '#66c0f4', '#b5e25c', 'Segoe UI', 3, 'LIBRARY'),
    'msfs': Theme('MSFS 2024', '#05263f', '#105278', '#41e4ff', '#faffff', 'Segoe UI', 1, 'FLIGHT   /   24', '#e6f7ff'),
    'bms': Theme('Falcon BMS', '#090f0a', '#253520', '#94ed6f', '#f7c771', 'Consolas', 0, '[ DED  01 ]'),
    'janes': Theme("Jane’s Fighters Anthology", '#17181c', '#404552', '#ffca55', '#94e9e4', 'Tahoma', 0, 'FIGHTERS  /  97'),
    'arma': Theme('Arma 3', '#141611', '#35392e', '#c3ce7c', '#f0e9bf', 'Bahnschrift', 0, '///   NATO'),
    'lomac': Theme('Lock On · LOMAC', '#091424', '#294669', '#99d8ff', '#ffac4c', 'Verdana', 1, 'LOCK  ON'),
    'candy': Theme('Kawaii · Sugar Paws', '#3c213d', '#643a60', '#ff9ac9', '#89f4e1', 'Segoe UI', 16, 'SUGAR PAWS', '#fff0f8'),
    'anime': Theme('Kawaii · Anime', '#1b103c', '#412776', '#dda1ff', '#5cf3fa', 'Segoe UI', 12, 'HOSHI'),
    'blizzard': Theme('Blizzard Launcher', '#101521', '#202d48', '#38acff', '#86e4ff', 'Segoe UI', 8, 'BATTLE   /   NET'),
    'ru': Theme('Russian Fighter', '#082529', '#165457', '#8af7d3', '#ffab70', 'Bahnschrift', 2, 'БОРТ  27'),
}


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
        return source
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
    if key in ('steam','anime','candy','msfs'):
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
    return css + skins.rules(key,t)


def refresh(window, key):
    t = THEMES[key]
    window.theme_key = key
    if not hasattr(window, 'original_badge'):
        window.original_badge = window.badge.pixmap()
        window.badge.setAlignment(Qt.AlignCenter)
    if key in _PILOTS:
        window.badge.setPixmap(badge(key))
    elif not window.original_badge.isNull():
        window.badge.setPixmap(window.original_badge)
    window.deck.tint = None if key == 'original' else t.base
    window.deck.update()
    home = window.welcome
    extra = ''
    if key != 'original':
        extra = f"""
        #welcome QPushButton#openMiz {{background:{gradient(t.accent,t.secondary)};border-radius:{t.radius}px;font-family:"{t.font}","Inter";}}
        #welcome QPushButton#openMiz:hover {{background:white;}}
        #welcome QPushButton#missions {{background:{t.panel};color:white;border-color:{t.accent};}}
        #welcome QPushButton#missions:hover {{background:{mix(t.panel,t.accent,.25)};}}
        """
    home.setStyleSheet(home.original_style + extra)
    home.version.setStyleSheet(f'color:{t.accent if extra else "#ffbd59"};font-size:12px;')
    home.caption.setText('MISSION CONFIGURATOR' + ('    /    '+t.mark if t.mark else ''))
    window.workspace_title.setText('WORKSPACE' + ('    '+t.mark if t.mark else ''))
    skins.layout(window,key,t)
    nav = window.nav.view
    normal = t.base if t.paper else mix(t.accent,'#ffffff',.5)
    selected = t.base if key in ('arma','bms','msfs','candy') else t.accent
    if extra:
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
            self.preview = badge(key) if key in _PILOTS else skins.masthead(key,self.theme)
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
        self.setWindowTitle('Configurator themes')
        self.source = source
        self.window = window
        self.before = window.theme_key
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        layout.addWidget(QLabel('Choose a theme',objectName='heading'))
        layout.addWidget(QLabel('Preview a style, then apply it to this computer.',objectName='muted'))
        scroll = QScrollArea()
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
        row = 0
        entries = list(THEMES)
        for title, keys in [('ORIGINAL',entries[:9]),('SIMULATORS & LAUNCHERS',entries[9:16]+['blizzard']),('SPECIAL EDITIONS',['candy','anime','ru'])]:
            grid.addWidget(QLabel(title,objectName='kicker'),row,0,1,3)
            row += 1
            for i,key in enumerate(keys):
                tile = self.tiles[key] = Tile(key)
                self.group.addButton(tile)
                grid.addWidget(tile,row+i//3,i%3)
                tile.clicked.connect(lambda checked,k=key:self.preview(k))
            row += (len(keys)+2)//3
        self.tiles[self.before].setChecked(True)
        self.tiles[self.before].setFocus()
        footer = QHBoxLayout()
        layout.addLayout(footer)
        self.current = QLabel(THEMES[self.before].name)
        footer.addWidget(self.current,1)
        for name,action in [('Cancel',self.reject),('Apply theme',self.accept)]:
            button = QPushButton(name)
            button.clicked.connect(action)
            footer.addWidget(button)
        button.setObjectName('primary')
        button.setDefault(True)
        self.resize(690,min(840,window.screen().availableGeometry().height()-90))

    def preview(self,key):
        if self.window.theme_key != key:
            QApplication.instance().setStyleSheet(stylesheet(self.source,key))
            refresh(self.window,key)
            self.current.setText(THEMES[key].name)

    def done(self,result):
        if result == QDialog.Accepted:
            self.window.deck.settings.setValue(KEY,self.window.theme_key)
        else:
            self.preview(self.before)
        super().done(result)


# Original miniature pilot badges for the two illustrated styles.
_PILOTS = {
    'candy': """
    <path fill="#fff" stroke="#613451" stroke-width="3" d="M41 48 Q32 35 38 8 Q40 1 58 16 Q72 12 87 16 Q104 1 107 8 Q113 34 105 48 Q100 64 73 64 Q46 64 41 48Z"/>
    <path fill="#ff9bba" d="M42 13 L53 20 L43 24Z M103 13 L94 20 L103 24Z"/>
    <path fill="#94eadf" stroke="#613451" stroke-width="2" d="M37 30 Q72 18 108 30 L108 37 Q73 29 37 37Z"/>
    <g fill="#ffa7cb" stroke="#613451" stroke-width="2">
    <rect x="31" y="31" width="12" height="20" rx="5"/><rect x="103" y="31" width="12" height="20" rx="5"/></g>
    <path fill="#ff669f" stroke="#613451" stroke-width="1.6" d="M84 21 Q69 8 73 28 L85 25 Q101 37 97 16Z"/>
    <circle cx="85" cy="23" r="4" fill="#ffd761"/>
    <g fill="#41203c"><ellipse cx="58" cy="42" rx="3" ry="4"/><ellipse cx="87" cy="42" rx="3" ry="4"/></g>
    <path fill="none" stroke="#613451" stroke-width="2" d="M66 47q4 6 7 0q4 6 7 0 M108 46 Q106 58 89 55"/>
    <rect x="83" y="52" width="10" height="6" rx="3" fill="#623453"/>
    <path fill="#ff709f" d="M18 35 C-4 18 18 14 18 22 C24 12 38 21 18 35 M127 53 C110 42 127 37 127 44 C134 36 145 43 127 53"/>
    """,
    'anime': """
    <path fill="#61f3f7" d="M51 18 Q15 0 22 38 L12 62 Q39 54 45 35 M95 18 Q131 0 124 38 L134 62 Q107 54 101 35"/>
    <path fill="#ffd9cb" stroke="#281234" stroke-width="3" d="M42 38 Q40 4 73 6 Q106 6 104 38 Q103 64 73 65 Q43 64 42 38Z"/>
    <path fill="#d19cff" stroke="#281234" stroke-width="2" d="M40 43 Q24 2 72 2 Q115 1 106 46 L93 30 L93 37 L80 20 L72 35 L68 24 L50 37 L53 28Z"/>
    <g fill="#271640"><ellipse cx="58" cy="44" rx="6" ry="9"/><ellipse cx="88" cy="44" rx="6" ry="9"/></g>
    <path stroke="#30bbf4" stroke-width="4" d="M54 48h8 M84 48h8"/>
    <g fill="white"><circle cx="56" cy="41" r="3"/><circle cx="86" cy="41" r="3"/></g>
    <path fill="#fc66ab" d="M68 53h10q-5 11-10 0"/>
    <path fill="#ffe566" d="M91 9l3 7h8l-6 5 2 8-7-4-7 4 2-8-6-5h8Z"/>
    <path fill="#ff85cd" d="M34 30h10v21H34z M102 30h10v21h-10Z"/>
    """,
}


def badge(key):
    from PySide6.QtGui import QPixmap
    image = QPixmap()
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 146 70" width="292" height="140">'
           + _PILOTS[key] + '<path fill="#ffba39" d="M15 37l3 9 8 3-8 3-3 9-3-9-8-3 8-3Z '
           'M131 5l3 9 8 3-8 3-3 9-3-9-8-3 8-3Z"/></svg>')
    image.loadFromData(svg.encode(),'SVG')
    image.setDevicePixelRatio(2)
    return image
