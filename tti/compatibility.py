"""Offline TTI compatibility contract and version comparisons."""
from dataclasses import dataclass
import re

VERSION = '0.20i'
FORMATS = (1,)
KEYS = ('tti_mission_version','tti_mission_status','tti_mission_revision',
        'tti_configurator_min_version','tti_configurator_format')
SETTINGS = 'Mission Settings.lua'
VERSION_RX = re.compile(r'v?(\d{1,6})\.(\d{1,6})(?:\.(\d{1,6}))?([a-z]?)',re.I)


def version_key(value):
    m=VERSION_RX.fullmatch(value) if isinstance(value,str) else None
    if not m:
        raise ValueError('Invalid TTI version')
    return int(m[1]),int(m[2]),int(m[3] or 0),m[4].lower()


@dataclass(frozen=True)
class Compatibility:
    state: str
    detail: str
    version: str = ''
    status: str = ''
    revision: int = 0
    minimum: str = ''
    schema: int = 0

    @property
    def build(self):
        if not self.version:
            return ''
        suffix=f'TEST v{self.revision}' if self.status=='TEST' else 'Release'
        return f'v{self.version}  •  {suffix}'

    @property
    def blocked(self):
        return self.state in ('Update configurator','Update mission','Invalid metadata')


def inspect(source):
    # Only read simple top-level assignments. Ignore comments and quoted Lua chunks.
    from tti.core import TOKEN
    clean=TOKEN.sub(lambda m: ('\n'*m[0].count('\n') if m[0].startswith('--') else
                    '<chunk>' if '\n' in m[0] or m[0].startswith('[[') else m[0]),source)
    values={}
    invalid=Compatibility('Invalid metadata','Check the five TTI version fields in Mission Settings.lua.')
    for line in clean.splitlines():
        match=re.fullmatch(r'\s*(\w+)\s*=\s*(.*?)\s*',line)
        if not match or match[1] not in KEYS:
            continue
        k,v=match.groups()
        if k in values:
            return invalid
        # Release missions may omit the revision number with an empty string.
        # TEST builds still require a positive revision below.
        if k == KEYS[2] and v == '""':
            values[k] = 0
        elif k in (KEYS[2],KEYS[4]):
            if not re.fullmatch('[0-9]{1,8}',v):
                return invalid
            values[k]=int(v)
        elif re.fullmatch(r'"[a-zA-Z0-9.]+"',v):
            values[k]=v[1:-1]
        else:
            return invalid
    if not values:
        return Compatibility('Unverified','This mission has no compatibility declaration. Existing structural checks still apply.')
    if len(values)!=len(KEYS):
        return invalid
    version,status,revision,minimum,schema=(values[k] for k in KEYS)
    try:
        version_key(version)
        old=version_key(VERSION)<version_key(minimum)
    except ValueError:
        return invalid
    if status not in ('RELEASE','TEST') or (status=='TEST' and not revision):
        return invalid
    version=version.lstrip('vV')
    minimum=minimum.lstrip('vV')
    detail=f'Requires configurator v{minimum} or later  •  Format {schema}'
    if old or schema>max(FORMATS):
        state='Update configurator'
    elif schema not in FORMATS:
        state='Update mission'
    elif status=='TEST':
        state='Compatible test build'
    else:
        state='Compatible'
    return Compatibility(state,detail,version,status,revision,minimum,schema)


def updates(data,mission,release=None):
    """Compare like channels. Never treat a test revision as a public release."""
    messages=[]
    def compare(name,latest,current):
        delta=version_key(latest),version_key(current)
        result='Update available' if delta[0]>delta[1] else 'Up to date' if delta[0]==delta[1] else 'Local build is newer'
        messages.append(f'{name} v{latest.lstrip("vV")}  •  {result}')
    if release:
        compare('GitHub release',release,VERSION)
    if not data:
        return messages+['TTI version manifest unavailable.']
    if not mission or not mission.version:
        messages.append('Open a versioned mission to compare TTI builds.')
        return messages
    stable=data.get('mission_release')
    if stable:
        if mission.status=='TEST' and version_key(stable)==version_key(mission.version):
            messages.append(f'TTI v{stable} is now released.')
        else:
            compare('TTI release',stable,mission.version)
    else:
        messages.append('No public mission release listed in the manifest.')
    test=data.get('mission_test')
    if test and mission.status=='TEST':
        v,r=test['version'],test['revision']
        if type(r) is not int or r<1:
            raise ValueError('Invalid test revision')
        latest=(version_key(v),r)
        local=(version_key(mission.version),mission.revision)
        note='Newer test available' if latest>local else 'Same test build' if latest==local else 'Local test is newer'
        messages.append(f'TTI v{v} TEST v{r}  •  {note}')
    return messages
