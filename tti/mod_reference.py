"""Read portable aircraft examples from the literal mission table in a DCS MIZ."""
from dataclasses import asdict, dataclass
from pathlib import Path
from zipfile import BadZipFile, ZipFile
from zlib import error as CompressionError

from tti.core import unquote
from tti.mod_aircraft import Loadout, Mod, TYPE, portable_property
from tti.player_options import scalars
from tti.zones import tables


@dataclass(frozen=True)
class Example:
    name: str
    skill: str
    side: str
    loadout: Loadout

    @property
    def player(self):
        return self.skill in ('Client', 'Player')

    def label(self):
        fit = self.loadout
        count = sum(store != '<CLEAN>' for _, store in fit.stores)
        weapons = 'Clean' if not count else f'{count} station' + ('s' if count != 1 else '')
        skill = self.skill if self.player else 'AI'
        return f'{self.name}  •  {skill} ({self.side.title()})  •  {fit.fuel:g} kg  •  {weapons}'


@dataclass
class Reference:
    source: Path
    examples: dict
    roles: dict
    modules: dict
    skipped: int

    def mod(self, typ, kind, era, player, blue, red):
        # Store only the selected, validated data. Presets need no path to the source.
        picks = [item for item in (player, blue, red) if item is not None]
        if not picks or any(item not in self.examples[typ] for item in picks):
            raise ValueError('Choose examples of the selected aircraft type.')
        if (self.roles[typ] == 'Helicopter') != (kind == 'Helicopter'):
            raise ValueError('Choose a role that matches the aircraft category in the reference MIZ.')
        base = picks[0].loadout

        def override(item):
            return item.loadout if item and item.loadout != base else None

        return Mod(typ, kind, era, **asdict(base), player=bool(player), blue=bool(blue), red=bool(red),
                   module=self.modules.get(typ, ''), blue_loadout=override(blue), red_loadout=override(red))


def literals(text, start, end):
    result = {}
    for key, match in scalars(text, start, end):
        if key in result:
            raise ValueError('Duplicate aircraft field.')
        raw = match[1]
        if raw.startswith('"'):
            result[key] = unquote(raw)
        elif raw in ('true', 'false'):
            result[key] = raw == 'true'
        else:
            value = float(raw)
            result[key] = int(value) if value.is_integer() else value
    return result


def read_example(text, path, start, end):
    unit = literals(text, start, end)
    typ = unit['type']
    if not isinstance(typ, str) or not TYPE.fullmatch(typ) or typ != typ.strip():
        raise ValueError('Invalid DCS aircraft type.')
    skill = unit.get('skill', 'High')
    if skill not in ('Player', 'Client', 'Average', 'Good', 'High', 'Excellent', 'Random'):
        raise ValueError('Unsupported aircraft skill.')
    name = ' '.join(str(unit.get('name', '')).split())[:80] or f'Flight {path[7]}-{path[9]}'
    payload, props, stores = {}, {}, []
    chunk = text[start:end]
    for key, a, b in tables(chunk):
        if key == ('', 'payload'):
            payload = literals(chunk, a, b)
        elif key == ('', 'AddPropAircraft'):
            props = literals(chunk, a, b)
        elif len(key) == 4 and key[1:3] == ('payload', 'pylons'):
            stores.append((int(key[3]), literals(chunk, a, b)['CLSID']))
    # Some editor versions store fuel as a numeric string.
    fuel = payload['fuel']
    if isinstance(fuel, str):
        fuel = float(fuel)
    fit = Loadout(fuel, stores=tuple(sorted(stores)), chaff=payload.get('chaff'),
                  flare=payload.get('flare'), gun=payload.get('gun', 100),
                  ammo_type=payload.get('ammo_type'), livery=unit.get('livery_id', ''),
                  properties=tuple((k, v) for k, v in props.items() if portable_property(k)))
    return typ, Example(name, skill, path[2], fit)


def read_reference(path):
    limit = 16 * 1024**2
    try:
        with ZipFile(path) as archive:
            if archive.namelist().count('mission') != 1:
                raise ValueError('Choose a DCS MIZ containing a single mission table.')
            info = archive.getinfo('mission')
            if info.file_size > limit or info.flag_bits & 1:
                raise ValueError('Save a smaller, unencrypted reference mission with just the aircraft you need.')
            text = archive.read(info).decode('utf-8-sig')
    except (BadZipFile, UnicodeDecodeError, RuntimeError, CompressionError, EOFError) as exc:
        raise ValueError('Cannot read the reference MIZ. Save a new copy in the DCS Mission Editor.') from exc

    examples, roles, modules = {}, {}, {}
    tasks = {}
    skipped = total = 0
    for key, start, end in tables(text, max_depth=96):
        if key == ('', 'requiredModules'):
            modules = literals(text, start, end)
        if (len(key) not in (8, 10) or key[:2] != ('', 'coalition') or key[2] not in ('blue', 'red', 'neutrals')
                or key[3] != 'country'
                or key[5] not in ('plane', 'helicopter') or key[6] != 'group'):
            continue
        if len(key) == 8:
            tasks[key] = literals(text, start, end).get('task')
            continue
        if key[8] != 'units':
            continue
        total += 1
        if total > 2048:
            raise ValueError('Choose a smaller MIZ with just the aircraft you need.')
        try:
            typ, example = read_example(text, key, start, end)
        except (KeyError, TypeError, ValueError):
            skipped += 1
            continue
        examples.setdefault(typ, []).append((key[:8], example))
    if not examples:
        raise ValueError('No usable aircraft found. Save a plane or helicopter with fuel in the Mission Editor. Static objects cannot be used.')
    for typ, entries in examples.items():
        entries.sort(key=lambda item: not item[1].player)
        group = entries[0][0]
        task = tasks.get(group)
        roles[typ] = ('Helicopter' if group[5] == 'helicopter' else
                      'Transport' if task == 'Transport' else
                      'Attacker' if task in ('CAS', 'Ground Attack', 'Pinpoint Strike', 'SEAD', 'Antiship Strike')
                      else 'Fighter')
        examples[typ] = [item for _, item in entries]
    # A MIZ can require several unrelated modules. Only keep an exact aircraft match.
    matched = {typ: typ for typ in examples if typ in modules}
    return Reference(Path(path), examples, roles, matched, skipped)
