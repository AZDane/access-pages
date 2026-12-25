"""Verify bounded candidate applicability reviews without filtering raw findings.

The owner adopts these proposed assessments through the protected PR workflow.
Vendor fixes require separate package and upstream source evidence.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re

try:
    from .sqlite_fts_review import verify_sqlite_fts
    from .collect_applicability import validate_runtime
    from .advisory_scope import advisory_fingerprint
except ImportError:
    from sqlite_fts_review import verify_sqlite_fts
    from collect_applicability import validate_runtime
    from advisory_scope import advisory_fingerprint

ROOT = Path(__file__).resolve().parents[1]
GLIBC_FIXES = {'CVE-2026-145112', 'CVE-2026-146837'}
GLIBC_PACKAGES = {'glibc-2.44', 'glibc-2.44-locale-posix', 'ld-linux-2.44'}
GLIBC_SOURCE = 'ee48e27846ae649d15d995b2acd74449ee697138'
GLIBC_RECIPE = '90dac8124b4045b40fd63e3cbd7ea5e506cd8d5b'
REVIEWED_CVES = GLIBC_FIXES | {'CVE-2026-16052', 'CVE-2026-19552',
                 'CVE-2026-137951', 'CVE-2026-137992', 'CVE-2026-139881',
                 'CVE-2026-115456', 'CVE-2026-125709',
                 'CVE-2026-141595', 'CVE-2026-141596', 'CVE-2026-152923',
                 'CVE-2026-154165', 'CVE-2026-154739', 'CVE-2026-154740',
                 'CVE-2026-154741', 'CVE-2026-154742'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(data):
    return digest(json.dumps(data, sort_keys=True, separators=(',', ':')).encode())


def verify_glibc_fixes(runtime, native, architecture):
    # Full SPDX and ELF identities are also covered by the architecture-specific
    # runtime.json and native.json pins. Never infer a fix from an APK version.
    sources = runtime.get('glibc_provenance', {})
    if set(sources) != GLIBC_PACKAGES:
        raise ValueError('Incomplete glibc provenance')
    for package, info in sources.items():
        expected = sorted([[package, '2.44-r38'], ['glibc-2.44.yaml', GLIBC_RECIPE],
                           ['gnutools/glibc', GLIBC_SOURCE]])
        if info.get('components') != expected or not re.fullmatch('[0-9a-f]{64}', info.get('sha256', '')):
            raise ValueError('Unreviewed glibc package, recipe or source')
    loader = {'amd64': 'ld-linux-x86-64.so.2', 'arm64': 'ld-linux-aarch64.so.1'}[architecture]
    if not {'/usr/lib/libc.so.6', '/usr/lib/' + loader} <= {entry['path'] for entry in native}:
        raise ValueError('Missing glibc native inventory')


def verify_glibc_consumers(native):
    # The source review also follows internal rpmatch/legacy regexp callers.
    # The complete native inventory is separately pinned, including providers.
    regex = re.compile(r'(regcomp|regexec|re_compile|re_search|re_match|re_comp|re_exec)')
    needed_by = {}
    for entry in native:
        for library in entry['needed']:
            needed_by.setdefault(library, set()).add(entry['path'])
    if needed_by.get('libmpdec++.so.4') or needed_by.get('libstdc++.so.6', set()) - {
            '/usr/lib/libmpdec++.so.4.0.1'}:
        raise ValueError('C++ iconv dependency closure changed')
    for entry in native:
        if any('wscanf' in symbol for symbol in entry['undefined']):
            raise ValueError('Wide scanf consumer requires reassessment')
        for symbol in entry['undefined']:
            if regex.search(symbol) or symbol in {'rpmatch', 'step', 'advance'}:
                if (entry['path'] not in {'/usr/lib/libform.so.6.6', '/usr/lib/libformw.so.6.6'}
                        or symbol not in {'regcomp', 'regexec'}):
                    raise ValueError('glibc regex consumer requires reassessment')
        if any('libform' in library for library in entry['needed']):
            raise ValueError('Loaded form library requires reassessment')
        symbols = set(entry['undefined'])
        if symbols & {'glob', 'glob64', 'globfree', 'globfree64',
                      '__glob', '__glob64', '__globfree', '__globfree64'}:
            raise ValueError('glibc glob consumer requires reassessment')
        iconv = symbols & {'iconv', 'iconv_open', 'iconv_close', 'iconv_open_into'}
        if iconv and (entry['path'] != '/usr/lib/libstdc++.so.6.0.36'
                      or iconv != {'iconv', 'iconv_open', 'iconv_close'}):
            raise ValueError('glibc iconv consumer requires reassessment')


def verify_expat_consumers(runtime, native):
    """Require the reviewed image to have no application path into libexpat."""
    application = runtime['application']
    files = set(application['files'])
    if (len(files) < 20 or set(application['imports']) != files
            or set(application['calls']) != files):
        raise ValueError('Incomplete application XML consumer review')
    for names in application['imports'].values():
        if any(name == 'xml' or name.startswith('xml.') or name == 'pyexpat'
               for name in names):
            raise ValueError('Application imports an XML parser')
    for names in application['calls'].values():
        if any(name in {'__import__', 'eval', 'exec', 'import_module',
                        'importlib.import_module', 'run_module', 'run_path',
                        'runpy.run_module', 'runpy.run_path'}
               or name.startswith(('xml.', 'pyexpat.')) for name in names):
            raise ValueError('Application XML or dynamic import path requires reassessment')
    expat_users = {entry['path'] for entry in native
                   if 'libexpat.so.1' in entry['needed']}
    if (len(expat_users) != 1 or not next(iter(expat_users)).startswith(
            '/usr/lib/python3.15/lib-dynload/pyexpat.')):
        raise ValueError('Unreviewed native libexpat consumer')
    if not any(entry['path'].startswith('/usr/lib/libexpat.so.1.') for entry in native):
        raise ValueError('Missing libexpat inventory')


def verify_qurl(report):
    """Require the signed release's executable and both matching SPDX inventories.

    No 4.2.0 finding or package-absence decision carries over. Trivy records the
    root module by the release tag in the executable and by commit in SPDX.
    """
    executable = 'usr/local/bin/qurl'
    targets = {executable, 'app/third_party_licenses/qurl-4.11.2-linux-amd64.spdx.json',
               'app/third_party_licenses/qurl-4.11.2-linux-arm64.spdx.json'}
    expected = {'stdlib': '1.27.5', 'github.com/layervai/qurl-connector': '0.14.13',
                'golang.org/x/net': '0.64.0'}
    inventories = {}
    for row in report['Results']:
        target = row.get('Target', '').lstrip('/')
        if target not in targets:
            continue
        if row.get('Type') != 'gobinary' or target in inventories:
            raise ValueError('Unexpected or duplicate qURL scan')
        modules = {p['Name']: p['Version'].removeprefix('v') for p in row['Packages']}
        if len(modules) != len(row['Packages']) or not expected.items() <= modules.items():
            raise ValueError('Missing or stale qURL dependencies')
        version = '4.11.2' if target == executable else '1.8.1-0.20261219090131-893c572fcac3'
        if modules.pop('github.com/layervai/qurl-integrations', None) != version:
            raise ValueError('Wrong qURL build')
        inventories[target] = modules
    if set(inventories) != targets or any(m != inventories[executable] for m in inventories.values()):
        raise ValueError('Missing or mismatched qURL scan inventory')
    return {'version': '4.11.2', 'targets': sorted(targets), 'module_count': len(inventories[executable])}


def verify(image_id, architecture, directory, publisher, *, now=None, root=ROOT):
    now = now or datetime.now(timezone.utc)
    raw_policy = (root / 'packaging/minimal/applicability.json').read_bytes()
    policy = json.loads(raw_policy)
    reviewed = datetime.fromisoformat(policy['reviewed_at'])
    expires = datetime.fromisoformat(policy['review_before'])
    if (policy['schema'] != 1 or not policy['owner']
            or reviewed.utcoffset() != timedelta(0) or expires.utcoffset() != timedelta(0)
            or not reviewed <= now < expires or expires - reviewed > timedelta(days=90)
            or set(policy['architectures']) != {'amd64', 'arm64'}):
        raise ValueError('Invalid, future or expired applicability review')
    decisions = policy['decisions']
    if set(decisions) != REVIEWED_CVES or any(
            row['disposition'] not in ({'vendor_fixed'} if cve in GLIBC_FIXES
                                       else {'component_absent', 'unreachable'}) or not row['reason']
            for cve, row in decisions.items()):
        raise ValueError('Unreviewed applicability decision set')
    for name, expected in policy['controls_sha256'].items():
        path = Path(name)
        if path.is_absolute() or '..' in path.parts or digest((root / path).read_bytes()) != expected:
            raise ValueError('Applicability control/source review changed')
    required = {'Dockerfile.ha-app', 'homeassistant-app/apparmor.txt',
                '.dockerignore', 'packaging/minimal/prepare.py',
                'packaging/minimal/apparmor.txt', 'security/runtime_backports.py',
                'packaging/minimal/patches/manifest.json', 'security/sqlite_fts_review.py'}
    if not required <= set(policy['controls_sha256']):
        raise ValueError('Missing applicability controls')
    observed = json.loads((directory / 'evidence.json').read_text())
    observed_at = datetime.fromisoformat(observed['collected_at'])
    if (observed['schema'] != 1 or observed['complete'] is not True
            or observed['image_id'] != image_id or observed['architecture'] != architecture
            or observed['decision'] != 'observation_only'
            or observed_at.tzinfo is None or not now - timedelta(hours=24) <= observed_at <= now):
        raise ValueError('Missing fresh applicability evidence for this exact image')
    expected = policy['architectures'][architecture]
    if set(observed['inputs_sha256']) != {'runtime.json', 'native.json'}:
        raise ValueError('Incomplete applicability inputs')
    for name in ('runtime.json', 'native.json'):
        actual = digest((directory / name).read_bytes())
        if actual != observed['inputs_sha256'][name] or actual != expected['inputs_sha256'][name]:
            raise ValueError('Reviewed runtime, native binaries or application changed')
    runtime = json.loads((directory / 'runtime.json').read_text())
    native = json.loads((directory / 'native.json').read_text())
    validate_runtime(runtime, architecture)
    verify_glibc_fixes(runtime, native, architecture)
    verify_glibc_consumers(native)
    verify_expat_consumers(runtime, native)
    verify_sqlite_fts(runtime, native, root)
    collectors = {'collect_applicability.py', 'runtime_applicability.py', 'verify_unreachable.py'}
    if set(observed['collector_sha256']) != collectors:
        raise ValueError('Incomplete collector provenance')
    for name in collectors:
        actual = digest((root / 'security' / name).read_bytes())
        if actual != observed['collector_sha256'][name] or actual != expected['collector_sha256'][name]:
            raise ValueError('Applicability collector changed')
    covered, cves = [], set()
    glibc_packages = {cve: set() for cve in GLIBC_FIXES}
    for advisory_id, reviewed_advisory in expected['advisories'].items():
        record = publisher.get(advisory_id)
        if record is None or advisory_fingerprint(record) != reviewed_advisory['sha256']:
            raise ValueError('Publisher advisory changed or disappeared; reassess')
        cve = reviewed_advisory['cve']
        upstream_cves = {value for value in record.get('upstream', []) if value.startswith('CVE-')}
        if record['id'] != advisory_id or upstream_cves != {cve} or cve not in REVIEWED_CVES:
            raise ValueError('Applicability advisory scope mismatch')
        if cve in GLIBC_FIXES:
            packages = {item['package']['name'] for item in record['affected']}
            if len(packages) != 1 or not packages <= GLIBC_PACKAGES or packages & glibc_packages[cve]:
                raise ValueError('Unexpected glibc advisory scope')
            glibc_packages[cve].update(packages)
        covered.append(advisory_id)
        cves.add(cve)
    if any(packages != GLIBC_PACKAGES for packages in glibc_packages.values()):
        raise ValueError('Missing glibc package advisory')
    if cves != REVIEWED_CVES:
        raise ValueError('Incomplete reviewed advisory set')
    return {'advisory_ids': sorted(covered), 'cves': sorted(cves), 'decisions': decisions,
            'policy_sha256': digest(raw_policy), 'review_before': policy['review_before'],
            'evidence_sha256': digest((directory / 'evidence.json').read_bytes())}
