"""Recognize exact, tested upstream backports without hiding vendor advisories."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

try:
    from .check_runtime_advisories import validate as validate_runtime
    from .runtime_backports import VENDOR_FIXED_HTTP_SHA256, VENDOR_FIXED_IMAP_SHA256, validate_manifest
    from .advisory_scope import advisory_fingerprint
except ImportError:
    from check_runtime_advisories import validate as validate_runtime
    from runtime_backports import VENDOR_FIXED_HTTP_SHA256, VENDOR_FIXED_IMAP_SHA256, validate_manifest
    from advisory_scope import advisory_fingerprint

ROOT = Path(__file__).resolve().parents[1]
PATCHED_IDS = {
    'amd64': {'CGA-m8px-jh69-pj3g': 'CVE-2026-115559',
              'CGA-p76g-c237-jqf3': 'CVE-2026-147483'},
    'arm64': {'CGA-6xgj-68hx-crr2': 'CVE-2026-115559',
              'CGA-fh8c-8553-wx8j': 'CVE-2026-147483'},
}
PATCHED_PUBLISHER_SHA256 = {
    'amd64': {'CGA-m8px-jh69-pj3g': 'f52dd8d8f8eb4b6870b5085ec0b283d74d4573c18204eb9f69c189ecba3c8e81',
              'CGA-p76g-c237-jqf3': 'bd4f6a2daffb2d1b6715455689f770372bb3d4c756cec26369535d3be8b6b345'},
    'arm64': {'CGA-6xgj-68hx-crr2': 'be2f98a53379de246875fcd83b4e329f0185a778fc2b3e8bceecc6a15c9a7f9b',
              'CGA-fh8c-8553-wx8j': '0dc11a11242ab17ceeece8a5c6c07fde500fa4fec10cfc4a452cfe62ec5bf11d'},
}


# The publisher and CI have served both reviewed states during advisory closure.
# Both still require the exact installed module hashes and fresh runtime proof.
# Do not infer acceptance from a status string or accept any other scope change.
PATCHED_PUBLISHER_PRE_CLOSURE_SHA256 = {
    'amd64': {'CGA-m8px-jh69-pj3g': 'baf0fc34ebcd61992cc8281c8db4e9ea111675f95479179abf867793b2e5a1b1',
              'CGA-p76g-c237-jqf3': 'ad17873dac37d92be346f41992f0449075b658e3337061351ea7533249985d0a'},
    'arm64': {'CGA-6xgj-68hx-crr2': '57de2dd138cb9571d7eb590c1a2326c80875d2b04e3fa253d7010c284e1165f6',
              'CGA-fh8c-8553-wx8j': '81b51f7261a787d84c1055932f4e570c4566b90ec95c46d024022e1e12e7a056'},
}


def verify(inventory, image_id, architecture, runtime_directory, publisher, now=None):
    now = now or datetime.now(timezone.utc)
    manifest_bytes = (ROOT / 'packaging/minimal/patches/manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    validate_manifest(manifest, now)
    retained = inventory['runtime_backports']
    if retained['manifest'] != manifest or retained['manifest_sha256'] != hashlib.sha256(manifest_bytes).hexdigest():
        raise ValueError('Installed backports differ from reviewed manifest')
    decision = json.loads((runtime_directory / 'evidence.json').read_text())
    raw = (runtime_directory / 'observations.json').read_bytes()
    observations = json.loads(raw)
    if (decision['image_id'] != image_id or decision['architecture'] != architecture
            or decision['complete'] is not True or decision['promotion_allowed'] is not True
            or decision['failed_checks'] != []):
        raise ValueError('Backports require a passing runtime gate for this exact image')
    observed_at = datetime.fromisoformat(decision['collected_at'])
    if observed_at.tzinfo is None or not now - timedelta(hours=24) <= observed_at <= now:
        raise ValueError('Stale or future runtime backport evidence')
    if decision['observations_sha256'] != hashlib.sha256(raw).hexdigest():
        raise ValueError('Runtime observation hash mismatch')
    probe = ROOT / 'tests/packaged_advisory_observations.py'
    if decision['probe_sha256'] != hashlib.sha256(probe.read_bytes()).hexdigest():
        raise ValueError('Runtime probe changed since validation')
    if observations.get('http_length_consistency') is not True:
        raise ValueError('Missing or failed HTTP Content-Length consistency check')
    if validate_runtime(observations, architecture):
        raise ValueError('Runtime backport regression failed')
    if (inventory['files']['/usr/lib/python3.15/http/client.py'] != VENDOR_FIXED_HTTP_SHA256
            or observations['library_sha256']['http.client'] != VENDOR_FIXED_HTTP_SHA256):
        raise ValueError('Vendor HTTP fix missing or changed')
    if (inventory['files']['/usr/lib/python3.15/imaplib.py'] != VENDOR_FIXED_IMAP_SHA256
            or observations['library_sha256']['imaplib'] != VENDOR_FIXED_IMAP_SHA256):
        raise ValueError('Vendor IMAP fix missing or changed')
    matches = []
    for advisory_id, cve in PATCHED_IDS[architecture].items():
        if advisory_id not in publisher:
            raise ValueError('Missing original publisher record for backport')
        record = publisher[advisory_id]
        actual_sha256 = advisory_fingerprint(record)
        reviewed = {PATCHED_PUBLISHER_SHA256[architecture][advisory_id],
                    PATCHED_PUBLISHER_PRE_CLOSURE_SHA256[architecture].get(advisory_id)}
        if actual_sha256 not in reviewed:
            raise ValueError('Backported publisher advisory changed; reassessment required')
        cves = {value for value in record.get('upstream', []) if value.startswith('CVE-')}
        if record['id'] != advisory_id or cves != {cve}:
            raise ValueError('Backported advisory changed scope; reassessment required')
        if any(item['package']['name'] != 'python-3.15' for item in record['affected']):
            raise ValueError('Backported advisory covers an unexpected package')
        matches.append(advisory_id)
    return {'advisory_ids': sorted(matches), 'manifest_sha256': retained['manifest_sha256'],
            'runtime_observations_sha256': decision['observations_sha256'],
            'review_before': manifest['review_before']}
