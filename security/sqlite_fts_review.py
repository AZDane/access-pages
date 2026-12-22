"""Bound the FTS5 finding to reviewed, image-matched application SQL.

This does not claim that SQLite is patched or that FTS5 is absent from it.
The policy separately pins the complete runtime and native inventories.
"""

import ast
from hashlib import sha256
from pathlib import Path
import re

SQL_COUNTS = {'activity.py': 27, 'verification.py': 25, 'guest_resources.py': 56,
              'upstream_cleanup.py': 6, 'layerv_broker.py': 7, 'schedules.py': 69,
              'wall_tablet.py': 4}
FORBIDDEN_SQL = re.compile(r'\b(fts[345]|virtual|match|highlight|snippet|bm25|load_extension|attach)\b', re.I)


def verify_sqlite_fts(runtime, native, root):
    if runtime['commands']['sqlite3'] is not None:
        raise ValueError('SQLite CLI requires FTS reassessment')
    consumers = [entry['path'] for entry in native if 'libsqlite3.so.0' in entry['needed']]
    if (len(consumers) != 1 or not consumers[0].startswith('/usr/lib/python3.15/lib-dynload/_sqlite3.')
            or not any(entry['path'] == '/usr/lib/libsqlite3.so.3.55.0' for entry in native)):
        raise ValueError('SQLite native consumer requires FTS reassessment')
    counts = {}
    for name, expected in runtime['application']['files'].items():
        path = Path(name)
        if path.parent == Path('/app'):
            source = root / path.name
        elif path.parent == Path('/usr/local/bin'):
            source = root / 'homeassistant-app' / path.name
        else:
            raise ValueError('Unreviewed packaged Python source location')
        raw = source.read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError('SQLite source review does not match packaged application')
        for node in ast.walk(ast.parse(raw)):
            modules = ([a.name for a in node.names] if isinstance(node, ast.Import)
                       else [node.module or ''] if isinstance(node, ast.ImportFrom) else [])
            if any(module.split('.')[0] in {'ctypes', 'cffi', 'apsw'} for module in modules):
                raise ValueError('Native SQL bridge requires FTS reassessment')
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr in {'load_extension', 'enable_load_extension', 'deserialize'}:
                raise ValueError('SQLite extension or imported database requires FTS reassessment')
            if node.func.attr not in {'execute', 'executemany', 'executescript'}:
                continue
            if (not node.args or not isinstance(node.args[0], ast.Constant)
                    or not isinstance(node.args[0].value, str)
                    or FORBIDDEN_SQL.search(node.args[0].value)):
                raise ValueError('Dynamic or FTS-capable SQL requires reassessment')
            counts[path.name] = counts.get(path.name, 0) + 1
    if counts != SQL_COUNTS:
        raise ValueError('SQLite application consumers changed; reassessment required')
