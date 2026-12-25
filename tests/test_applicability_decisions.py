"""Applicability cannot survive stale, changed, incomplete or transplanted proof."""

from copy import deepcopy
from datetime import datetime, timedelta
import json
from pathlib import Path
import tempfile
import unittest

from security.applicability_decisions import (
    GLIBC_FIXES, GLIBC_PACKAGES, GLIBC_RECIPE, GLIBC_SOURCE, REVIEWED_CVES,
    digest, verify, verify_expat_consumers, verify_glibc_fixes,
    verify_glibc_consumers, verify_qurl,
)
from security.advisory_scope import advisory_fingerprint
from security.sqlite_fts_review import SQL_COUNTS, verify_sqlite_fts


class ApplicabilityDecisionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.evidence = self.root / 'evidence'
        self.evidence.mkdir()
        self.image = 'sha256:' + 'a' * 64
        self.policy = json.loads(Path('packaging/minimal/applicability.json').read_text())
        self.now = datetime.fromisoformat(self.policy['reviewed_at']) + timedelta(hours=12)
        for name in self.policy['controls_sha256']:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'reviewed control')
            self.policy['controls_sha256'][name] = digest(path.read_bytes())
        files = {}
        for filename, count in {**{f'{i}.py': 0 for i in range(20)}, **SQL_COUNTS}.items():
            source = ('db.execute("SELECT 1")\n' * count).encode()
            (self.root / filename).write_bytes(source)
            files['/app/' + filename] = digest(source)
        runtime = {'schema': 1, 'architecture': 'amd64',
                   'application': {'files': files, 'imports': {name: [] for name in files},
                                   'calls': {name: [] for name in files}},
                   'qurl': {'sha256': 'c' * 64, 'function_count': 2000},
                   'commands': dict.fromkeys(('sqlite3', 'xmlwf', 'sh', 'bash', 'openssl')),
                   'library_and_config_sha256': {'ssl.py': 'd' * 64},
                   'glibc_provenance': {
                       name: {'sha256': 'd' * 64, 'components': sorted([
                           [name, '2.44-r38'], ['glibc-2.44.yaml', GLIBC_RECIPE],
                           ['gnutools/glibc', GLIBC_SOURCE]])} for name in GLIBC_PACKAGES},
                   'python_tls': {'default_ciphers': ['TLS_AES_256_GCM_SHA384']}}
        self.write('runtime.json', runtime)
        self.write('native.json', [
            {'path': '/usr/lib/libsqlite3.so.3.55.0', 'sha256': 'e' * 64, 'undefined': [], 'needed': []},
            {'path': '/usr/lib/python3.15/lib-dynload/_sqlite3.cpython-315-x86_64-linux-gnu.so',
             'sha256': 'e' * 64, 'undefined': [], 'needed': ['libsqlite3.so.0']},
            {'path': '/usr/lib/libc.so.6', 'sha256': 'e' * 64, 'undefined': [], 'needed': []},
            {'path': '/usr/lib/ld-linux-x86-64.so.2', 'sha256': 'd' * 64, 'undefined': [], 'needed': []},
            {'path': '/usr/lib/libexpat.so.1.14.0', 'sha256': 'e' * 64,
             'undefined': [], 'needed': []},
            {'path': '/usr/lib/python3.15/lib-dynload/pyexpat.cpython-315-x86_64-linux-gnu.so',
             'sha256': 'f' * 64, 'undefined': [], 'needed': ['libexpat.so.1']},
        ])
        inputs = {name: digest((self.evidence / name).read_bytes())
                  for name in ('runtime.json', 'native.json')}
        collectors = {}
        for name in ('collect_applicability.py', 'runtime_applicability.py', 'verify_unreachable.py'):
            path = self.root / 'security' / name
            path.write_bytes(b'reviewed collector')
            collectors[name] = digest(path.read_bytes())
        self.publisher = {f'CGA-test-{i}': {'id': f'CGA-test-{i}', 'upstream': [cve], 'affected': []}
                          for i, cve in enumerate(sorted(REVIEWED_CVES - GLIBC_FIXES))}
        for cve in GLIBC_FIXES:
            for package in GLIBC_PACKAGES:
                key = f'CGA-test-{package}-{cve}'
                self.publisher[key] = {'id': key, 'upstream': [cve],
                                       'affected': [{'package': {'name': package}}]}
        self.policy['architectures']['amd64'] = {
            'inputs_sha256': inputs, 'collector_sha256': collectors,
            'advisories': {key: {'cve': value['upstream'][0], 'sha256': advisory_fingerprint(value)}
                           for key, value in self.publisher.items()},
        }
        self.observed = {'schema': 1, 'complete': True, 'image_id': self.image,
                         'architecture': 'amd64', 'decision': 'observation_only',
                         'collected_at': self.now.isoformat(), 'inputs_sha256': inputs,
                         'collector_sha256': collectors}
        self.save()

    def write(self, name, value):
        (self.evidence / name).write_text(json.dumps(value))

    def save(self):
        (self.root / 'packaging/minimal/applicability.json').write_text(json.dumps(self.policy))
        self.write('evidence.json', self.observed)

    def check(self, **kwargs):
        return verify(self.image, 'amd64', self.evidence, self.publisher,
                      now=kwargs.get('now', self.now), root=self.root)

    def test_exact_review_covers_only_named_advisories(self):
        self.publisher['CGA-new'] = {'id': 'CGA-new', 'upstream': ['CVE-2026-999999']}
        decision = self.check()
        self.assertEqual(set(decision['cves']), REVIEWED_CVES)
        self.assertNotIn('CGA-new', decision['advisory_ids'])

    def test_expiry_is_exclusive_and_cannot_exceed_ninety_days(self):
        with self.assertRaises(ValueError):
            self.check(now=datetime.fromisoformat(self.policy['review_before']))
        self.policy['review_before'] = (self.now + timedelta(days=91)).isoformat()
        self.save()
        with self.assertRaises(ValueError):
            self.check()

    def test_transplanted_wrong_architecture_stale_future_and_incomplete_evidence_fail(self):
        original = deepcopy(self.observed)
        for field, value in (
            ('image_id', 'sha256:' + 'f' * 64), ('architecture', 'arm64'),
            ('complete', False), ('decision', 'approved'),
            ('collected_at', (self.now - timedelta(hours=25)).isoformat()),
            ('collected_at', (self.now + timedelta(seconds=1)).isoformat()),
        ):
            with self.subTest(field=field, value=value):
                self.observed = {**original, field: value}
                self.save()
                with self.assertRaises(ValueError):
                    self.check()

    def test_self_consistent_modified_evidence_still_requires_reassessment(self):
        for name in ('runtime.json', 'native.json'):
            with self.subTest(name=name):
                original = (self.evidence / name).read_bytes()
                (self.evidence / name).write_bytes(original + b' ')
                self.observed['inputs_sha256'][name] = digest(original + b' ')
                self.write('evidence.json', self.observed)
                with self.assertRaises(ValueError):
                    self.check()
                (self.evidence / name).write_bytes(original)
                self.observed['inputs_sha256'][name] = digest(original)

    def test_changed_or_missing_advisory_is_not_silently_accepted(self):
        for key in list(self.publisher):
            with self.subTest(advisory=key):
                original = deepcopy(self.publisher[key])
                self.publisher[key]['new_scope'] = 'expanded'
                with self.assertRaises(ValueError):
                    self.check()
                del self.publisher[key]
                with self.assertRaises(ValueError):
                    self.check()
                self.publisher[key] = original

    def test_unchanged_evidence_and_advisory_metadata_remain_valid(self):
        self.check()
        first = next(iter(self.publisher.values()))
        first['modified'] = '2026-12-01T00:00:00Z'
        first['references'] = [{'url': 'https://example.com/advisory'}]
        self.check()

    def test_changed_control_and_collector_fail(self):
        control = self.root / 'Dockerfile.ha-app'
        control.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.check()
        control.write_bytes(b'reviewed control')
        (self.root / 'security/runtime_applicability.py').write_bytes(b'changed')
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_control_and_decision_fail(self):
        control = self.policy['controls_sha256'].pop('packaging/minimal/apparmor.txt')
        self.save()
        with self.assertRaises(ValueError):
            self.check()
        self.policy['controls_sha256']['packaging/minimal/apparmor.txt'] = control
        self.policy['decisions'].pop(next(iter(REVIEWED_CVES)))
        self.save()
        with self.assertRaises(ValueError):
            self.check()

    def test_sqlite_fts_rejects_dynamic_sql_extensions_and_changed_consumers(self):
        runtime = json.loads((self.evidence / 'runtime.json').read_text())
        native = json.loads((self.evidence / 'native.json').read_text())
        verify_sqlite_fts(runtime, native, self.root)
        source = self.root / 'activity.py'
        original = source.read_bytes()
        cases = [b'db.execute("SELECT 1")', b'db.execute(user_sql)', b'db.execute("CREATE VIRTUAL TABLE x USING fts5(y)")',
                 b'db.execute("SELECT highlight(x,0) FROM x")', b'db.load_extension("module")',
                 b'db.deserialize(data)', b'import ctypes', b'db.execute("ATTACH DATABASE x AS y")']
        for bad in cases:
            with self.subTest(source=bad):
                source.write_bytes(original + bad)
                runtime['application']['files']['/app/activity.py'] = digest(source.read_bytes())
                with self.assertRaises(ValueError):
                    verify_sqlite_fts(runtime, native, self.root)
        source.write_bytes(original)
        runtime['application']['files']['/app/activity.py'] = digest(original)
        runtime['commands']['sqlite3'] = '/usr/bin/sqlite3'
        with self.assertRaises(ValueError):
            verify_sqlite_fts(runtime, native, self.root)
        runtime['commands']['sqlite3'] = None
        with self.assertRaises(ValueError):
            verify_sqlite_fts(runtime, native + [{'path': '/app/new', 'needed': ['libsqlite3.so.0']}], self.root)
        source.write_bytes(original + b'\n')
        with self.assertRaises(ValueError):
            verify_sqlite_fts(runtime, native, self.root)

    def test_fts_paths_rejected_with_unchanged_sql_counts_and_rebound_source(self):
        runtime = json.loads((self.evidence / 'runtime.json').read_text())
        native = json.loads((self.evidence / 'native.json').read_text())
        source = self.root / 'activity.py'
        original = source.read_bytes()
        for sql in (
            "CREATE VIRTUAL TABLE search USING fts5(body)",
            "SELECT rowid FROM search WHERE search MATCH 'prefix*'",
            "SELECT highlight(search, 0, '', '') FROM search",
            "CREATE VIRTUAL TABLE terms USING fts5vocab(search, 'row')",
        ):
            with self.subTest(sql=sql):
                source.write_bytes(original.replace(b'SELECT 1', sql.encode(), 1))
                runtime['application']['files']['/app/activity.py'] = digest(source.read_bytes())
                with self.assertRaisesRegex(ValueError, 'Dynamic or FTS-capable SQL'):
                    verify_sqlite_fts(runtime, native, self.root)

    def test_expat_review_rejects_new_xml_import_or_native_consumer(self):
        runtime = json.loads((self.evidence / 'runtime.json').read_text())
        native = json.loads((self.evidence / 'native.json').read_text())
        verify_expat_consumers(runtime, native)
        runtime['application']['imports']['/app/0.py'] = ['xml.etree.ElementTree']
        with self.assertRaises(ValueError):
            verify_expat_consumers(runtime, native)
        runtime['application']['imports']['/app/0.py'] = []
        native.append({'path': '/usr/local/bin/xml-consumer', 'needed': ['libexpat.so.1']})
        with self.assertRaises(ValueError):
            verify_expat_consumers(runtime, native)

    def test_expat_decisions_reject_rebound_xml_and_dynamic_import_paths(self):
        # Even a re-pinned source inventory cannot approve a new parser path.
        original = json.loads((self.evidence / 'runtime.json').read_text())
        for field, name in (
            ('imports', 'xml.parsers.expat'), ('imports', 'pyexpat'),
            ('calls', 'xml.parsers.expat.ParserCreate'),
            ('calls', 'pyexpat.ParserCreate'), ('calls', '__import__'),
            ('calls', 'importlib.import_module'),
        ):
            with self.subTest(field=field, name=name):
                runtime = deepcopy(original)
                runtime['application'][field]['/app/0.py'] = [name]
                self.write('runtime.json', runtime)
                new_hash = digest((self.evidence / 'runtime.json').read_bytes())
                self.observed['inputs_sha256']['runtime.json'] = new_hash
                self.policy['architectures']['amd64']['inputs_sha256']['runtime.json'] = new_hash
                self.save()
                with self.assertRaisesRegex(ValueError, 'XML'):
                    self.check()

    def test_vendor_fix_needs_every_glibc_component_and_matching_loader(self):
        runtime = json.loads((self.evidence / 'runtime.json').read_text())
        native = json.loads((self.evidence / 'native.json').read_text())
        with self.assertRaisesRegex(ValueError, 'native inventory'):
            verify_glibc_fixes(runtime, native, 'arm64')
        for name in GLIBC_PACKAGES:
            altered = deepcopy(runtime)
            altered['glibc_provenance'][name]['components'][-1][1] = 'different source'
            with self.assertRaisesRegex(ValueError, 'Unreviewed glibc'):
                verify_glibc_fixes(altered, native, 'amd64')
            del altered['glibc_provenance'][name]
            with self.assertRaisesRegex(ValueError, 'Incomplete glibc'):
                verify_glibc_fixes(altered, native, 'amd64')

    def test_glibc_records_cannot_be_dropped_or_reclassified(self):
        cve = 'CVE-2026-145112'
        self.policy['decisions'][cve]['disposition'] = 'unreachable'
        self.save()
        with self.assertRaisesRegex(ValueError, 'Unreviewed applicability'):
            self.check()
        self.policy['decisions'][cve]['disposition'] = 'vendor_fixed'
        del self.policy['architectures']['amd64']['advisories']['CGA-test-ld-linux-2.44-' + cve]
        self.save()
        with self.assertRaisesRegex(ValueError, 'Missing glibc'):
            self.check()

    def test_glibc_aliases_internal_entrypoints_and_loaded_forms_require_review(self):
        for symbol in ('__isoc23_vswscanf', '__nldbl_vfwscanf', 'rpmatch', 'advance',
                       'step', '__re_compile_pattern', 're_search_2', 'regexec',
                       'glob', 'glob64', 'globfree', '__glob64', '__globfree',
                       'iconv', 'iconv_open'):
            with self.subTest(symbol=symbol), self.assertRaises(ValueError):
                verify_glibc_consumers([{'path': '/new/consumer', 'needed': [],
                                        'undefined': [symbol]}])
        verify_glibc_consumers([{'path': '/usr/lib/libform.so.6.6', 'needed': [],
                                'undefined': ['regcomp', 'regexec']}])
        with self.assertRaises(ValueError):
            verify_glibc_consumers([{'path': '/new/consumer', 'undefined': [],
                                    'needed': ['libform.so.6']}])

    def test_unreferenced_cpp_iconv_import_must_stay_unreferenced(self):
        cpp = {'path': '/usr/lib/libstdc++.so.6.0.36', 'undefined':
               ['iconv', 'iconv_open', 'iconv_close'], 'needed': []}
        mpdec = {'path': '/usr/lib/libmpdec++.so.4.0.1', 'undefined': [],
                 'needed': ['libstdc++.so.6']}
        verify_glibc_consumers([cpp, mpdec])
        with self.assertRaises(ValueError):
            verify_glibc_consumers([cpp, mpdec, {'path': '/new/consumer',
                                   'undefined': [], 'needed': ['libmpdec++.so.4']}])
        with self.assertRaises(ValueError):
            verify_glibc_consumers([cpp, mpdec, {'path': '/new/consumer',
                                   'undefined': [], 'needed': ['libstdc++.so.6']}])


class QurlInventoryTests(unittest.TestCase):
    def setUp(self):
        self.report = {'Results': []}
        for path in ['usr/local/bin/qurl', 'app/third_party_licenses/qurl-4.11.2-linux-amd64.spdx.json',
                     'app/third_party_licenses/qurl-4.11.2-linux-arm64.spdx.json']:
            version = 'v4.11.2' if path.endswith('/qurl') else 'v1.8.1-0.20261219090131-893c572fcac3'
            packages = {'stdlib': 'v1.27.5', 'github.com/layervai/qurl-connector': 'v0.14.13',
                        'golang.org/x/net': 'v0.64.0', 'github.com/layervai/qurl-integrations': version}
            self.report['Results'].append({'Type': 'gobinary', 'Target': path,
                'Packages': [{'Name': k, 'Version': v} for k, v in packages.items()]})

    def test_requires_both_inventories_and_executable(self):
        self.assertEqual(verify_qurl(self.report)['version'], '4.11.2')
        for index in range(3):
            for change in ('missing', 'duplicate', 'downgrade', 'wrong_type', 'mismatch', 'wrong_release'):
                with self.subTest(index=index, change=change), self.assertRaises(ValueError):
                    report = deepcopy(self.report)
                    rows = report['Results']
                    row = rows[index]
                    if change == 'missing':
                        rows.pop(index)
                    elif change == 'duplicate':
                        rows.append(row)
                    elif change == 'downgrade':
                        row['Packages'][0]['Version'] = 'v1.26.11'
                    elif change == 'wrong_type':
                        row['Type'] = 'unknown'
                    elif change == 'wrong_release':
                        row['Packages'][-1]['Version'] = 'v4.2.0'
                    else:
                        row['Packages'].append({'Name': 'extra', 'Version': 'v1'})
                    verify_qurl(report)


if __name__ == '__main__':
    unittest.main()
