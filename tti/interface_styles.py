"""Desktop treatments drawn with local fonts and geometric UI elements."""
from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import QColor, QFont, QPen, QLinearGradient, QPolygon


def style(key,t):
    a,b,p = t.accent,t.base,t.panel
    base = f"""
    QFrame#quickBar {{background:{b};}}
    QFrame#quickBar QPushButton {{background:transparent;border:0;border-radius:0;padding:7px 4px;color:#e1e8ef;font-size:12px;}}
    QFrame#quickBar QPushButton:hover {{background:{p};color:white;}}
    QFrame#quickBar QPushButton:checked {{color:{a};border-bottom:2px solid {a};}}
    """
    if key=='bms':
        return base + """
        QWidget {font-size:13px;}
        QFrame#rail {background:#526470;border-right:1px solid #98abb6;}
        QFrame#quickBar {background:#637787;}
        QFrame#quickBar QPushButton {font-family:"Bahnschrift";font-size:13px;letter-spacing:1px;}
        QFrame#quickBar QPushButton:checked {color:white;text-decoration:underline;border:none;}
        QFrame#missionHeader,QFrame#panel {background:rgba(32,48,58,238);border:1px solid #9caeb5;}
        QLabel#heading,QLabel#missionHeading {color:white;letter-spacing:1px;}
        QFrame#rail QLabel#kicker,QFrame#rail QLabel#muted,QListWidget#navigation {color:white;}
        QListWidget#navigation {background:#455963;border:1px solid #a1b1ba;}
        QListWidget#navigation::item {padding:4px 6px;border:none;}
        QListWidget#navigation::item:selected {background:#273740;color:#85ff70;border-left:3px solid #78fc6d;}
        QPushButton,QTabBar::tab {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #47525b,stop:1 #101820);border:1px outset #80939c;padding:5px 8px;}
        QPushButton#primary,QTabBar::tab:selected {background:#17252f;color:#8fff82;border:1px outset #aab8bd;}
        QPushButton#primary:hover {background:#384e5d;color:white;}
        """
    if key=='cm':
        return base + """
        QFrame#rail {background:#18181a;border:none;}
        QFrame#missionHeader,QFrame#panel {background:rgba(28,28,30,236);border:none;border-bottom:1px solid #49494b;}
        QListWidget#navigation::item {padding:4px;border:0;}
        QListWidget#navigation::item:selected {background:#303033;color:white;border-left:3px solid #ff4937;}
        QLabel#heading,QLabel#missionHeading {font-weight:400;letter-spacing:0px;}
        QPushButton,QTabBar::tab {background:#38383c;border:0;padding:6px 10px;}
        QPushButton#primary {background:#c93224;color:white;font-family:"Segoe UI";font-weight:700;}
        QTabBar::tab:selected {background:#26262a;color:white;border-bottom:2px solid #ff5843;}
        """
    if key=='wt':
        return base + """
        QFrame#rail {background:#1e2932;border-right:2px solid #687982;}
        QFrame#quickBar {background:#2a3944;border-bottom:1px solid #7f8d95;}
        QFrame#quickBar QPushButton:checked {background:#812b1e;color:white;border-bottom:2px solid #ff935a;}
        QFrame#panel,QFrame#missionHeader {background:rgba(31,43,52,218);border:1px solid #637581;border-top:3px solid #84949c;}
        QLabel#heading,QLabel#missionHeading {color:#ffddaa;font-weight:700;}
        QListWidget#navigation::item {padding:5px;border-bottom:1px solid #405463;}
        QListWidget#navigation::item:selected {background:#6d2d20;color:white;border-left:4px solid #ff7442;}
        QPushButton#primary {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #ce411e,stop:1 #842110);border:1px solid #ff9664;color:white;font-size:17px;}
        """
    if key=='fort':
        return base + """
        QFrame#rail {background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #0064d3,stop:1 #081e74);border:none;}
        QFrame#panel,QFrame#missionHeader {background:rgba(5,35,113,214);border:1px solid #4799e6;border-radius:17px;}
        QLabel#heading,QLabel#missionHeading,QPushButton#primary {font-style:italic;letter-spacing:1px;}
        QListWidget#navigation {font-weight:700;color:white;}
        QListWidget#navigation::item {padding:6px 9px;border:none;border-radius:12px;}
        QListWidget#navigation::item:selected {background:white;color:#102b68;}
        QPushButton#primary {background:#ffe632;border:none;border-radius:16px;font-size:18px;padding:7px 16px;}
        QTabBar::tab:selected {background:white;color:#102b68;border-radius:13px;}
        """
    if key=='arc':
        return base + """
        QFrame#rail {background:#181e1d;border-right:2px solid #ebe9cc;}
        QFrame#panel,QFrame#missionHeader {background:rgba(25,31,28,227);border:none;border-top:1px solid #dcd9bb;}
        QLabel#heading,QLabel#missionHeading {color:#fffbe4;letter-spacing:1px;}
        QFrame#quickBar {border-left:5px solid #ff6338;background:#202825;}
        QListWidget#navigation::item {padding:6px 7px;border-bottom:1px solid #484c41;}
        QListWidget#navigation::item:selected {background:#ffdb57;color:#181e1d;}
        QPushButton#primary {background:#ffdb57;border:none;font-size:15px;padding:9px 12px;}
        QTabBar::tab:selected {background:#eeeacb;color:#161d1c;}
        """
    if key=='sky':
        return base + """
        QFrame#rail {background:#101315;border-right:1px solid #a0a8ac;}
        QFrame#missionHeader,QFrame#panel {background:rgba(9,12,14,195);border:none;border-top:1px solid #adb5b8;border-bottom:1px solid #adb5b8;}
        QLabel#heading,QLabel#missionHeading {font-weight:400;letter-spacing:1.5px;}
        QListWidget#navigation {font-family:"Georgia";font-size:13px;}
        QListWidget#navigation::item {padding:6px;border:none;}
        QListWidget#navigation::item:selected {background:#34383b;color:white;border-top:1px solid #dce3e5;border-bottom:1px solid #dce3e5;}
        QPushButton,QTabBar::tab {background:#191d20;border:1px solid #9ba1a5;font-weight:400;}
        QPushButton#primary {background:#15191b;color:white;border:1px solid #f3f4f4;font-family:"Georgia";}
        """
    if key=='lol':
        return base + """
        QFrame#rail {background:#061521;border-right:2px solid #886942;}
        QFrame#quickBar {background:#061521;border-bottom:1px solid #967443;}
        QFrame#quickBar QPushButton {font-family:"Georgia";color:#ebd5ae;}
        QFrame#missionHeader,QFrame#panel {background:rgba(3,18,30,234);border:1px solid #846733;}
        QLabel#heading,QLabel#missionHeading,QLabel#kicker {color:#ebd2a0;letter-spacing:0.7px;}
        QListWidget#navigation::item {padding:6px 7px;border:none;}
        QListWidget#navigation::item:selected {background:#172d3c;color:#f7dfaa;border-left:3px solid #ddba72;}
        QPushButton,QTabBar::tab {background:#101f2c;color:#ecd4a6;border:1px solid #aa8a50;}
        QPushButton#primary {background:#083e52;color:#bffbff;border:2px solid #3cd1db;}
        """
    return base + """
    QFrame#rail {background:#e6edf5;border:none;}
    QFrame#panel,QFrame#missionHeader {background:rgba(32,56,84,213);border:none;border-left:4px solid #f49839;}
    QLabel#heading,QLabel#missionHeading,QPushButton#primary {font-style:italic;font-weight:800;}
    QListWidget#navigation {font-family:"Arial Narrow";font-size:16px;font-weight:700;font-style:italic;}
    QListWidget#navigation::item {padding:4px 8px;border:none;}
    QListWidget#navigation::item:selected {background:white;color:#19354e;border-left:5px solid #ff9424;}
    QPushButton#primary {background:#ff9b27;color:#1d2b40;border:1px solid #ffe0a8;font-size:18px;}
    QTabBar::tab:selected {background:white;color:#1e3a55;}
    """


def title_art(painter,key,t,face):
    painter.save()
    font=QFont(face)
    font.setBold(True)
    font.setPixelSize(25)
    font.setItalic(key in ('ow','fort'))
    painter.setFont(font)
    painter.setPen(QColor(t.base if t.paper else 'white'))
    title={'bms':'FALCON  4.37','cm':'content manager','wt':'WAR THUNDER',
           'fort':'MISSION LOBBY','arc':'ARC  /  TTI','sky':'S K Y R I M',
           'lol':'LEAGUE','ow':'OVERWATCH'}[key]
    if key=='arc':
        for i,color in enumerate(('#f05543','#ff9b40','#fae169','#60ceb5','#6f9eee')):
            painter.setPen(QPen(QColor(color),5))
            painter.drawLine(4+i*6,56,23+i*6,8)
        painter.translate(24,0)
        painter.setPen(QColor('#fffbe4'))
    if key in ('sky','lol'):
        painter.setPen(QPen(QColor(t.accent),1))
        for y in (8,58):
            painter.drawLine(16,y,99,y)
            painter.drawLine(119,y,202,y)
            painter.drawPolygon(QPolygon([QPoint(104,y),QPoint(109,y-4),QPoint(114,y),QPoint(109,y+4)]))
    if key in ('cm','wt','fort','ow','bms'):
        painter.fillRect(8,54,202,3,QColor(t.accent))
    painter.drawText(QRect(0,0,218,64),Qt.AlignCenter,title)
    painter.restore()


def backdrop(painter,area,key):
    painter.save()
    if key=='bms':
        painter.fillRect(area,QColor(83,108,121,95))
        painter.setPen(QColor(196,222,237,38))
        for x in range(0,area.width(),64):
            painter.drawLine(x,0,x,area.height())
        for y in range(0,area.height(),64):
            painter.drawLine(0,y,area.width(),y)
    elif key=='arc':
        for i,color in enumerate(('#f05543','#ff9b40','#fae169','#60ceb5','#6f9eee')):
            painter.setPen(QPen(QColor(color),7))
            x=area.width()-130+i*8
            painter.drawLine(x,0,x-100,area.height())
    else:
        top, bottom = {'cm':('#19191c','#08080b'),'wt':('#536576','#141e26'),
                       'fort':('#078dff','#1234cb'),'sky':('#768189','#060909'),
                       'lol':('#0f585e','#02111c'),'ow':('#a9d6f4','#394d76')}[key]
        g=QLinearGradient(0,0,area.width(),area.height())
        g.setColorAt(0,QColor(top))
        g.setColorAt(1,QColor(bottom))
        painter.setOpacity(.65 if key in ('fort','cm') else .38)
        painter.fillRect(area,g)
    painter.restore()
