"""Read-only checks for known TTI runtime issues. Never run mission code."""
from collections import Counter
import re

from tti.core import TOKEN, fields
from tti.operations import member


def code(source):
    # Keep line boundaries, masking quoted data, comments and long strings.
    return TOKEN.sub(lambda m: m[0] if m[0] in ('{', '}') else '\n' * m[0].count('\n') + ' ', source)


def duplicate_groups(source):
    """Only numbered TTI_AirGroup entries in the same SpawnTemps table collide."""
    clean = code(source)
    for match in re.finditer(r'(?m)^\s*local\s+(SpawnTemps\w+)\s*=\s*\{', clean):
        depth = 1
        seen = set()
        for token in GROUP_TOKENS.finditer(clean, match.end()):
            if token[0] == '{':
                depth += 1
            elif token[0] == '}':
                depth -= 1
                if depth == 0:
                    break
            elif depth == 1:
                index = int(token[1])
                if index in seen:
                    yield match[1], index
                seen.add(index)


GROUP_TOKENS = re.compile(r'[{}]|\[\s*(\d+)\s*\]\s*=\s*TTI_AirGroup\s*\(')


def revision_conflict(path, metadata):
    tag = re.search(r'(?i)(?:^|[_ .-])test[_ .-]*v(\d{1,8})(?!\d)', path.stem)
    if tag and metadata.status == 'TEST' and int(tag[1]) != metadata.revision:
        return (f'Filename says TEST v{tag[1]}. Mission Settings.lua declares TEST v{metadata.revision}. '
                'The embedded declaration controls compatibility. Verify tti_mission_revision before release.')
    return ''


def runtime_checks(archive, ai_sources):
    def read(name):
        path = member(archive, name)
        return code(archive.read(path).decode('utf-8-sig', errors='replace')) if path else ''

    findings = []
    triggers = read('Trigger List SP.lua')
    if re.search(r'(?m)^\s*tti_enableMissionZonePersistence\s*=\s*true\b', triggers):
        findings.append('Trigger List SP.lua forces persistence on even when Mission Settings turns it off.')
    if ('airbase_anti_air_spawn_2' in triggers and
            re.search(r'if\s+enable_friendly_airbase_aa_1\s*==\s*true\s+then\s+airbase_anti_air_spawn_2\s*=', triggers)):
        findings.append('Airbase defense 2 uses switch 1 in Trigger List SP.lua. Update the mission for independent switches.')
    if re.match(r'\s*ewr_scriptEnabled\s*=\s*true\b', read('EWRS_TTI_SP.lua')):
        findings.append('EWRS_TTI_SP.lua forces EWR on. The master switch cannot turn it off in this copy. The attention sound setting is separate.')
    if re.search(r'function\s+a2a_helo_start\s*\(\s*\)\s*[^\n]*\s*:InitGrouping\(a2aNormMaxGroupSize\)', read('Air Missions.lua')):
        findings.append('Air Missions.lua uses the normal fighter group size for helicopters.')
    for path, source in ai_sources.items():
        for table, index in duplicate_groups(source):
            findings.append(f'{table}[{index}] is assigned twice. Lua keeps only the last group. Update {path.rsplit("/",1)[-1]}.')
        if re.search(r'\btanker_k135_slow_livery_id\b', code(source)):
            findings.append('The slow KC-135 uses an incorrect livery variable in the aircraft database.')
    return findings


def missing_templates(scripts, database):
    return Counter(f.key for script in scripts.values() for f in fields(script)
                   if f.kind == 'pool' and f.value == 'true' and f.key not in database)


def notices(model):
    messages = list(model.runtime_findings)
    if model.revision_warning:
        messages.insert(0, model.revision_warning)
    for key, count in sorted(missing_templates(model.edited(), model.database).items()):
        messages.append(f'{key} is missing from the mission database (active references: {count}).')
    return messages
