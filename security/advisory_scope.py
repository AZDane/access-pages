"""Fingerprint advisory facts that can change an approved exposure decision.

Complete publisher and scanner records are still retained in the build artifact.
Unknown fields remain material; only the metadata listed here is ignored.
"""

from copy import deepcopy
from hashlib import sha256
import json


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def advisory_scope(record):
    if not isinstance(record, dict) or not record.get('id') or not isinstance(record.get('affected'), list):
        raise ValueError('Incomplete publisher advisory')
    scope = deepcopy(record)
    for field in ('modified', 'published', 'schema_version', 'references', 'credits'):
        scope.pop(field, None)
    if isinstance(scope.get('database_specific'), dict):
        scope['database_specific'].pop('url', None)
        if not scope['database_specific']:
            scope.pop('database_specific')
    conditions = set()
    for severity in scope.pop('severity', None) or []:
        if not isinstance(severity, dict) or set(severity) != {'type', 'score'}:
            raise ValueError('Unrecognized advisory severity')
        score = severity.get('score')
        if not isinstance(score, str) or not score.startswith('CVSS:'):
            raise ValueError('Unrecognized advisory severity')
        parts = score.split('/')[1:]
        if any(':' not in part for part in parts):
            raise ValueError('Malformed CVSS metrics')
        metrics = dict(part.split(':', 1) for part in parts)
        if len(metrics) != len(parts) or not {'AV', 'AC', 'PR', 'UI'} <= metrics.keys():
            raise ValueError('Incomplete CVSS exploit conditions')
        conditions.add((severity['type'], score.split('/')[0], tuple(sorted(metrics.items()))))
    scope['exploit_conditions'] = sorted(conditions, key=str)
    for affected in scope['affected']:
        for component in affected.get('ecosystem_specific', {}).get('components', []):
            component.pop('latest_event_timestamp', None)
            if component.get('latest_event_status') in {'detection', 'pending_upstream_fix'}:
                component['latest_event_status'] = 'unfixed'
    return scope


def advisory_fingerprint(record):
    return fingerprint(advisory_scope(record))


def finding_fingerprint(finding):
    if not isinstance(finding, dict) or not finding.get('VulnerabilityID') or not finding.get('PkgName'):
        raise ValueError('Incomplete scanner finding')
    scope = deepcopy(finding)
    for field in ('CVSS', 'DataSource', 'PrimaryURL', 'References', 'Layer',
                  'Fingerprint', 'PublishedDate', 'LastModifiedDate'):
        scope.pop(field, None)
    if isinstance(scope.get('PkgIdentifier'), dict):
        scope['PkgIdentifier'].pop('UID', None)
    return fingerprint(scope)
