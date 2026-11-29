"""Advisory metadata can drift; changes to the exposure decision cannot."""

from copy import deepcopy
import unittest

from security.advisory_scope import advisory_fingerprint, finding_fingerprint


class AdvisoryScopeTests(unittest.TestCase):
    def setUp(self):
        self.record = {
            'id': 'CGA-reviewed', 'upstream': ['CVE-reviewed'],
            'affected': [{'package': {'name': 'python-3.15'}, 'ranges': [
                {'type': 'ECOSYSTEM', 'events': [{'introduced': '0'}, {'fixed': '3.15.3'}]}]}],
            'severity': [{'type': 'CVSS_V4', 'score':
                          'CVSS:4.0/AV:L/AC:H/AT:N/PR:L/UI:P/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N'}],
        }

    def test_administrative_metadata_is_non_material(self):
        altered = deepcopy(self.record)
        altered.update(modified='2026-12-01', references=[{'url': 'https://example.com'}],
                       credits=[{'name': 'researcher'}], database_specific={'url': 'https://example.com'})
        self.assertEqual(advisory_fingerprint(self.record), advisory_fingerprint(altered))

    def test_scope_fix_exploit_conditions_and_unknown_fields_require_review(self):
        for field in ('package', 'fix', 'conditions', 'impact', 'new_field'):
            with self.subTest(field=field):
                altered = deepcopy(self.record)
                if field == 'package':
                    altered['affected'][0]['package']['name'] = 'new-package'
                elif field == 'fix':
                    altered['affected'][0]['ranges'][0]['events'][-1]['fixed'] = '3.15.4'
                elif field == 'conditions':
                    altered['severity'][0]['score'] = altered['severity'][0]['score'].replace('/AV:L', '/AV:N')
                elif field == 'impact':
                    altered['severity'][0]['score'] = altered['severity'][0]['score'].replace('/VC:H', '/VC:L')
                else:
                    altered['new_field'] = 'uncertain scope'
                self.assertNotEqual(advisory_fingerprint(self.record), advisory_fingerprint(altered))

    def test_missing_or_unrecognized_evidence_fails_closed(self):
        for record in ({'id': 'CGA-reviewed'}, {**self.record, 'severity': [{'type': 'CVSS_V4', 'score': 'unknown'}]}):
            with self.assertRaises(ValueError):
                advisory_fingerprint(record)

    def test_scanner_metadata_is_not_disposition_scope(self):
        finding = {'VulnerabilityID': 'CVE-reviewed', 'PkgName': 'python-3.15',
                   'InstalledVersion': '3.15.2', 'Severity': 'HIGH', 'FixedVersion': '3.15.3'}
        altered = {**finding, 'CVSS': {'new': 8.0}, 'PrimaryURL': 'https://example.com'}
        self.assertEqual(finding_fingerprint(finding), finding_fingerprint(altered))
        altered['FixedVersion'] = '3.15.4'
        self.assertNotEqual(finding_fingerprint(finding), finding_fingerprint(altered))
        altered = {**finding, 'Status': 'affected'}
        self.assertNotEqual(finding_fingerprint(finding), finding_fingerprint(altered))


if __name__ == '__main__':
    unittest.main()
