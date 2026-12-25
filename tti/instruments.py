"""Offline aircraft, desktop and game-inspired display treatments."""
from pathlib import Path
from PySide6.QtCore import Qt, QRect, QSize
from PySide6.QtGui import QColor, QFont, QImageReader, QPainter, QPen, QPixmap
from tti.core import ROOT

FACES = {
    'ac8': ('Bahnschrift',26,'Segoe UI','MISSION PLANNING'),
    'ac04': ('Arial Narrow',28,'Tahoma','MISSION SELECT'),
    'bf3': ('Impact',27,'Segoe UI','DEPLOYMENT'),
    'pip': ('Consolas',24,'Consolas','STAT   /   DATA'),
    'win95': ('Tahoma',20,'Tahoma','Folders'),
    'mac': ('Segoe UI',24,'Segoe UI','Favorites'),
    'slack': ('Segoe UI',24,'Segoe UI','Channels'),
    'f18': ('Consolas',23,'Consolas','L DDI     /     MENU'),
    'f16': ('Bahnschrift',24,'Consolas','MFD   /   HSD'),
    'f14': ('Consolas',24,'Tahoma','RIO   /   TID'),
    'su27': ('Bahnschrift',25,'Tahoma','СУ-27   /   НАВ'),
    'term': ('Consolas',22,'Consolas','ACCESS   /   LOCAL'),
    'cs': ('Tahoma',22,'Tahoma','Game menu'),
    'blocks': ('Consolas',25,'Consolas','Select World'),
    'ron': ('Bahnschrift',25,'Segoe UI','TEAM BRIEFING'),
    'axolotl': ('Trebuchet MS',24,'Segoe UI','LAGOON'),
}

PHOTOS = {
    'f18': ('wallpapers/FA-18.jpg','F/A-18 Hornet • PH3 Jayme Pastoric / USN'),
    'f16': ('wallpapers/F-16.jpg','F-16 Fighting Falcon • MSgt Benjamin Bloker / USAF'),
    'f14': ('wallpapers/F-14.jpg','F-14A Tomcat • Cdr. David Baranek / USN'),
    'su27': ('themes/Su-27.jpg','Su-27 Flanker • Maj. Mike Humphreys / U.S. Army'),
    'axolotl': ('themes/Axolote_rosa.jpg','Axolote rosa • Reegn.23 / CC BY-SA 4.0'),
    'candy': ('themes/Kitten_in_blanket.jpg','Kitten in blanket • AllNikArt / CC0'),
}


def read_photo(path):
    file = Path(path)
    if not file.is_file() or file.suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):
        return QPixmap()
    reader = QImageReader(str(file))
    reader.setAutoTransform(True)
    if reader.format().data() not in (b'png',b'jpeg',b'webp'):
        return QPixmap()
    size = reader.size()
    if not size.isValid() or size.width()*size.height()>64000000:
        return QPixmap()
    if max(size.width(),size.height()) > 2560:
        reader.setScaledSize(size.scaled(QSize(2560,2560),Qt.KeepAspectRatio))
    return QPixmap.fromImage(reader.read())


def wallpaper(key,path):
    if path:
        image = read_photo(path)
        if not image.isNull():
            return image, 'Local image  /  '+Path(path).name
    if key in PHOTOS:
        filename, credit = PHOTOS[key]
        return read_photo(ROOT/'assets'/filename),credit
    return QPixmap(),''


def rules(key,t):
    a,b,p = t.accent,t.base,t.panel
    css = f"""
    QFrame#quickBar {{background:{b};border:1px solid {p};}}
    QFrame#quickBar QPushButton {{background:{p};border:none;padding:6px 4px;font-size:12px;}}
    QFrame#quickBar QPushButton:hover {{color:{a};}}
    QFrame#quickBar QPushButton:checked {{background:{b};color:{a};border-bottom:2px solid {a};}}
    """
    if key in ('f18','f16','f14','su27','term','pip','blocks'):
        css += f"""
        QWidget {{font-size:13px;}}
        QFrame#rail {{background:{b};border-right:3px outset {p};}}
        QFrame#panel,QFrame#missionHeader {{background:{b};border:1px solid {a};}}
        QLabel#heading,QLabel#missionHeading,QLabel#kicker,QLabel#metricLabel {{color:{a};}}
        QListWidget#navigation::item {{padding:4px 5px;}}
        QPushButton {{background:{p};border:2px outset #53615c;padding:5px 8px;}}
        QPushButton:pressed {{border-style:inset;}}
        QLineEdit,QComboBox {{background:{b};color:{a};}}
        """
    variants = {
        'f18': """
        QListWidget#navigation,QLabel#muted,QHeaderView::section {color:#80f491;}
        QListWidget#navigation::item:selected {background:#80f491;color:#07110e;}
        QFrame#quickBar {background:#363c39;border:4px outset #505754;}
        QFrame#quickBar QPushButton {background:#191d1a;border:2px outset #404540;color:#aff5b4;}
        QFrame#quickBar QPushButton:checked {border:2px inset #80f491;color:#80f491;}
        """,
        'f16': """
        QFrame#rail {border:4px ridge #41525c;}
        QFrame#panel {border:1px solid #589792;}
        QFrame#missionHeader {border-left:5px solid #fff177;}
        QFrame#quickBar QPushButton:checked {color:#fff177;border:1px solid #fff177;}
        QListWidget#navigation::item:selected {background:#182f40;color:#fff177;border-left:4px solid #fff177;}
        """,
        'f14': """
        QFrame#rail {background:#252921;border:3px groove #596054;}
        QFrame#panel,QFrame#missionHeader {border:2px inset #70785c;}
        QFrame#quickBar QPushButton {border:2px outset #535648;color:#fbd369;}
        QLabel#missionHeading {color:#ffbf57;}
        QTabBar::tab:selected {color:#ffcf64;border-bottom:2px solid #ffcf64;}
        """,
        'su27': """
        QFrame#rail {background:#155057;border:4px outset #497e81;}
        QFrame#panel,QFrame#missionHeader {border:3px inset #538386;}
        QFrame#quickBar QPushButton {border:2px outset #41808a;color:#fbefc9;}
        QListWidget#navigation::item:selected {color:#ffca7c;border-left:4px solid #ffca7c;}
        """,
        'term': """
        QFrame#rail,QFrame#panel,QFrame#missionHeader {background:#0e0c06;border:1px solid #d6952f;}
        QLabel,QLabel#muted,QListWidget#navigation,QTableView {color:#ffcf62;}
        QListWidget#navigation::item:selected {background:#ffca57;color:black;}
        QPushButton {border:1px solid #af7928;background:#191307;color:#ffcd60;}
        QLabel#kicker {background:#ffca57;color:black;padding:4px;}
        """,
        'pip': """
        QFrame#rail {border:6px ridge #56614e;background:#031509;}
        QLabel,QLabel#muted,QListWidget#navigation,QTableView {color:#96ff9a;}
        QFrame#panel,QFrame#missionHeader {background:#041709;border:1px solid #72ef87;border-radius:9px;}
        QListWidget#navigation::item:selected {background:#80f48d;color:#031709;}
        QPushButton,QTabBar::tab {background:#061b0a;color:#92f992;border:1px solid #5ec16b;}
        QFrame#quickBar QPushButton:checked {color:#061b0a;background:#80f48d;}
        """,
        'win95': """
        QFrame#rail,QFrame#panel,QFrame#missionHeader {background:#c0c0c0;border:2px outset #eeeeee;}
        QFrame#panel QLabel,QFrame#panel QCheckBox,QFrame#missionHeader QLabel,QFrame#rail QLabel {color:#101010;}
        QFrame#missionHeader QLabel[compatibility=true] {background:#252933;padding:2px;}
        QFrame#missionHeader QLabel#missionHeading,QFrame#rail QLabel#kicker {background:#000080;color:white;padding:3px;}
        QListWidget#navigation {background:white;color:black;border:2px inset #e8e8e8;}
        QListWidget#navigation::item {padding:3px;}
        QListWidget#navigation::item:selected {background:#000080;color:white;}
        QPushButton,QPushButton#photoControl,QPushButton#primary,QTabBar::tab {background:#c0c0c0;color:black;border:2px outset #f3f3f3;padding:5px 8px;}
        QPushButton:hover,QPushButton#primary:hover,QPushButton#photoControl:hover {background:#dedede;color:black;}
        QPushButton:pressed,QTabBar::tab:selected {border:2px inset #eeeeee;color:black;background:#d4d4d4;}
        QHeaderView::section {background:#c0c0c0;color:black;border:2px outset #f3f3f3;}
        """,
        'mac': """
        QFrame#rail {background:#e8edf3;border:none;}
        QListWidget#navigation::item {padding:6px;border:none;border-radius:7px;}
        QListWidget#navigation::item:selected {background:#c5d9f6;color:#152238;}
        QFrame#panel,QFrame#missionHeader {background:rgba(32,43,64,211);border:1px solid #708098;border-radius:14px;}
        QPushButton#primary {background:#0768d2;color:white;border:none;padding:8px 15px;}
        QPushButton#primary:hover {background:#1154aa;}
        QPushButton#photoControl {background:white;color:#192637;border:1px solid #b9bec7;}
        """,
        'slack': """
        QFrame#rail {background:#3f0e40;border:none;}
        QListWidget#navigation {color:#f4ddf0;}
        QListWidget#navigation::item {padding:5px 8px;border:none;}
        QListWidget#navigation::item:selected {background:#f5e8f9;color:#3f0e40;}
        QFrame#missionHeader,QFrame#panel {background:rgba(34,29,38,238);border:1px solid #615664;}
        QPushButton#primary {background:#08734f;color:white;border:none;}
        QPushButton#primary:hover {background:#04563a;}
        """,
        'cs': """
        QFrame#rail,QFrame#panel,QFrame#missionHeader {background:#48543f;border:2px outset #68745e;}
        QPushButton,QTabBar::tab,QPushButton#primary {background:#4b5843;color:#f4f5df;border:2px outset #73816b;padding:6px 9px;}
        QPushButton#primary:hover,QPushButton:hover {background:#35432f;color:#ffe28a;}
        QPushButton:pressed {border-style:inset;}
        QListWidget#navigation::item {padding:5px;}
        QListWidget#navigation::item:selected {background:#e9c35d;color:#202813;}
        QLabel#heading,QLabel#kicker {color:#f3cc67;}
        """,
        'blocks': """
        QFrame#rail {background:#34271e;border:4px solid #171410;}
        QFrame#panel,QFrame#missionHeader {background:#242424;border:3px solid #090909;}
        QPushButton,QPushButton#primary,QTabBar::tab {background:#636363;color:white;border:3px outset #aaaaaa;}
        QPushButton:hover,QPushButton#primary:hover {background:#4d5484;color:#fff899;}
        QListWidget#navigation::item {background:#474747;border:2px outset #818181;padding:4px;}
        QListWidget#navigation::item:selected {background:#424f89;color:#fff98a;border:2px solid white;}
        """,
        'ac8': """
        QFrame#rail {background:#0a1b32;border-right:2px solid #84d4f9;}
        QFrame#panel,QFrame#missionHeader {background:rgba(7,27,51,213);border:none;border-top:2px solid #67daff;}
        QLabel#heading {font-style:italic;letter-spacing:1.2px;}
        QListWidget#navigation::item:selected {background:#064671;border-left:4px solid #72ebff;}
        QFrame#quickBar QPushButton:checked {background:#9deaff;color:#0b2039;}
        """,
        'ac04': """
        QFrame#rail {background:#07184a;border-right:1px solid #779df5;}
        QFrame#panel,QFrame#missionHeader {background:rgba(8,29,81,233);border:1px solid #7099f1;}
        QListWidget#navigation::item {padding:5px;border-bottom:1px solid #193d87;}
        QListWidget#navigation::item:selected {background:#1c51aa;color:#ffec4a;border-left:5px solid #ffde28;}
        QLabel#heading,QLabel#missionHeading {font-style:italic;color:#d1ecff;}
        QFrame#quickBar QPushButton {background:#102967;color:#b0e1ff;}
        """,
        'bf3': """
        QFrame#rail {background:#081928;border:none;}
        QFrame#panel,QFrame#missionHeader {background:rgba(7,25,40,218);border:none;border-top:1px solid #68d6fd;}
        QListWidget#navigation::item:selected {background:#12597f;color:white;border-left:5px solid #fd862f;}
        QLabel#missionHeading,QLabel#heading {letter-spacing:1px;font-weight:400;}
        QFrame#quickBar QPushButton:checked {background:#115682;color:#ebfaff;}
        """,
        'ron': """
        QFrame#rail {background:#181a1c;border-right:1px solid #59595b;}
        QFrame#panel,QFrame#missionHeader {background:rgba(15,17,20,228);border:1px solid #59595b;border-left:4px solid #ae352b;}
        QListWidget#navigation::item {padding:5px;border-bottom:1px solid #363637;}
        QListWidget#navigation::item:selected {background:#75201e;color:white;border-left:3px solid #ec574a;}
        QPushButton#primary {background:#a12526;color:white;border:1px solid #dd6761;}
        QPushButton#primary:hover {background:#82191c;}
        """,
        'axolotl': """
        QFrame#rail {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #064c5c,stop:1 #092236);border-right:2px solid #61dadb;}
        QFrame#panel,QFrame#missionHeader {background:rgba(4,45,65,215);border:1px solid #4cdad1;border-radius:16px;}
        QListWidget#navigation::item:selected {background:#16566b;border-left:4px solid #ff9eb2;color:white;}
        QLabel#heading {color:#ffd6e1;}
        """
    }
    return css + variants[key]


def title_art(p,key,t,face):
    p.save()
    ink = QColor(t.base if t.paper else t.accent)
    font = QFont(face)
    font.setBold(True)
    font.setPixelSize(22)
    p.setFont(font)
    p.setPen(ink)
    if key in PHOTOS:
        image, _ = wallpaper(key,'')
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.drawPixmap(0,0,218,68,image,image.width()//8,image.height()//4,3*image.width()//4,image.height()//2)
        p.fillRect(0,40,218,28,QColor(2,7,11,210))
        font.setPixelSize(16)
        p.setFont(font)
        p.drawText(QRect(0,40,218,26),Qt.AlignCenter,t.name.upper())
    elif key=='win95':
        p.fillRect(0,7,218,24,QColor('#000080'))
        font.setPixelSize(14)
        p.setFont(font)
        p.setPen(Qt.white)
        p.drawText(6,24,'TTI Configurator')
        p.drawText(173,24,'95')
        p.setPen(Qt.black)
        p.drawText(6,52,'Mission workspace')
    elif key=='mac':
        for i,c in enumerate(('#ff5f57','#ffbd2e','#28c840')):
            p.setBrush(QColor(c))
            p.setPen(Qt.NoPen)
            p.drawEllipse(4+i*18,7,12,12)
        p.setPen(ink)
        p.drawText(5,49,'Configurator')
    elif key=='slack':
        p.setPen(Qt.white)
        p.drawText(6,33,'#  flight-ops')
        for i,c in enumerate(('#36c5f0','#2eb67d','#ecb22e','#e01e5a')):
            p.fillRect(9+i*43,47,42,5,QColor(c))
    elif key=='blocks':
        for i in range(12):
            p.fillRect(i*18,47,18,12,QColor('#559636' if i%3 else '#78b442'))
            p.fillRect(i*18,59,18,9,QColor('#755239' if i%2 else '#946942'))
        p.setPen(Qt.white)
        p.drawText(9,34,'TTI  CRAFT')
    else:
        title={'ac8':'ACE  /  08','ac04':'ACE COMBAT  04','bf3':'BATTLEFIELD  3',
               'pip':'PIP-BOY  3000','term':'[ CLASSIFIED ]','cs':'COUNTER-STRIKE',
               'ron':'READY  OR  NOT'}[key]
        if key=='bf3':
            p.setPen(QColor('#57c1fa'))
            p.drawText(QRect(2,1,218,60),Qt.AlignCenter,title)
            p.setPen(Qt.white)
        p.drawText(QRect(0,0,218,60),Qt.AlignCenter,title)
        p.fillRect(5,55,208,3,ink)
        if key in ('term','ron'):
            for x in range(0,210,13):
                p.fillRect(x,55,4,3,QColor(t.base))
    p.restore()


def overlay(p,area,key):
    p.save()
    w,h=area.width(),area.height()
    if key in ('pip','term','f14','f16','f18','su27'):
        p.fillRect(area,QColor(0,10,4,115 if key in ('pip','term') else 48))
        ink=QColor({'f14':'#bdff73','f16':'#88fcf4','f18':'#6afe95','su27':'#a6efef',
                    'pip':'#66ff71','term':'#ffb140'}[key])
        ink.setAlpha(99)
        p.setPen(ink)
        if key in ('pip','term'):
            for y in range(0,h,4):
                p.fillRect(0,y,w,1,QColor(0,0,0,60))
            for x in (10,w-10):
                p.drawLine(x,16,x,h-16)
        else:
            p.translate(w//2,h//2)
            if key in ('f14','f16'):
                for i in (1,2,3):
                    r=i*h//9
                    p.drawEllipse(-r,-r,2*r,2*r)
                for i in range(36):
                    p.drawLine(0,h//3-9,0,h//3)
                    p.rotate(10)
            else:
                if key=='su27':
                    p.rotate(-9)
                for i in range(-3,4):
                    for sign in (-1,1):
                        p.drawLine(sign*43,i*42,sign*(156 if not i else 96),i*42)
                        p.drawLine(sign*96,i*42,sign*96,i*42+6)
                p.drawEllipse(-14,-14,28,28)
    elif key in ('ac04','ac8','bf3'):
        p.fillRect(area,QColor(7,40,135 if key=='ac04' else 100,95))
        if key=='bf3':
            p.fillRect(0,h//3,w,2,QColor(255,146,61,138))
            p.fillRect(0,h//3+3,w,1,QColor(101,215,255,178))
        else:
            p.setPen(QColor(136,216,252,46))
            for i in range(0,w,52):
                p.drawLine(i,0,i,h)
            for i in range(0,h,52):
                p.drawLine(0,i,w,i)
    elif key=='axolotl':
        p.setPen(QPen(QColor(161,250,255,126),2))
        for i in range(24):
            r=4+i%11
            p.drawEllipse(12+(i*173)%max(1,w),20+(i*i*39)%max(1,h),r,r)
    elif key=='win95':
        p.fillRect(area,QColor(0,128,128,175))
    elif key=='blocks':
        for i in range(0,w,32):
            p.fillRect(i,h-46-(i//32%3)*8,32,65,QColor(70,120,43,145))
    p.restore()
