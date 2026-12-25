"""Layout and typography for named desktop skins."""
from PySide6.QtCore import Qt
from tti.core import ROOT
from tti import instruments
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QBoxLayout, QLabel, QFrame

# Display face, heading size, UI face, sidebar section title.
FACES = {
    **instruments.FACES,
    'dcs': ('Bahnschrift', 27, 'Segoe UI', 'MISSION PLANNING'),
    'steam': ('Segoe UI Light', 28, 'Segoe UI', 'LIBRARY'),
    'msfs': ('Arial Narrow', 30, 'Segoe UI', 'FLIGHT PLANNING'),
    'bms': ('Bahnschrift', 22, 'Tahoma', 'MISSION SCHEDULE'),
    'cm': ('Segoe UI Light', 27, 'Segoe UI', 'CONTENT'),
    'wt': ('Arial Narrow', 26, 'Tahoma', 'HANGAR'),
    'fort': ('Impact', 29, 'Segoe UI', 'LOBBY'),
    'arc': ('Bahnschrift', 26, 'Segoe UI', 'EXPEDITION'),
    'sky': ('Georgia', 24, 'Segoe UI', 'JOURNAL'),
    'lol': ('Georgia', 23, 'Segoe UI', 'COLLECTION'),
    'ow': ('Arial Narrow', 31, 'Segoe UI', 'HERO SELECT'),
    'janes': ('Georgia', 23, 'Tahoma', 'MISSION BUILDER'),
    'arma': ('Arial Narrow', 29, 'Arial Narrow', 'OPERATIONS'),
    'lomac': ('Agency FB', 30, 'Verdana', 'MISSION EDITOR'),
    'candy': ('Comic Sans MS', 24, 'Trebuchet MS', 'Sugar Paws'),
    'anime': ('Century Gothic', 24, 'Trebuchet MS', 'HOSHI   /   FLIGHT CLUB'),
    'blizzard': ('Segoe UI Black', 24, 'Segoe UI', 'FAVORITES'),
    'edge': ('Impact', 27, 'Segoe UI', 'BLACKOUT   /   OPS'),
    'gun': ('Bahnschrift', 25, 'Consolas', 'ARMORY   /   INDEX'),
    'ru': ('Impact', 26, 'Bahnschrift', 'РЕЖИМ   /   WORKSPACE'),
}


def rules(key, t):
    if key not in FACES:
        return ''
    face, size, body, _ = FACES[key]
    a, s, b, p = t.accent, t.secondary, t.base, t.panel
    narrow = key in ('arma','lomac','msfs')
    css = f"""
    QWidget,QPushButton,QTabBar::tab,QHeaderView::section,QMenu,QListWidget#navigation {{
        font-family:"{body}","Segoe UI","Inter";}}
    QLabel#heading,QLabel#missionHeading,QLabel#kicker,QPushButton#primary {{
        font-family:"{face}","{body}","Inter";letter-spacing:0.4px;}}
    QLabel#heading {{font-size:{size}px;}}
    QLabel#missionHeading {{font-size:{21 if narrow else 18}px;}}
    QListWidget#navigation {{font-size:{15 if narrow else 13}px;}}
    QPushButton {{padding:7px 10px;}}
    QPushButton#primary {{font-size:{16 if narrow else 14}px;}}
    """
    if key in instruments.FACES:
        return css + instruments.rules(key,t)
    if key in ('cm','wt','fort','arc','sky','lol','ow','bms'):
        from tti.interface_styles import style
        return css + style(key,t)
    if key == 'dcs':
        css += f"""
        QFrame#rail {{background:#15181d;border-right:1px solid #52555a;}}
        QFrame#missionHeader {{background:rgba(12,15,19,232);border:none;border-bottom:2px solid {a};}}
        QFrame#panel {{background:rgba(26,29,34,224);border:none;border-left:2px solid #626971;}}
        QListWidget#navigation::item {{padding:7px 10px;border-bottom:1px solid #323841;}}
        QListWidget#navigation::item:selected {{background:#363b43;color:{a};border-left:4px solid {a};}}
        QTabBar::tab {{background:transparent;letter-spacing:1px;font-weight:700;}}
        QTabBar::tab:selected {{background:#15181d;color:{a};}}
        """
    elif key == 'steam':
        css += f"""
        QFrame#rail {{background:#171a21;border:none;}}
        QFrame#missionHeader {{background:#1b2838;border:none;}}
        QFrame#panel {{background:rgba(19,29,40,225);border:none;}}
        QFrame#panel QLabel#heading {{color:{a};font-weight:400;}}
        QListWidget#navigation::item {{padding:4px 6px;border:none;}}
        QListWidget#navigation::item:selected {{background:#3b5874;color:white;}}
        QPushButton#primary {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #659923,stop:1 #54811b);color:white;border:none;padding:9px 19px;}}
        QPushButton#primary:hover {{background:#426d13;}}
        QTabBar::tab {{background:#172433;color:#b4c4d4;border:none;}}
        QTabBar::tab:selected {{background:#375575;color:white;}}
        """
    elif key == 'msfs':
        css += f"""
        QFrame#missionHeader {{border:none;background:rgba(0,38,67,215);border-left:8px solid {a};}}
        QFrame#panel {{border:none;background:rgba(0,55,87,216);border-top:3px solid {a};}}
        QListWidget#navigation::item {{padding:7px 6px;border-bottom:1px solid #c5dfe9;}}
        QTabBar::tab {{padding:9px 24px;font-weight:700;}}
        QPushButton#primary {{padding:8px 19px;border:none;background:{a};}}
        """
    elif key == 'janes':
        css += f"""
        QFrame#rail {{background:#30323b;border:3px ridge #788596;}}
        QFrame#panel,QFrame#missionHeader {{background:#25282e;border:3px ridge #707985;}}
        QLabel#heading,QLabel#missionHeading {{color:{a};font-style:italic;}}
        QListWidget#navigation::item {{background:#3b414a;border:2px outset #707985;padding:4px 6px;}}
        QListWidget#navigation::item:selected {{background:#141820;color:{s};border:2px inset #8996a4;}}
        QTabBar::tab:selected {{color:{a};border-style:inset;}}
        """
    elif key == 'arma':
        css += f"""
        QFrame#rail {{background:#20221e;border:none;}}
        QFrame#panel {{background:rgba(13,15,11,213);border:none;}}
        QFrame#missionHeader {{background:rgba(57,62,42,239);border:none;border-top:5px solid #a2ac6a;}}
        QListWidget#navigation::item {{padding:3px 7px;border:none;}}
        QPushButton,QTabBar::tab {{background:rgba(0,0,0,161);border:none;font-size:15px;font-weight:700;padding:5px 11px;}}
        QLabel#kicker {{background:#656e42;color:white;padding:3px;}}
        """
    elif key == 'lomac':
        css += f"""
        QFrame#panel,QFrame#missionHeader {{background:rgba(14,33,59,218);border:2px groove #617d98;}}
        QLabel#heading {{color:{s};letter-spacing:1px;}}
        QListWidget#navigation::item {{padding:5px;border-bottom:1px solid #425e79;}}
        QListWidget#navigation::item:selected {{background:#132433;color:{s};border-left:5px solid {s};}}
        QTabBar::tab:selected {{border-bottom:3px solid {s};}}
        """
    elif key == 'blizzard':
        css += f"""
        QFrame#rail {{background:#151a24;border:none;}}
        QFrame#missionHeader,QFrame#panel {{background:rgba(23,29,42,238);border:none;}}
        QListWidget#navigation::item {{padding:7px 8px;border-radius:6px;}}
        QListWidget#navigation::item:selected {{background:#303d54;border:none;color:white;}}
        QPushButton#primary {{background:#006fca;color:white;padding:10px 18px;border:1px solid #1394ff;}}
        QPushButton#primary:hover {{background:#005fa9;}}
        QTabBar::tab {{background:transparent;font-weight:700;color:#c9d4e8;}}
        """
    elif key == 'ru':
        css += f"""
        QFrame#rail {{background:#090909;border:3px outset #7c2025;}}
        QFrame#missionHeader,QFrame#panel {{background:#110c0d;border:3px inset #6b171d;}}
        QLabel#heading,QLabel#missionHeading {{letter-spacing:1.2px;color:{a};}}
        QListWidget#navigation::item {{padding:4px 9px;border-bottom:1px solid #46181a;}}
        QListWidget#navigation::item:selected {{background:#631119;color:{s};border-left:4px solid {s};}}
        QPushButton {{border:2px outset #992e35;background:#301416;}}
        QPushButton:pressed {{border-style:inset;}}
        """
    elif key == 'edge':
        css += f'''
        QFrame#rail {{background:black;border-right:2px solid #59545e;}}
        QFrame#missionHeader,QFrame#panel {{background:rgba(10,10,13,236);border:none;border-bottom:2px solid #55535d;}}
        QLabel#heading {{letter-spacing:1.5px;color:white;}}
        QListWidget#navigation::item {{padding:5px 6px;border-bottom:1px solid #333138;}}
        QListWidget#navigation::item:selected {{background:white;color:black;border-left:5px solid {s};}}
        QPushButton {{border:1px solid #77717c;background:#161519;}}
        '''
    elif key == 'gun':
        css += f'''
        QWidget {{font-size:13px;}}
        QFrame#rail {{background:#211f19;border-right:3px solid #756248;}}
        QFrame#missionHeader,QFrame#panel {{background:#29261e;border:2px groove #85765b;}}
        QLabel#heading,QLabel#missionHeading {{color:{a};}}
        QListWidget#navigation::item {{padding:4px 6px;border-bottom:1px dotted #82745a;}}
        QListWidget#navigation::item:selected {{background:#463923;color:white;border-left:4px solid {s};}}
        QPushButton {{background:#40382d;border:2px outset #706047;padding:5px 7px;}}
        '''
    elif key == 'candy':
        css += f"""
        QFrame#panel,QFrame#missionHeader {{border:2px solid #f1a7d0;border-radius:17px;}}
        QLabel#heading {{color:#ffe0ed;}}
        QListWidget#navigation::item {{padding:6px 9px;border-radius:13px;}}
        QListWidget#navigation::item:selected {{background:#ffd1e8;color:#4b2540;border:1px solid #da82ac;}}
        QPushButton#photoControl {{background:#ffdaec;color:#572842;border:1px solid #ee9bc6;border-radius:12px;}}
        """
    elif key == 'anime':
        css += f"""
        QFrame#missionHeader {{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #562879,stop:1 #1d2457);border-bottom:2px solid {s};}}
        QFrame#panel {{background:rgba(34,20,69,224);border:1px solid #9d73dc;}}
        QLabel#heading {{color:{s};font-style:italic;}}
        QListWidget#navigation::item:selected {{background:#6e399f;border-left:4px solid {s};color:white;}}
        QTabBar::tab:selected {{border-bottom:3px solid {s};}}
        """
    return css


def masthead(key, t):
    """High-DPI sidebar wordmarks, using the app's own name."""
    face, _, body, _ = FACES[key]
    pix = QPixmap(436,136)
    pix.setDevicePixelRatio(2)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    color = t.base if t.paper else t.accent

    def text(x,y,title,family,px,ink,weight=QFont.Bold):
        font = QFont(family)
        font.setPixelSize(px)
        font.setWeight(weight)
        painter.setFont(font)
        painter.setPen(QColor(ink))
        painter.drawText(x,y,title)

    def line(x,y,u,v,ink,width=1):
        painter.setPen(QPen(QColor(ink),width))
        painter.drawLine(x,y,u,v)

    if key in instruments.FACES:
        instruments.title_art(painter,key,t,face)
    elif key in ('cm','wt','fort','arc','sky','lol','ow','bms'):
        from tti.interface_styles import title_art
        title_art(painter,key,t,face)
    elif key == 'dcs':
        for i in range(3):
            line(4+i*9,49,18+i*9,13,color,5)
        text(43,38,'TTI  /  SP',face,31,'white')
        text(45,54,'MISSION CONFIGURATOR',body,11,color)
    elif key == 'steam':
        painter.setPen(QPen(QColor('white'),2))
        painter.drawEllipse(4,14,38,38)
        line(10,35,36,30,'white',2)
        line(23,20,23,46,'white',2)
        text(52,39,'T T I',body,26,'white')
        text(119,39,'/   Library',body,17,color,QFont.Normal)
    elif key == 'msfs':
        line(3,53,211,53,'#04bad5',4)
        text(3,39,'FLIGHT',face,34,color)
        text(111,39,'PLANNER',face,23,'#006996')
    elif key == 'janes':
        line(2,8,210,8,t.secondary)
        line(2,57,210,57,t.secondary)
        text(7,34,'Through the Inferno',face,19,color)
        text(27,50,'F I G H T E R S    /    S P',body,11,'white')
    elif key == 'arma':
        for i in range(3):
            line(6+i*11,50,18+i*11,13,color,7)
        text(53,42,'TTI',face,37,'white')
        text(108,42,'OPERATIONS',face,18,color)
    elif key == 'lomac':
        text(5,37,'LOCK',face,34,'white')
        text(77,37,'ON',face,34,t.secondary)
        line(6,42,209,42,color,2)
        text(7,57,'T T I   /   M I S S I O N S',body,10,color)
    elif key == 'blizzard':
        for i in range(3):
            painter.setPen(QPen(QColor(color),2))
            painter.save()
            painter.translate(27,34)
            painter.rotate(60*i)
            painter.drawEllipse(-22,-8,44,16)
            painter.restore()
        text(59,40,'TTI',face,24,'white')
        text(105,40,'Desktop',body,19,color,QFont.Normal)
    elif key == 'ru':
        painter.setPen(QPen(QColor(color),2))
        painter.drawEllipse(4,12,41,41)
        line(1,33,49,33,color)
        line(24,8,24,58,color)
        text(58,37,'БОРТ  27',face,28,'white')
        text(60,53,'TTI   /   ПОЛЁТ',body,12,t.secondary)
    elif key in ('edge','gun'):
        file = 'horned-skull.svg' if key=='edge' else 'ak47.svg'
        icon = QPixmap(str(ROOT/'assets'/'themes'/file))
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.drawPixmap(1,3,62,62,icon)
        text(72,36,'EDGELORD' if key=='edge' else 'GUN NUT',face,26,color)
        text(73,54,'TTI   /   '+t.mark,body,11,t.secondary)
    painter.end()
    return pix


def update_shortcuts(window):
    from PySide6.QtWidgets import QPushButton
    visible = getattr(window,'theme_key','') in ('bms','cm','wt','arc','lol','ac8','ac04','bf3','pip','f18','f16','f14','su27','term','cs','ron') and window.model is not None
    window.quick_bar.setVisible(visible)
    if visible:
        for button in window.quick_bar.findChildren(QPushButton):
            button.setChecked(window.nav.currentRow()==button.property('page'))


def layout(window, key, t):
    named = key in FACES
    window.section.update_height()
    deck = window.deck
    deck.skin = key if named else ''
    deck.update()
    window.skin_logo.setVisible(named and key not in ('candy','anime','axolotl'))
    window.badge.setVisible(window.skin_logo.isHidden())
    if not window.skin_logo.isHidden():
        window.skin_logo.setPixmap(masthead(key,t))
    if named:
        window.workspace_title.setText(FACES[key][3])
    tight = key in ('janes','bms','arma','ru','lomac','gun','cm','wt','blocks','f18','f16','f14','su27','term','pip','cs','win95')
    pad = 10 if tight else 18 if named else 24
    window.main_layout.setContentsMargins(pad,10 if tight else 18,pad,10 if tight else 14)
    window.main_layout.setSpacing(6 if tight else 10)
    side = window.rail.layout()
    side.setSpacing(5 if tight else 8)
    side.setContentsMargins(*((9,10,9,10) if tight else (14,16,14,14)))
    # Only move the launch control. Navigation row IDs and tab order stay stable.
    side.removeWidget(window.open_button)
    pos = side.indexOf(window.workspace_title)-1
    if key in ('steam','blizzard','msfs','fort','arc','lol'):
        pos = side.indexOf(window.nav.view)+1
    side.insertWidget(pos,window.open_button)
    window.open_button.setMinimumHeight(47 if key in ('steam','blizzard','msfs','fort','arc','lol') else 0)
    # Compact instrument layouts place the title bar above the mission strip.
    main = window.main_layout
    main.removeWidget(window.actions_bar)
    main.removeWidget(window.quick_bar)
    main.insertWidget(0 if key in ('arma','bms','ru','lomac','gun') else 1,window.actions_bar)
    main.insertWidget(0,window.quick_bar)
    update_shortcuts(window)
    window.header.layout().setDirection(QBoxLayout.RightToLeft if key in ('msfs','janes','anime','wt','fort') else QBoxLayout.LeftToRight)
    for widget in (window.header,window.open_button,window.mission_actions[-1]):
        widget.graphicsEffect().setEnabled(not tight)
    overview(window,key)


def overview(window,key):
    if not window.ov.count():
        return
    compact = key in ('bms','arma','steam','ru','lomac','gun','cm','arc','wt','f18','f16','f14','su27','pip','term','win95')
    window.ov.setSpacing(5 if compact else 12)
    bottom = key in ('janes','ru','cm','ow','win95','slack','term','cs')
    for index in range(window.ov.count()):
        if window.ov.itemAt(index).spacerItem():
            spacer = window.ov.takeAt(index)
            destination = window.ov.count() if bottom else 0
            window.ov.insertItem(destination,spacer)
            window.ov.setStretch(destination,2)
            break
    for index in range(window.ov.count()):
        item = window.ov.itemAt(index)
        widget = item.widget()
        if not widget:
            continue
        if widget.objectName() == 'metrics':
            for frame in widget.findChildren(QFrame,'panel'):
                frame.layout().setDirection(QBoxLayout.LeftToRight if compact else QBoxLayout.TopToBottom)
                for label in frame.findChildren(QLabel):
                    label.setAlignment(Qt.AlignCenter if key in ('msfs','anime','candy','blizzard','sky','fort','lol') else Qt.AlignLeft|Qt.AlignVCenter)
        elif widget.property('hero'):
            widget.layout().setDirection(QBoxLayout.RightToLeft if key in ('msfs','janes','anime','wt','fort') else QBoxLayout.LeftToRight)


def overlay(painter, area, key):
    if key in instruments.FACES:
        instruments.overlay(painter,area,key)
        return
    if key == 'edge':
        painter.save()
        painter.setOpacity(.16)
        size = min(area.width(),area.height())//2
        painter.drawPixmap(area.center().x()-size//2,area.center().y()-size//2,size,size,
                           QPixmap(str(ROOT/'assets'/'themes'/'death-skull.svg')))
        painter.restore()
        return
    if key in ('cm','wt','fort','arc','sky','lol','ow','bms'):
        from tti.interface_styles import backdrop
        backdrop(painter,area,key)
        return
    if key not in ('ru','arma','anime','candy','lomac'):
        return
    painter.save()
    if key in ('ru','arma','lomac'):
        color = QColor({'ru':'#ff3434','arma':'#dbe5ac','lomac':'#b4e7ff'}[key])
        color.setAlpha(28)
        painter.setPen(color)
        step = 44 if key in ('ru',) else 76
        for x in range(0,area.width(),step):
            painter.drawLine(x,0,x,area.height())
        for y in range(0,area.height(),step):
            painter.drawLine(0,y,area.width(),y)
        if key in ('ru',):
            color.setAlpha(72)
            painter.setPen(color)
            painter.translate(area.center())
            for r in (65,130,195):
                painter.drawEllipse(-r,-r,r*2,r*2)
            for i in range(36):
                painter.drawLine(0,187,0,195)
                painter.rotate(10)
    else:
        painter.setRenderHint(QPainter.Antialiasing)
        for i in range(64):
            x,y = (17+i*173)%max(1,area.width()), (47+i*i*23)%max(1,area.height())
            r = 2+i%6
            painter.setPen(QPen(QColor(255,219,245,138),1.5))
            painter.drawLine(x-r,y,x+r,y)
            painter.drawLine(x,y-r,x,y+r)
            if i%3==0:
                painter.drawEllipse(x-r-2,y-r-2,2*r+4,2*r+4)
    painter.restore()
