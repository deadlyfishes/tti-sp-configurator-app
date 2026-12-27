"""Print the two TTI flight forms for both the workshop and kneeboard exports."""
from functools import lru_cache
from math import atan2, degrees
from random import Random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QGuiApplication,
                           QImage, QLinearGradient, QPainter, QPainterPath, QPen)

from tti.core import ROOT

ASSETS = ROOT/'assets'/'kneeboard'
INK, BLUE, RED = '#242521', '#152b40', '#952c23'
RULE, FAINT = '#555344', '#8e8973'
STENCIL, TYPE, NUMBER = 'Stardos Stencil', 'Courier Prime', 'Special Elite'
RIBBON, CARBON = '#14274b', '#1d1d24'
LEFT, RIGHT = 46, 1394
WIDTH = RIGHT-LEFT
THEATRES = {
    'TheChannel':'The Channel', 'PersianGulf':'Persian Gulf', 'SinaiMap':'Sinai',
    'MarianaIslands':'Mariana Islands', 'MarianaIslandsWWII':'Mariana Islands WWII',
    'GermanyCW':'Germany Cold War', 'Falklands':'South Atlantic',
}


@lru_cache(maxsize=1)
def stationery():
    # Load from memory so neither the fonts nor the paper are locked during an update.
    for filename in ('StardosStencil-Bold.ttf','CourierPrime-Bold.ttf','IBMPlexMono-SemiBold.ttf',
                     'SpecialElite-Regular.ttf'):
        path = ASSETS/filename
        if path.is_file():
            QFontDatabase.addApplicationFontFromData(path.read_bytes())
    sheet = QImage(1440,2048,QImage.Format_RGB32)
    sheet.fill(QColor('#f5efd9'))
    texture = QImage(str(ASSETS/'paper.png'))
    badge = QImage(str(ROOT/'assets'/'brand'/'jet.webp'))
    with QPainter(sheet) as p:
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        p.setCompositionMode(QPainter.CompositionMode_Multiply)
        if not texture.isNull():
            p.save()
            p.translate(sheet.width(),0)
            p.rotate(90)
            p.setOpacity(.30)
            p.drawImage(QRectF(0,0,sheet.height(),sheet.width()),texture)
            p.restore()
        if not badge.isNull():
            badge = badge.scaledToWidth(390,Qt.SmoothTransformation)
            p.drawImage(QRectF(45,66,195,111),badge)
    return sheet


def label(p,x,y,width,text,size,face=TYPE,ink=INK,align='left',typed=False):
    # Fit the complete string, including last digits and units, into its field.
    font = QFont()
    font.setFamilies(([face] if face != TYPE else []) + [TYPE,'IBM Plex Mono','Consolas','Arial'])
    font.setBold(face != NUMBER)
    if face == NUMBER:
        font.setLetterSpacing(QFont.AbsoluteSpacing,3.0)
    font.setPixelSize(size)
    metrics = QFontMetricsF(font)
    advance = metrics.horizontalAdvance(text)
    if advance > width:
        font.setPixelSize(max(27,int(size*width/advance)))
        metrics = QFontMetricsF(font)
        advance = metrics.horizontalAdvance(text)
    column = x
    drawn = min(width,advance)
    if align == 'right':
        x += width-drawn
    elif align == 'center':
        x += (width-drawn)/2
    p.save()
    p.setFont(font)
    if typed:
        # Seed by field position so preview, JPG and MIZ all match.
        rng = Random(column*4096+round(y))
        p.translate(x+drawn/2+rng.uniform(-3,3),y+rng.uniform(-2,2))
        # Keep decimals and primes on one baseline. Limit the rise across
        # long coordinate pairs to six pixels on the 1440 px sheet.
        tilt = min(.85,degrees(atan2(6,drawn)))
        p.rotate(rng.uniform(-tilt,tilt))
        if face == NUMBER:
            # Special Elite's cap-height metadata is too low for its numerals.
            p.translate(-drawn/2,-metrics.tightBoundingRect('0123456789').center().y())
        else:
            p.scale(1,1.10)
            p.translate(-drawn/2,metrics.capHeight()/2)
        # Vary ink density slightly along the ribbon.
        ribbon = QLinearGradient(0,0,advance,0)
        color = QColor(ink)
        for i in range(len(text)):
            ribbon.setColorAt((i+.5)/len(text),color.lighter(rng.randint(89,139)))
        p.setPen(QPen(ribbon,1))
    else:
        p.setPen(QColor(ink))
        p.translate(x,y+metrics.capHeight()/2)
    if advance > width:
        p.scale(width/advance,1)
    if face == NUMBER:
        # Reinforce the thinnest strokes at kneeboard scale, including decimals.
        glyphs = QPainterPath()
        glyphs.addText(0,0,font,text)
        brush = p.pen().brush()
        stroke = QPen(brush,1.85)
        stroke.setJoinStyle(Qt.RoundJoin)
        p.setPen(stroke)
        p.setBrush(brush)
        p.drawPath(glyphs)
    else:
        p.drawText(QPointF(0,0),text)
    p.restore()


def entry(p,x,y,width,text,size,align='left',ink=RIBBON):
    face = NUMBER if ink == RIBBON and any(c.isdigit() for c in text) else TYPE
    label(p,x,y,width,text,size,face,ink,align,typed=True)


@lru_cache(maxsize=3)
def stamp(code):
    # Dry spots belong to the rubber stamp only. Never distress mission values.
    image = QImage(354,120,QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    color = QColor('#af241a')
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        for pad,weight in ((4,6),(13,2)):
            p.setPen(QPen(color,weight))
            p.drawRect(pad,pad,image.width()-2*pad,image.height()-2*pad)
        label(p,18,46,318,'REFERENCE' if code=='REF' else 'FLIGHT COPY',49,STENCIL,color,'center')
        label(p,25,86,304,'TTI SP  /  '+code,28,TYPE,color,'center')
        rng = Random(73)
        p.setCompositionMode(QPainter.CompositionMode_DestinationOut)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0,0,0,170))
        for _ in range(1900):
            p.drawEllipse(QPointF(rng.randrange(354),rng.randrange(120)),rng.uniform(.4,1.7),rng.uniform(.3,1.1))
    return image


def compact(text):
    return text.replace('   /   ',' / ').replace('   ·   ',' · ').replace('     ','  ')


def header(p,card,navigation):
    p.fillRect(46,35,WIDTH,3,QColor(INK))
    p.fillRect(253,59,2,124,QColor(RULE))
    label(p,281,74,700,'THROUGH THE INFERNO / SP',31)
    label(p,278,125,712,'WEATHER & NAVIGATION' if navigation else 'RADIO & TACAN',76,STENCIL)
    theatre = THEATRES.get(card.title,card.title).upper()
    label(p,281,175,700,theatre+('  /  WGS 84' if navigation else '  /  MHz AM'),31,TYPE,BLUE)
    p.save()
    p.translate(1025,82)
    p.rotate(-5)
    p.setOpacity(.92)
    p.drawImage(0,0,stamp('NAV-02' if navigation else 'COM-01' if card.snapshot else 'REF'))
    p.restore()
    p.fillRect(LEFT,208,WIDTH,5,QColor(INK))
    p.fillRect(LEFT,218,WIDTH,2,QColor(INK))
    if not card.snapshot:
        return 241
    for i,(name,value) in enumerate(card.snapshot):
        x = LEFT+337*i
        if i:
            p.fillRect(x,220,2,112,QColor(RULE))
        label(p,x+18,249,301,name,30,TYPE,RED)
        entry(p,x+18,299,301,value,48)
    p.fillRect(LEFT,332,WIDTH,2,QColor(RULE))
    return 356


def section(p,y,number,heading,navigation,reference):
    p.fillRect(LEFT,y,WIDTH,66,QColor(69,57,30,23))
    p.fillRect(LEFT,y,WIDTH,4,QColor(INK))
    p.fillRect(LEFT,y+63,WIDTH,3,QColor(INK))
    label(p,62,y+35,56,f'{number:02}',38,STENCIL,RED)
    p.fillRect(132,y+3,2,60,QColor(RULE))
    title = compact(heading)
    if navigation:
        last = 'WIND FROM' if number==1 else 'POSITION'
        if title.endswith(' / mainBlueAirbase'):
            title = title.removesuffix(' / mainBlueAirbase')
            last = 'MAIN BLUE AIRBASE'
        elif title.endswith(' at start'):
            title = title.removesuffix(' at start')
            last = 'CARRIER AT START'
        label(p,154,y+35,836,title.upper(),39,STENCIL)
    else:
        label(p,154,y+35,514,title.upper(),39,STENCIL)
        label(p,697,y+35,279,'RADIO MHz',33,TYPE,RED,'right')
        last = 'TACAN / ICLS'
        if heading.startswith('Airfield'):
            last = 'TERRAIN' if reference else 'SERVICE'
    label(p,1010,y+35,361,last,33,TYPE,RED,'right')


def radio_row(p,middle,h,row):
    entry(p,65,middle-(h*.16 if row.detail else 0),592,compact(row.name),min(47,int(h*.66)),ink=CARBON)
    if row.detail:
        entry(p,65,middle+h*.22,592,compact(row.detail),min(35,int(h*.34)),ink=CARBON)
    entry(p,698,middle,277,row.radio or 'N/A',min(65,int(h*.80)),'right')
    entry(p,1012,middle,359,compact(row.nav) or 'N/A',48,'right')


def render(card,navigation=False):
    if not QGuiApplication.instance():
        raise ValueError('Kneeboard rendering requires a Qt application.')
    page = stationery().copy()
    with QPainter(page) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        y = header(p,card,navigation)
        # Allow more room for a second line on tanker and support rows.
        def units(row):
            return 1 if navigation or not row.detail else 1.6
        count = sum(units(row) for _,rows in card.sections for row in rows)
        step = min(132,(1947-y-len(card.sections)*86)/max(1,count))
        for number,(heading,rows) in enumerate(card.sections,1):
            top = round(y)
            section(p,top,number,heading,navigation,not card.snapshot)
            y += 66
            for row in rows:
                h = step*units(row)
                mid = y+h/2
                if navigation:
                    key,value = row
                    label(p,65,mid,270,key,39)
                    entry(p,373,mid,998,compact(value),50,'right')
                else:
                    radio_row(p,mid,h,row)
                y += h
                p.fillRect(LEFT,round(y)-1,WIDTH,2,QColor(FAINT))
            for x in ((LEFT,352,RIGHT) if navigation else (LEFT,676,995,RIGHT)):
                start = top+65 if navigation and x==352 else top
                p.fillRect(x-1,start,2,round(y)-start,QColor(RULE))
            p.fillRect(LEFT,round(y)-1,WIDTH,3,QColor(RULE))
            y += 20
        if not card.sections:
            label(p,65,y+42,1300,'No supported radio entries found. Check the mission briefing.',34)
            y += 106
        if y < 1800:
            label(p,49,y+36,540,'FLIGHT NOTES',33,STENCIL,RED)
            for line in range(int(y)+112,1930,84):
                p.fillRect(LEFT,line,WIDTH,2,QColor(FAINT))
        p.fillRect(LEFT,1952,WIDTH,2,QColor(INK))
        p.fillRect(LEFT,1960,WIDTH,4,QColor(INK))
        label(p,48,2000,1344,card.note,33,TYPE,INK)
    return page
