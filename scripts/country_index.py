"""Rebuild the offline DCS availability index from a pydcs dcs/ source folder."""
import ast
import json
import re
import sys
from collections import defaultdict
from pathlib import Path


def extract(folder):
    types = {}
    for name in ('planes', 'ships', 'helicopters', 'vehicles'):
        source = (folder / (name+'.py')).read_text(encoding='utf8')
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ClassDef):
                for line in node.body:
                    if isinstance(line, ast.Assign) and getattr(line.targets[0], 'id', '') == 'id':
                        types[name, node.name] = ast.literal_eval(line.value)
    result = defaultdict(set)
    names = {'UK':'United Kingdom', 'USA':'United States', 'Turkey':'Türkiye',
             'The Netherlands':'Netherlands', 'USSR':'Soviet Union'}
    for line in (folder/'countries.py').read_text(encoding='utf8').splitlines():
        if line.startswith('    name = '):
            country = ast.literal_eval(line.split('=', 1)[1].strip())
        match = re.search(r' = (planes|ships|helicopters|vehicles)\.(?:\w+\.)?(\w+)$', line)
        if match and not country.startswith('Combined Joint Task Forces'):
            typ = types.get(match.groups())
            if typ:
                result[typ].add(names.get(country, country))
    return {key:sorted(value) for key,value in sorted(result.items())}


if __name__ == '__main__':
    path = Path(__file__).resolve().parents[1]/'assets/reference/unit-countries.json'
    path.write_text(json.dumps(extract(Path(sys.argv[1])), ensure_ascii=False, indent=1)+'\n', encoding='utf8')
