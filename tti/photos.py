"""Offline reference images and supplied aircraft artwork. Never load remote images."""
import json,pathlib,re
from zipfile import ZipFile, BadZipFile
ROOT=pathlib.Path(__file__).resolve().parent.parent/'assets'
MANIFEST=json.loads((ROOT/'photo_manifest.json').read_text(encoding='utf-8'))
FAMILIES=[
(r'^F-16','F-16 Fighting Falcon'),(r'^F-15','F-15 Eagle'),(r'^F-14','F-14 Tomcat'),(r'^FA-18','F/A-18 Hornet'),(r'^A-10','A-10 Thunderbolt II'),(r'^AH-64','AH-64 Apache'),(r'^UH-1H','UH-1 Huey'),(r'^CH-47','CH-47 Chinook'),(r'^F-4','F-4 Phantom II'),(r'^P-51','P-51 Mustang'),(r'^MiG-21','MiG-21'),(r'^Mi-8','Mi-8 helicopter'),(r'^Mi-24','Mi-24 helicopter'),(r'^Ka-50','Ka-50'),(r'^BMD-1$','BMD-1'),(r'^M-1 Abrams$|^M1A2','M1 Abrams'),(r'^BMP-2$','BMP-2'),(r'^BMP-1$','BMP-1'),(r'^T-72','T-72 tank'),(r'^Patriot','Patriot missile launcher'),
(r'^MiG-29','MiG-29 aircraft'),(r'^Su-27','Sukhoi Su-27 aircraft'),(r'^M-2 Bradley','M2 Bradley infantry fighting vehicle'),(r'^BTR-80','BTR-80 armored personnel carrier'),(r'^Leopard-2','Leopard 2 main battle tank'),(r'^M-113$','M113 APC'),(r'^F-86','F-86 Sabre aircraft'),(r'^C-130','C-130 Hercules aircraft'),(r'^Spitfire','Spitfire aircraft'),(r'^F-5E','F-5 Tiger aircraft'),(r'^P-47','P-47 Thunderbolt aircraft'),(r'^M4_Sherman','M4 Sherman tank'),(r'^T-34-85','T-34-85 tank'),(r'^S-300PS','S-300 launcher'),(r'^B-52','B-52 bomber'),(r'^M-2000|^Mirage 2000','Mirage 2000 aircraft'),(r'^AV8B','AV-8B Harrier aircraft'),(r'^MiG-15','MiG-15 aircraft'),(r'^F4U','F4U Corsair aircraft')]
FAMILIES += [(r'^Spitfire','Supermarine Spitfire LF Mk IX'),(r'^P-47','Republic P-47 Thunderbolt'),(r'^Bf-109','Messerschmitt Bf 109'),(r'^FW-190','Focke Wulf Fw 190'),(r'^Mirage-F1|^Mirage F1','Mirage F1 aircraft'),(r'^SA342','SA 342 Gazelle helicopter'),(r'^AJS37','AJS 37 Viggen aircraft'),(r'^AV8B','AV-8B Harrier II aircraft'),(r'^MiG-15','MiG-15 fighter'),(r'^MiG-19','MiG-19 fighter')]
FAMILIES += [('^F-100', 'North American F-100 Super Sabre'), ('^I-16', 'Polikarpov I-16'), ('^B-52', 'Boeing B-52 Stratofortress'), ('^M1134', 'Stryker'), ('^T62', 'T-62'), ('^M-60', 'M60 tank'), ('^OH58', 'Bell OH-58 Kiowa'), ('^L-39', 'Aero L-39 Albatros'), ('^B-17', 'Boeing B-17 Flying Fortress')]

FAMILIES += [('^M-2000|^Mirage 2000', 'Dassault Mirage 2000')]

SUPPLIED_AIRCRAFT = {
    'La-7': ('la-7.webp', 'Lavochkin La-7'),
    'F-104G': ('xf-104.webp', 'XF-104 • Starfighter family reference'),
}

def photo(typ,domain):
    if domain == 'air' and typ in SUPPLIED_AIRCRAFT:
        filename, description = SUPPLIED_AIRCRAFT[typ]
        path = ROOT / 'photos' / filename
        if path.is_file():
            return path, {'supplied': description}
    for pattern,key in FAMILIES:
        if re.search(pattern,typ) and key in MANIFEST:
            entry=MANIFEST[key]
            if (ROOT/entry['file']).is_file():return ROOT/entry['file'],entry
    return ROOT/('aircraft.svg' if domain=='air' else 'ground.svg'),None

def caption(entry):
    if entry and entry.get('supplied'):
        return entry['supplied'] + '\nUser-supplied image'
    if entry and entry.get('custom'):return 'User-supplied photo • verify rights before sharing'
    return ('Family reference photo (variant may differ)\n'+entry['author']+' • '+entry['license']+'\nSee Photo credits in Documentation.') if entry else 'Generic illustration • no verified photo available'


UNIT_PHOTOS = json.loads((ROOT/'unit-photos.json').read_text(encoding='utf-8'))
PLAYER_PHOTOS = json.loads((ROOT/'player-photos.json').read_text(encoding='utf-8'))


def unit_picture(pack, typ, domain, kind, width=224, height=160):
    """Prefer custom and catalogued images, then the same icon used in lists."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QPixmap
    from tti.datapack import picture
    from tti.unit_icons import unit_pixmap

    # Resolve bundled photos by exact DCS type even for existing data packs.
    # Explicit catalogue selections and local images still take precedence.
    if typ in UNIT_PHOTOS and not pack['units'].get(typ, {}).get('photo'):
        filename, member = UNIT_PHOTOS[typ]
        try:
            with ZipFile(ROOT / filename) as archive:
                image = QPixmap()
                if image.loadFromData(archive.read(member)):
                    return (image.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation),
                            'Unit reference • See Photo credits in Documentation.')
        except (OSError, KeyError, BadZipFile):
            pass
    path, entry = picture(pack, typ, domain)
    if entry:
        image = QPixmap(str(path))
        if not image.isNull():
            return image.scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation), caption(entry)
    from tti.classification import artwork_class
    return unit_pixmap(artwork_class(kind, typ), min(width, height, 108)).copy(), ''


def player_picture(pack, aircraft, kind=None):
    """Return a player thumbnail without changing AI roster or data pack photos."""
    from PySide6.QtGui import QPixmap
    from tti.datapack import picture

    key = pack['units'].get(aircraft, {}).get('photo')
    if aircraft in PLAYER_PHOTOS:
        filename, source, original_key = PLAYER_PHOTOS[aircraft]
        # Older TTI sidecars explicitly select the old family photo.
        if not key or key == original_key:
            try:
                with ZipFile(ROOT/'player-photos.zip') as archive:
                    pixmap = QPixmap()
                    if pixmap.loadFromData(archive.read(filename)):
                        return pixmap, 'Family reference photo • '+source+'\nSee Player aircraft photos in Documentation.'
            except (OSError, KeyError, BadZipFile):
                pass
    if kind:
        return unit_picture(pack, aircraft, 'air', kind, 640, 480)
    path, entry = picture(pack, aircraft, 'air')
    return QPixmap(str(path)), caption(entry)
