"""Print the TTI flight forms and optional DCS start guides for preview and export."""
from functools import lru_cache
from math import atan2, degrees
from random import Random
from typing import NamedTuple

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QGuiApplication,
                           QImage, QLinearGradient, QPainter, QPainterPath, QPen)

from tti.core import ROOT
from tti.kneeboard import DEFAULT_STYLE, style_key

ASSETS = ROOT/'assets'/'kneeboard'
INK, BLUE, RED = '#242521', '#152b40', '#952c23'
RULE, FAINT = '#555344', '#8e8973'
STENCIL, TYPE, NUMBER = 'Stardos Stencil', 'Courier Prime', 'Special Elite'
SANS, MONO, HAND = 'Inter', 'IBM Plex Mono', 'Kalam'
RIBBON, CARBON = '#14274b', '#1d1d24'
LEFT, RIGHT = 46, 1394
WIDTH = RIGHT-LEFT
THEATRES = {
    'TheChannel':'The Channel', 'PersianGulf':'Persian Gulf', 'SinaiMap':'Sinai',
    'MarianaIslands':'Mariana Islands', 'MarianaIslandsWWII':'Mariana Islands WWII',
    'GermanyCW':'Germany Cold War', 'Falklands':'South Atlantic',
}


@lru_cache(maxsize=1)
def load_faces():
    # Load from memory so neither the fonts nor the paper are locked during an update.
    for filename in ('StardosStencil-Bold.ttf','CourierPrime-Bold.ttf','IBMPlexMono-SemiBold.ttf',
                     'SpecialElite-Regular.ttf','Kalam-Bold.ttf'):
        path = ASSETS/filename
        if path.is_file():
            QFontDatabase.addApplicationFontFromData(path.read_bytes())
    inter = ROOT/'assets'/'fonts'/'Inter-Bold.ttf'
    if SANS not in QFontDatabase.families() and inter.is_file():
        QFontDatabase.addApplicationFontFromData(inter.read_bytes())


@lru_cache(maxsize=1)
def emblem():
    return QImage(str(ROOT/'assets'/'brand'/'jet.webp')).scaledToWidth(390,Qt.SmoothTransformation)


@lru_cache(maxsize=1)
def stationery(clean=False):
    load_faces()
    sheet = QImage(1440,2048,QImage.Format_RGB32)
    sheet.fill(QColor('#fffdf5' if clean else '#f5efd9'))
    texture = QImage() if clean else QImage(str(ASSETS/'paper.png'))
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
        p.drawImage(QRectF(45,66,195,111),emblem())
    return sheet


def label(p,x,y,width,text,size,face=TYPE,ink=INK,align='left',typed=False):
    # Fit the complete string, including last digits and units, into its field.
    font = QFont()
    font.setFamilies(([face] if face != TYPE else []) + [TYPE,'IBM Plex Mono','Consolas','Arial'])
    if face == MONO:
        font.setWeight(QFont.DemiBold)
    else:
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


def clean_entry(p,x,y,width,text,size,align='left',ink=RIBBON):
    label(p,x,y,width,text,size,MONO if ink==RIBBON else SANS,ink,align)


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


def header(p,card,navigation,write):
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
        write(p,x+18,299,301,value,48)
    p.fillRect(LEFT,332,WIDTH,2,QColor(RULE))
    return 356


def section_labels(number,heading,navigation,reference):
    title = compact(heading)
    if navigation:
        last = 'WIND FROM' if number==1 else 'POSITION'
        if title.endswith(' / mainBlueAirbase'):
            title = title.removesuffix(' / mainBlueAirbase')
            last = 'MAIN BLUE AIRBASE'
        elif title.endswith(' at start'):
            title = title.removesuffix(' at start')
            last = 'CARRIER AT START'
    else:
        last = 'TACAN / ICLS'
        if heading.startswith('Airfield'):
            last = 'TERRAIN' if reference else 'SERVICE'
    return title,last


def section(p,y,number,heading,navigation,reference):
    p.fillRect(LEFT,y,WIDTH,66,QColor(69,57,30,23))
    p.fillRect(LEFT,y,WIDTH,4,QColor(INK))
    p.fillRect(LEFT,y+63,WIDTH,3,QColor(INK))
    label(p,62,y+35,56,f'{number:02}',38,STENCIL,RED)
    p.fillRect(132,y+3,2,60,QColor(RULE))
    title,last = section_labels(number,heading,navigation,reference)
    label(p,154,y+35,836 if navigation else 514,title.upper(),39,STENCIL)
    if not navigation:
        label(p,697,y+35,279,'RADIO MHz',33,TYPE,RED,'right')
    label(p,1010,y+35,361,last,33,TYPE,RED,'right')


def radio_row(p,middle,h,row,write):
    write(p,65,middle-(h*.16 if row.detail else 0),592,compact(row.name),min(47,int(h*.66)),ink=CARBON)
    if row.detail:
        write(p,65,middle+h*.22,592,compact(row.detail),min(35,int(h*.34)),ink=CARBON)
    write(p,698,middle,277,row.radio or 'N/A',min(65,int(h*.80)),'right')
    write(p,1012,middle,359,compact(row.nav) or 'N/A',48,'right')


def row_step(card,navigation,y):
    # A tanker or support row needs space for a second line.
    units = sum(1 if navigation or not row.detail else 1.6
                for _,rows in card.sections for row in rows)
    return min(132,(1947-y-len(card.sections)*86)/max(1,units))


def render(card,navigation=False,style=DEFAULT_STYLE):
    if not QGuiApplication.instance():
        raise ValueError('Kneeboard rendering requires a Qt application.')
    style = style_key(style)
    if style not in ('vintage','clean'):
        return render_sheet(card,navigation,style)
    write = clean_entry if style=='clean' else entry
    page = stationery(style=='clean').copy()
    with QPainter(page) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        y = header(p,card,navigation,write)
        step = row_step(card,navigation,y)
        for number,(heading,rows) in enumerate(card.sections,1):
            top = round(y)
            section(p,top,number,heading,navigation,not card.snapshot)
            y += 66
            for row in rows:
                h = step if navigation or not row.detail else 1.6*step
                mid = y+h/2
                if navigation:
                    key,value = row
                    label(p,65,mid,270,key,39)
                    write(p,373,mid,998,compact(value),50,'right')
                else:
                    radio_row(p,mid,h,row,write)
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


class Palette(NamedTuple):
    paper: str
    ink: str
    value: str
    muted: str
    rule: str
    band: str
    heading: str
    accent: str
    stripe: str


SHEETS = {
    'tactical': Palette('#f6f7f6','#172531','#002e56','#344b5c','#acbcc5',
                        '#203747','#ffffff','#f8c552','#e6edf0'),
    'spiral': Palette('#fffef7','#162c46','#123987','#45556b','#93b9da',
                      '#ffed96','#152c48','#a23136','#fffef7'),
    'night': Palette('#0b1716','#a2c6b6','#c4edc6','#96bbac','#36574c',
                     '#192e29','#c6e6d7','#e2b073','#10211f'),
    'contrast': Palette('#ffffff','#000000','#000000','#000000','#000000',
                        '#000000','#ffffff','#ffffff','#ffffff'),
}


@lru_cache(maxsize=1)
def binding():
    """One loop from Algot Runeman's CC0 notebook artwork."""
    from PySide6.QtSvg import QSvgRenderer
    art = QSvgRenderer(str(ASSETS/'spiral.svg'))
    image = QImage(112,48,QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        # Align each piece of the wire and punched hole in the SVG's local space.
        p.scale(9,9)
        p.translate(-59,-195)
        for element in ('path655','path493','path659','rect765','path970'):
            art.render(p,element,art.boundsOnElement(element))
    return image


def notebook(p):
    p.fillRect(0,0,54,2048,QColor('#263444'))
    p.fillRect(50,0,5,2048,QColor('#bdc3c0'))
    p.fillRect(117,0,3,2048,QColor('#d38586'))
    p.fillRect(124,0,1,2048,QColor('#e6abac'))
    for y in range(42,2020,80):
        p.drawImage(0,y,binding())


def sheet_header(p,card,nav,style,left,c):
    title = 'Weather & Navigation' if nav else 'Radio & TACAN'
    code = 'NAV-02' if nav else 'COM-01' if card.snapshot else 'REF'
    theatre = THEATRES.get(card.title,card.title)
    subtitle = theatre + ('   /   WGS 84' if nav else '   /   MHz AM')
    width = RIGHT-left
    if style == 'spiral':
        notebook(p)
        label(p,left,94,width-333,title,82,HAND,c.ink)
        label(p,left,173,width-275,subtitle,40,TYPE,c.value)
        p.drawImage(QRectF(1170,44,205,116),emblem())
        label(p,1118,178,256,code,35,HAND,c.accent,'right')
        for y in (210,217):
            p.fillRect(55,y,1385,2,QColor(c.accent))
    else:
        face = MONO if style == 'night' else SANS
        if style == 'tactical':
            p.fillRect(0,0,1440,18,QColor(c.band))
            p.fillRect(0,0,258,18,QColor(c.accent))
        p.save()
        if style == 'night':
            p.setOpacity(.64)
        p.drawImage(QRectF(left,59,214,122),emblem())
        p.restore()
        p.fillRect(282,50,3,133,QColor(c.rule))
        label(p,312,93,802,title.upper(),74,face,c.ink)
        label(p,314,164,788,subtitle.upper() if style == 'night' else subtitle,39,MONO,c.muted)
        if style == 'night':
            p.setPen(QPen(QColor(c.accent),3))
            p.setBrush(Qt.NoBrush)
            p.drawRect(1140,55,252,124)
            label(p,1140,119,252,code,52,MONO,c.accent,'center')
        else:
            p.fillRect(1137,48,257,139,QColor(c.band))
            label(p,1137,86,257,'TTI SP',32,SANS,c.accent,'center')
            label(p,1137,144,257,code,54,MONO,c.heading,'center')
        p.fillRect(left,212,width,5,QColor(c.ink))
    if not card.snapshot:
        return 241
    for i,(name,value) in enumerate(card.snapshot):
        x = left+width*i//4
        cell = width//4-32
        if i and style != 'spiral':
            p.fillRect(x,230,2,98,QColor(c.rule))
        label(p,x+15,251,cell,name,32,MONO if style=='night' else SANS,c.muted)
        label(p,x+15,304,cell,value,53,SANS if style=='contrast' else MONO,c.value)
    if style == 'spiral':
        p.fillRect(55,336,1385,2,QColor(c.rule))
    return 356


def sheet_section(p,y,number,title,last,nav,style,left,col,channel,c):
    width = RIGHT-left
    if style == 'spiral':
        # A short, slightly angled highlighter stroke under the section name.
        p.save()
        p.translate(left,y+17)
        p.rotate(-.7)
        p.fillRect(-5,0,min(col-left-14,28+len(title)*23),43,QColor(c.band))
        p.restore()
        label(p,left+4,y+34,col-left-17,title,50,HAND,c.heading)
        p.fillRect(55,y+64,1385,2,QColor(c.rule))
    else:
        p.fillRect(left,y,width,66,QColor(c.band))
        start = left+17
        if style != 'contrast':
            p.fillRect(left,y,6,66,QColor(c.accent))
            label(p,start+3,y+33,63,f'{number:02}',38,MONO,c.accent)
            start += 74
        face = MONO if style=='night' else SANS
        label(p,start,y+33,col-start-9,title.upper(),40,face,c.heading)
    ink = c.accent if style in ('night','spiral') else c.heading
    face = MONO if style == 'night' else SANS
    if not nav:
        label(p,col+8,y+34,channel-col-24,'RADIO MHz',33,face,ink,'right')
    label(p,channel+6,y+34,RIGHT-channel-21,last,32,face,ink,'right')


def render_sheet(card,nav,style):
    load_faces()
    c = SHEETS[style]
    page = QImage(1440,2048,QImage.Format_RGB32)
    page.fill(QColor(c.paper))
    spiral,contrast = style=='spiral',style=='contrast'
    face = MONO if style=='night' else SANS
    numeric = SANS if contrast else MONO
    left = 148 if spiral else LEFT
    col = 711 if spiral else 670
    channel = 1038 if spiral else 1017
    with QPainter(page) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        y = sheet_header(p,card,nav,style,left,c)
        step = row_step(card,nav,y)
        for number,(heading,rows) in enumerate(card.sections,1):
            title,last = section_labels(number,heading,nav,not card.snapshot)
            sheet_section(p,round(y),number,title,last,nav,style,left,
                          channel if nav else col,channel,c)
            y += 66
            top = round(y)
            for index,row in enumerate(rows):
                h = step if nav or not row.detail else step*1.6
                mid = y+h/2
                if index%2 and not spiral and not contrast:
                    p.fillRect(left,round(y),RIGHT-left,round(y+h)-round(y),QColor(c.stripe))
                if nav:
                    key,value = row
                    label(p,left+12,mid,252,key,47 if contrast else 40,face,c.ink)
                    label(p,left+278,mid,RIGHT-left-293,compact(value),57 if contrast else 49,numeric,c.value,'right')
                else:
                    if style=='tactical':
                        p.fillRect(col,round(y),channel-col,round(y+h)-round(y),QColor(235,191,66,41))
                    name_y = mid-h*.15 if row.detail else mid
                    label(p,left+12,name_y,col-left-25,compact(row.name),53 if contrast else 46,face,c.ink)
                    if row.detail:
                        label(p,left+12,mid+h*.22,col-left-25,compact(row.detail),38 if contrast else 34,SANS,c.muted)
                    label(p,col+10,mid,channel-col-26,row.radio or 'N/A',
                          min(76 if contrast else 66,int(h*.83)),numeric,c.value,'right')
                    label(p,channel+9,mid,RIGHT-channel-24,compact(row.nav) or 'N/A',
                          55 if contrast else 47,numeric,c.value,'right')
                y += h
                p.fillRect(55 if spiral else left,round(y)-1,1385 if spiral else RIGHT-left,
                           4 if contrast else 2,QColor(c.rule))
            if contrast:
                for x in ((left,left+264,RIGHT) if nav else (left,col,channel,RIGHT)):
                    p.fillRect(x-2,top,4,round(y)-top,QColor(c.rule))
            y += 20
        if not card.sections:
            label(p,left+8,y+43,RIGHT-left-16,'No supported radio entries found. Check the mission briefing.',37,SANS,c.ink)
            y += 106
        if y < 1800:
            label(p,left+8,y+38,520,'Flight Notes' if spiral else 'FLIGHT NOTES',
                  44 if spiral else 32,HAND if spiral else face,c.ink)
            for line in range(int(y)+112,1930,84):
                p.fillRect(left,line,RIGHT-left,2,QColor(c.rule))
        p.fillRect(left,1951,RIGHT-left,4,QColor(c.ink))
        label(p,left,1999,RIGHT-left,card.note,37 if contrast else 33,SANS,c.muted)
    return page


def source_lines(guide):
    """JPGs have no clickable text. Keep each complete URL readable on paper."""
    from textwrap import wrap
    if guide.local:
        yield guide.manual_label, ['Mods/aircraft/' + guide.local[0]]
    elif guide.manual:
        yield guide.manual, []
    for name,url in guide.sources:
        yield name, wrap(url.removeprefix('https://'), width=72, break_on_hyphens=False)


def render_startup(guide,style,index=0):
    if not QGuiApplication.instance():
        raise ValueError('Kneeboard rendering requires a Qt application.')
    sheet = guide.pages[index]
    offset = sum(len(previous.steps) for previous in guide.pages[:index])
    load_faces()
    style = style_key(style)
    classic = style in ('vintage','clean')
    spiral = style == 'spiral'
    left = 148 if spiral else LEFT
    width = RIGHT-left
    if classic:
        c = Palette('',INK,RIBBON,BLUE,FAINT,BLUE,'#ffffff',RED,'')
        page = stationery(style=='clean').copy()
    else:
        c = SHEETS[style]
        page = QImage(1440,2048,QImage.Format_RGB32)
        page.fill(QColor(c.paper))
    with QPainter(page) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if spiral:
            notebook(p)
        elif not classic:
            p.drawImage(QRectF(left,61,195,111),emblem())
        title_x = left if spiral else left+223
        title_face = STENCIL if classic else HAND if spiral else SANS
        label(p,title_x,87,RIGHT-title_x,guide.title,74,title_face,c.ink)
        kind = 'TRAINING REFERENCE' if guide.reference_only else 'COLD START'
        label(p,title_x,168,RIGHT-title_x,f'DCS SIMULATION ONLY    /    {kind}',35,MONO,c.muted)
        p.fillRect(left,226,width,74,QColor(c.band))
        label(p,left+20,263,width-326,sheet.phase.upper(),44,MONO,c.heading)
        label(p,RIGHT-288,263,268,f'PAGE {index+1} / {len(guide.pages)}',36,MONO,c.heading,'right')
        refs = list(source_lines(guide))
        source_y = 1940-sum(55+37*len(lines) for _,lines in refs)
        more = index+1<len(guide.pages)
        step = (source_y-320-(70 if more else 0))/len(sheet.steps)
        for i,(control,action) in enumerate(sheet.steps):
            y = round(300+i*step)
            if i%2 and c.stripe and not spiral:
                p.fillRect(left,y,width,round(step),QColor(c.stripe))
            mid = y+step/2
            label(p,left,mid,92,f'{offset+i+1:02}',49,STENCIL if classic else MONO,
                  RED if classic else c.muted,'center')
            label(p,left+108,mid-27,width-122,control,51 if style=='contrast' else 47,
                  TYPE if classic else MONO,c.value)
            label(p,left+108,mid+27,width-122,action,45 if style=='contrast' else 41,SANS,c.ink)
            p.fillRect(left,round(y+step),width,2,QColor(c.rule))
        if more:
            label(p,left,source_y-48,width,f'NEXT   /   {guide.pages[index+1].phase.upper()}',
                  35,MONO,RED if classic else c.ink,'right')
        y = source_y
        for name,lines in refs:
            label(p,left,y+23,width,name,36,SANS,RED if classic else c.ink)
            y += 47
            for line in lines:
                label(p,left,y+17,width,line,30,MONO,c.muted)
                y += 37
            y += 8
        p.fillRect(left,1950,width,4,QColor(c.ink))
        label(p,left,1996,width,'TTI shorthand based only on official DCS and module developer documentation.',33,SANS,c.muted)
    return page
