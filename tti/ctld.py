"""Literal-only reader and editor for the CTLD F10 construction menu."""
from dataclasses import dataclass, asdict
import re
from tti.core import quote, unquote, patches, STR

SOURCE = 'CTLD and CSAR Settings.lua'
SECTION = 'CTLD buildables'
LIMIT = 8
KEYS = ('MenuName','CtldTemplate','CrateRequired','CrateKg','CrateStock')
TOKENS = re.compile(r'--\[(=*)\[.*?\]\1\]|--[^\n]*|' + STR + r"|(?:'(?:\\.|[^'\\])*')|\w+|[^\s]", re.S)


@dataclass(frozen=True)
class Item:
    name: str
    template: str
    crates: int = 1
    kg: int = 0
    stock: int | None = None

    def literals(self):
        return (quote(self.name), quote(self.template), str(self.crates), str(self.kg),
                'nil' if self.stock is None else str(self.stock))

    def summary(self):
        stock = 'Unlimited' if self.stock is None else str(self.stock)
        return f'{self.name} • {self.template} • {self.crates} × {self.kg} kg • Stock {stock}'


def read(source):
    tokens = [t for t in TOKENS.finditer(source) if not t[0].startswith('--')]
    indices = [i for i,t in enumerate(tokens) if t[0]=='BuildablesCtldList' and
               i+1 < len(tokens) and tokens[i+1][0]=='=']
    if len(indices) != 1:
        raise ValueError('No unique BuildablesCtldList was found in this mission.')
    pos = indices[0]+2

    def take(expected=None):
        nonlocal pos
        if pos >= len(tokens) or (expected and tokens[pos][0] != expected):
            raise ValueError('Unsupported CTLD buildables syntax.')
        pos += 1
        return tokens[pos-1]

    start = take('{').end()
    items, spans = [], []
    while tokens[pos][0] != '}':
        take('{')
        row = {}
        while tokens[pos][0] != '}':
            key = take()[0]
            if key not in KEYS or key in row:
                raise ValueError('Unknown or repeated CTLD field.')
            take('=')
            row[key] = take()
            if tokens[pos][0] != '}':
                take(',')
        take('}')
        if tokens[pos][0] != '}':
            take(',')
        if set(row) != set(KEYS):
            raise ValueError('Incomplete CTLD buildable.')
        name, template, crates, kg, stock = [row[k][0] for k in KEYS]
        if not all(s.startswith(('"',"'")) for s in (name,template)):
            raise ValueError('Expected literal CTLD names.')
        items.append(Item(unquote(name),unquote(template),int(crates),int(kg),
                          None if stock=='nil' else int(stock)))
        spans.append(row)
    return items, spans, start, take('}').start()


class Buildables:
    def __init__(self, source, database):
        self.units = {k for k, (side, domain, _) in database.items()
                      if side=='blue' and domain=='ground' and k.startswith('blue_')
                      and not k.startswith(('blue_ship_', 'blue_sub_'))}
        self.issue = ''
        try:
            self.original = read(source)[0]
        except (ValueError, IndexError) as e:
            self.original = []
            self.issue = f'Cannot edit this CTLD menu. {e} The original Lua will be kept.'
        self.reset()

    def reset(self):
        self.rows = self.original.copy()

    @property
    def changed(self):
        return self.rows != self.original

    def validate(self, rows):
        if self.issue:
            raise ValueError(self.issue)
        if len(rows) > LIMIT:
            raise ValueError('The CTLD menu allows up to eight buildables.')
        names = set()
        for item in rows:
            if (not isinstance(item.name, str) or not item.name.strip() or
                    any(ord(c)<32 for c in item.name)):
                raise ValueError('Enter a nonempty, single-line CTLD menu name.')
            key = item.name.strip().casefold()
            if key in names:
                raise ValueError('Give each CTLD menu entry a unique name.')
            names.add(key)
            if not isinstance(item.template, str) or item.template not in self.units:
                raise ValueError(f'Choose a Blue ground template from this mission for {item.name}.')
            for value, minimum in ((item.crates,1),(item.kg,0),(0 if item.stock is None else item.stock,0)):
                if type(value) is not int or not minimum <= value <= 2147483647:
                    raise ValueError('Invalid CTLD crate count, weight or stock.')

    def preset(self):
        return [asdict(item) for item in self.rows] if self.changed else None

    def from_preset(self, data):
        if data is None:
            return self.original.copy()
        if not isinstance(data,list) or len(data)>LIMIT:
            raise ValueError('CTLD presets must contain zero to eight entries.')
        try:
            rows = [Item(**d) for d in data]
        except TypeError as exc:
            raise ValueError('Invalid CTLD preset entry.') from exc
        self.validate(rows)
        return rows

    def render(self, source):
        if not self.changed:
            return source
        self.validate(self.rows)
        old, spans, a, b = read(source)
        if old != self.original:
            raise ValueError('The CTLD source changed. Reload the mission.')
        if len(old)==len(self.rows):
            # Keep original formatting and inline comments for field edits.
            edits=[]
            for before, after, fields in zip(old, self.rows, spans):
                for key, left, right in zip(KEYS,before.literals(),after.literals()):
                    if left!=right:
                        token=fields[key]
                        edits.append((token.start(),token.end(),right))
            return patches(source, edits)
        eol = '\r\n' if '\r\n' in source else '\n'
        lines = ['{' + ', '.join(k+' = '+v for k,v in zip(KEYS,item.literals())) + '},'
                 for item in self.rows]
        return source[:a]+eol+''.join(s+eol for s in lines)+source[b:]
