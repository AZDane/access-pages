"""A local backport must never become an unbound vulnerability suppression."""

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from unittest.mock import patch

from security.advisory_scope import advisory_fingerprint
from security.backport_evidence import PATCHED_IDS, PATCHED_PUBLISHER_SHA256, PATCHED_PUBLISHER_PRE_CLOSURE_SHA256, ROOT, VENDOR_FIXED_HTTP_SHA256, verify
from security.check_runtime_advisories import EXPECTED
from security.runtime_backports import VENDOR_FIXED_IMAP_SHA256

NOW = datetime(2026, 12, 19, 18, tzinfo=timezone.utc)
IMAGE = 'sha256:' + 'a' * 64


class BackportEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        raw = (ROOT / 'packaging/minimal/patches/manifest.json').read_bytes()
        manifest = json.loads(raw)
        self.inventory = {'runtime_backports': {'manifest': manifest,
            'manifest_sha256': hashlib.sha256(raw).hexdigest()},
            'files': {'/usr/lib/python3.15/imaplib.py': VENDOR_FIXED_IMAP_SHA256,
                      '/usr/lib/python3.15/http/client.py': VENDOR_FIXED_HTTP_SHA256}}
        self.observations = {'schema': 1, 'machine': 'x86_64', 'python': '3.15.3',
            'checks': dict.fromkeys(EXPECTED, True), 'http_length_consistency': True,
            'library_sha256': {'imaplib': VENDOR_FIXED_IMAP_SHA256,
                               'http.client': VENDOR_FIXED_HTTP_SHA256}}
        self.decision = {'image_id': IMAGE, 'architecture': 'amd64', 'complete': True,
            'promotion_allowed': True, 'failed_checks': [], 'collected_at': NOW.isoformat(),
            'probe_sha256': hashlib.sha256((ROOT / 'tests/packaged_advisory_observations.py').read_bytes()).hexdigest()}
        self.publisher = {key: {'id': key, 'upstream': [cve],
            'affected': [{'package': {'name': 'python-3.15'}}]}
            for key, cve in PATCHED_IDS['amd64'].items()}
        self.write_evidence()

    def write_evidence(self):
        raw = json.dumps(self.observations).encode()
        (self.directory / 'observations.json').write_bytes(raw)
        self.decision['observations_sha256'] = hashlib.sha256(raw).hexdigest()
        (self.directory / 'evidence.json').write_text(json.dumps(self.decision))

    def verify(self, **changes):
        args = dict(inventory=self.inventory, image_id=IMAGE, architecture='amd64',
                    runtime_directory=self.directory, publisher=self.publisher, now=NOW)
        args.update(changes)
        reviewed = {key: advisory_fingerprint(value)
                    for key, value in self.publisher.items() if key in PATCHED_IDS['amd64']}
        with patch.dict(PATCHED_PUBLISHER_SHA256['amd64'], reviewed):
            return verify(**args)

    def test_only_exact_reviewed_advisories_are_recognized(self):
        self.publisher['CGA-other'] = {'upstream': ['CVE-unrelated']}
        self.assertEqual(self.verify()['advisory_ids'], sorted(PATCHED_IDS['amd64']))

    def test_different_image_and_architecture_cannot_reuse_proof(self):
        for changes in ({'image_id': 'sha256:' + 'b' * 64}, {'architecture': 'arm64'}):
            with self.assertRaises(ValueError):
                self.verify(**changes)

    def test_failed_missing_and_stale_evidence_blocks(self):
        for key, value in (('complete', False), ('promotion_allowed', False),
                           ('failed_checks', ['http.invalid']),
                           ('collected_at', '2026-11-18T00:00:00+00:00'),
                           ('collected_at', '2026-11-20T00:00:00+00:00'),
                           ('probe_sha256', '0' * 64)):
            with self.subTest(key=key):
                original = self.decision[key]
                self.decision[key] = value
                self.write_evidence()
                with self.assertRaises(ValueError):
                    self.verify()
                self.decision[key] = original
        (self.directory / 'observations.json').unlink()
        with self.assertRaises(FileNotFoundError):
            self.verify()

    def test_installed_hash_and_actual_probe_cannot_disagree(self):
        for module in ('http.client', 'imaplib'):
            original = self.observations['library_sha256'][module]
            self.observations['library_sha256'][module] = '0' * 64
            self.write_evidence()
            with self.assertRaises(ValueError):
                self.verify()
            self.observations['library_sha256'][module] = original
        self.observations['checks']['http.reject_chunk.+1'] = False
        self.write_evidence()
        with self.assertRaises(ValueError):
            self.verify()

    def test_conflicting_lengths_need_independent_runtime_proof(self):
        del self.observations['http_length_consistency']
        self.write_evidence()
        with self.assertRaisesRegex(ValueError, 'Content-Length'):
            self.verify()
        for invalid in (False, 'true', 1, None):
            self.observations['http_length_consistency'] = invalid
            self.write_evidence()
            with self.assertRaisesRegex(ValueError, 'Content-Length'):
                self.verify()

    def test_publisher_scope_changes_require_new_review(self):
        for key in self.publisher:
            altered = deepcopy(self.publisher)
            altered[key]['upstream'].append('CVE-2026-999999')
            with self.assertRaises(ValueError):
                self.verify(publisher=altered)
            altered = deepcopy(self.publisher)
            altered[key]['modified'] = 'new publisher metadata'
            self.verify(publisher=altered)
            altered = deepcopy(self.publisher)
            altered[key]['affected'][0]['package']['name'] = 'different-package'
            with self.assertRaises(ValueError):
                self.verify(publisher=altered)

    def test_only_reviewed_preclosure_and_closure_records_are_accepted(self):
        advisory_id = 'CGA-p76g-c237-jqf3'
        closed = deepcopy(self.publisher)
        closed[advisory_id]['affected'][0]['ranges'] = [
            {'type': 'ECOSYSTEM', 'events': [{'introduced': '0'}, {'fixed': 'reviewed-version'}]}]
        current = {key: advisory_fingerprint(value) for key, value in closed.items()}
        previous = {advisory_id: advisory_fingerprint(self.publisher[advisory_id])}
        with patch.dict(PATCHED_PUBLISHER_SHA256['amd64'], current), patch.dict(
                PATCHED_PUBLISHER_PRE_CLOSURE_SHA256['amd64'], previous, clear=True):
            for records in (self.publisher, closed):
                result = verify(self.inventory, IMAGE, 'amd64', self.directory, records, now=NOW)
                self.assertEqual(result['advisory_ids'], sorted(PATCHED_IDS['amd64']))
            closed[advisory_id]['affected'][0]['ranges'][0]['events'][1]['fixed'] = 'unreviewed-version'
            with self.assertRaisesRegex(ValueError, 'publisher advisory changed'):
                verify(self.inventory, IMAGE, 'amd64', self.directory, closed, now=NOW)

    def test_closed_fix_still_requires_original_publisher_record(self):
        del self.publisher['CGA-p76g-c237-jqf3']
        with self.assertRaisesRegex(ValueError, 'Missing original publisher record'):
            self.verify()

    def test_retained_imap_closure_requires_exact_reviewed_scope_on_both_architectures(self):
        for architecture, machine, advisory_id in (
                ('amd64', 'x86_64', 'CGA-m8px-jh69-pj3g'),
                ('arm64', 'aarch64', 'CGA-6xgj-68hx-crr2')):
            record = json.loads((ROOT / 'tests/fixtures/publisher-2026-12-22' /
                                 (advisory_id + '.json')).read_text())
            self.assertEqual(advisory_fingerprint(record),
                             PATCHED_PUBLISHER_SHA256[architecture][advisory_id])
            records = {key: {'id': key, 'upstream': [cve],
                            'affected': [{'package': {'name': 'python-3.15'}}]}
                       for key, cve in PATCHED_IDS[architecture].items()}
            records[advisory_id] = record
            self.decision['architecture'] = architecture
            self.observations['machine'] = machine
            self.write_evidence()
            other_records = {key: advisory_fingerprint(value) for key, value in records.items()
                             if key != advisory_id}
            with patch.dict(PATCHED_PUBLISHER_SHA256[architecture], other_records):
                verify(self.inventory, IMAGE, architecture, self.directory, records, now=NOW)
                previous = deepcopy(record)
                for affected in previous['affected']:
                    affected['ranges'][0]['events'] = [{'introduced': '0'}]
                    for component in affected['ecosystem_specific']['components']:
                        component['latest_event_status'] = 'unfixed'
                self.assertEqual(advisory_fingerprint(previous),
                                 PATCHED_PUBLISHER_PRE_CLOSURE_SHA256[architecture][advisory_id])
                verify(self.inventory, IMAGE, architecture, self.directory,
                       {**records, advisory_id: previous}, now=NOW)
                changed = deepcopy(record)
                changed['affected'][0]['ranges'][0]['events'][1]['fixed'] = 'unreviewed-version'
                with self.assertRaisesRegex(ValueError, 'publisher advisory changed'):
                    verify(self.inventory, IMAGE, architecture, self.directory,
                           {**records, advisory_id: changed}, now=NOW)

    def test_expired_or_modified_manifest_is_not_a_resolution(self):
        with self.assertRaises(ValueError):
            self.verify(now=datetime(2027, 2, 26, tzinfo=timezone.utc))
        self.inventory['runtime_backports']['manifest']['owner'] = 'unreviewed'
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == '__main__':
    unittest.main()
