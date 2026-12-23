"""Local display enrollment and a narrowly scoped, admin-written projection.

The guest service never reads these files. The HA broker reads the owner files
and owns the consumed pairing/session database; neither may mint invitations.
"""
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import hmac
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time

from guest_access import durable_write

TABLET_ID = re.compile(r"tablet_[A-Za-z0-9_-]{16}")
SECRET = re.compile(r"[A-Za-z0-9_-]{43}")
LEASE_SECONDS = 15
CARD_IDS = ("wall-access", "wall-wifi")


def origin(config):
    port = '' if config['host_port'] == 443 else ':' + str(config['host_port'])
    return f"https://{config['hostname']}{port}"


class TabletStore:
    def __init__(self, pages):
        self.directory = Path(pages)

    def path(self, page):
        if not isinstance(page, str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', page):
            raise ValueError('Invalid tablet page ID')
        # The filename contains only a fixed prefix and a library-generated
        # hexadecimal digest, never any characters from a request path.
        filename = '.wall-tablet-' + sha256(page.encode('ascii')).hexdigest() + '.json'
        path = self.directory / filename
        if path.resolve().parent != self.directory.resolve():
            raise ValueError('Tablet storage must remain in the page directory')
        return path

    def load(self, page):
        try:
            data = json.loads(self.path(page).read_text())
        except FileNotFoundError:
            return {'tablets': {}, 'wifi': None, 'projection': None}
        if not isinstance(data, dict) or set(data) != {'tablets', 'wifi', 'projection'}:
            raise ValueError('Invalid tablet storage')
        return data

    def save(self, page, data):
        durable_write(self.path(page), (json.dumps(data) + '\n').encode(), 0o640)

    def enroll(self, page, label, now, *, replace=False):
        if not isinstance(label, str) or not label.strip() or len(label) > 80:
            raise ValueError('Enter a tablet name of at most 80 characters')
        data = self.load(page)
        if data['tablets'] and not replace:
            raise ValueError('This page already has a tablet. Replace or remove it before pairing another.')
        # Replace the authorization in one durable write; old cookies and pairing links stop working.
        data['tablets'] = {}
        tablet, secret = 'tablet_' + secrets.token_urlsafe(12), secrets.token_urlsafe(32)
        data['tablets'][tablet] = {'label': label.strip(), 'created_at': now,
                                  'pair_hash': sha256(secret.encode()).hexdigest(),
                                  'pair_expires': now + 600}
        self.save(page, data)
        return tablet, secret

    def revoke(self, page, tablet=None):
        if not self.path(page).exists():
            return
        data = self.load(page)
        if tablet is None:
            data['tablets'] = {}
            data['projection'] = None
        else:
            data['tablets'].pop(tablet, None)
        self.save(page, data)

    def public(self, page):
        data = self.load(page)
        wifi = data['wifi']
        return {'tablets': [{'id': key, 'label': row['label'], 'created_at': row['created_at']}
                            for key, row in data['tablets'].items()],
                'wifi': {k: v for k, v in wifi.items() if k != 'password'} if wifi else None,
                'wifi_password_saved': bool(wifi and wifi.get('password'))}

    def wifi(self, page, payload):
        data = self.load(page)
        if payload is None:
            data['wifi'] = None
        else:
            if not isinstance(payload, dict):
                raise ValueError('Invalid Wi-Fi settings')
            ssid, security, hidden = payload.get('ssid'), payload.get('security'), payload.get('hidden', False)
            if (not isinstance(ssid, str) or not 1 <= len(ssid.encode()) <= 32
                    or any(ord(c) < 32 for c in ssid) or security not in {'WPA', 'nopass'}
                    or type(hidden) is not bool):
                raise ValueError('Enter a network name and supported Wi-Fi security')
            password = payload.get('password')
            if password is None:
                password = (data['wifi'] or {}).get('password', '')
            if not isinstance(password, str) or any(ord(c) < 32 for c in password):
                raise ValueError('Invalid Wi-Fi password')
            if security == 'WPA' and not (8 <= len(password) <= 63 or re.fullmatch(r'[a-fA-F0-9]{64}', password)):
                raise ValueError('WPA/WPA2 Personal requires an 8–63 character password or 64 hexadecimal digits')
            data['wifi'] = {'ssid': ssid, 'security': security, 'hidden': hidden,
                            'password': password if security == 'WPA' else ''}
        self.save(page, data)

    def publish(self, page, projection):
        data = self.load(page)
        # Keep active freshness renewals and the first inactive transition durable.
        # An already-inactive page has nothing new to persist.
        if projection is None and data['projection'] is None:
            return
        data['projection'] = projection
        self.save(page, data)


def wifi_payload(wifi):
    def escape(value):
        return ''.join('\\' + c if c in '\\;,:"' else c for c in value)
    return f"WIFI:T:{wifi['security']};S:{escape(wifi['ssid'])};P:{escape(wifi['password'])};H:{str(wifi['hidden']).lower()};;"


class TabletSessions:
    def __init__(self, path):
        self.path = Path(path)

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=5)
        self.path.chmod(0o600)
        try:
            db.execute('PRAGMA synchronous=FULL')
            db.execute('CREATE TABLE IF NOT EXISTS tablets (page TEXT, id TEXT, pair_hash TEXT, session_hash TEXT, PRIMARY KEY(page,id))')
            with db:
                yield db
        finally:
            db.close()

    def pair(self, page, tablet, secret, registration, now):
        if not SECRET.fullmatch(secret) or now >= registration['pair_expires']:
            return None
        digest = sha256(secret.encode()).hexdigest()
        if not hmac.compare_digest(digest, registration['pair_hash']):
            return None
        session = secrets.token_urlsafe(32)
        with self.connect() as db:
            try:
                db.execute('INSERT INTO tablets VALUES(?,?,?,?)',
                           (page, tablet, digest, sha256(session.encode()).hexdigest()))
            except sqlite3.IntegrityError:
                return None
        return session

    def valid(self, page, tablet, secret, registration):
        if not isinstance(secret, str) or not SECRET.fullmatch(secret):
            return False
        with self.connect() as db:
            row = db.execute('SELECT pair_hash,session_hash FROM tablets WHERE page=? AND id=?', (page, tablet)).fetchone()
        return bool(row and hmac.compare_digest(row[0], registration['pair_hash'])
                    and hmac.compare_digest(row[1], sha256(secret.encode()).hexdigest()))


def active_projection(data, page, now):
    p = data.get('projection')
    if not p or not p['issued_at'] <= now < min(p['valid_until'], p['end']) or now < p['start']:
        return None
    matches = [g for g in page['access_grants'] if g['id'] == p['grant_id']
               and g.get('wall_tablet') and g['token_hash'] == p['token_hash']]
    return p if len(matches) == 1 else None


def validate_setting(payload):
    enabled = payload.get('wall_tablet', False)
    if type(enabled) is not bool:
        raise ValueError('Wall Tablet mode must be true or false')
    order = payload.get('tablet_card_order', [])
    if (not isinstance(order, list) or len(order) > 202 or
            any(not isinstance(x, str) or not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', x) for x in order)
            or len(set(order)) != len(order)):
        raise ValueError('Invalid tablet card order')
    return enabled, order


def _bounds(d, today):
    if d['kind'] == 'once':
        return date.fromisoformat(d['date']), date.fromisoformat(d['date']), None
    from schedules import end_day_offset
    earliest = today - timedelta(days=end_day_offset(d) + 2)
    return max(earliest, date.fromisoformat(d['first_date']) if d['first_date'] else earliest), (date.fromisoformat(d['last_date']) if d['last_date'] else date.max), set(d['weekdays'])


def schedules_overlap(a, b, now, *, same_schedule=False, ignore_b_start=None):
    """Exact civil-week intersection for a common zone, full enumeration otherwise.

    Cross-zone unbounded weekly definitions cannot be proven by a finite lookahead;
    require explicit bounds for that combination instead of accepting ambiguity.
    """
    from schedules import end_day_offset, occurrence_window
    today = datetime.fromtimestamp(now, timezone.utc).date()
    al, ah, aw = _bounds(a, today)
    bl, bh, bw = _bounds(b, today)
    def minutes(value):
        return int(value[:2]) * 60 + int(value[3:])
    if a['timezone'] == b['timezone']:
        for offset in range(-end_day_offset(b) - 1, end_day_offset(a) + 2):
            if same_schedule and offset == 0:
                continue
            lo = max(al.toordinal(), bl.toordinal() - offset)
            hi = min(ah.toordinal(), bh.toordinal() - offset)
            if lo > hi:
                continue
            if max(minutes(a['start_time']), offset * 1440 + minutes(b['start_time'])) >= min(minutes(a['end_time']) + 1440 * end_day_offset(a), offset * 1440 + minutes(b['end_time']) + 1440 * end_day_offset(b)):
                continue
            for ordinal in range(lo, min(hi, lo + 6) + 1):
                day = date.fromordinal(ordinal)
                if (aw is None or day.weekday() in aw) and (bw is None or (day.weekday() + offset) % 7 in bw):
                    # Check real instants too: skipped DST occurrences and
                    # elapsed windows must not cause a false conflict.
                    candidate = ordinal
                    while candidate <= hi:
                        day = date.fromordinal(candidate)
                        x = occurrence_window(a, day)
                        y = occurrence_window(b, day + timedelta(days=offset))
                        if x and y and y['start'] != ignore_b_start and not x['reason'] and not y['reason'] and min(x['end'], y['end']) > max(now, x['start'], y['start']):
                            return True
                        if aw is None or bw is None:
                            break
                        candidate += 7
        return False
    padding = max(end_day_offset(a), end_day_offset(b)) + 2
    low = date.fromordinal(max(1, max(al, bl).toordinal() - padding))
    high = min(ah, bh)
    if (high - low).days < -padding:
        return False
    if high == date.max or (high - low).days > 3660:
        raise ValueError('Wall Tablet schedules in different timezones need finite date ranges of at most 10 years; use the same timezone for unbounded weekly visits')
    windows = []
    for index, d in enumerate((a, b)):
        items = []
        for offset in range(max(0, min(date.max.toordinal(), high.toordinal() + padding) - low.toordinal() + 1)):
            w = occurrence_window(d, low + timedelta(days=offset))
            if w and not w['reason'] and w['end'] > now and not (index == 1 and w['start'] == ignore_b_start):
                items.append((w['start'], w['end']))
        windows.append(items)
    j = 0
    for start, end in windows[0]:
        while j < len(windows[1]) and windows[1][j][1] <= start:
            j += 1
        if j < len(windows[1]) and windows[1][j][0] < end:
            return True
    return False


def check_schedules(store, page, now, candidate=None, exclude=None):
    selected = [(s['id'], s['definition']) for s in store.schedules(page) if s['status'] == 'enabled' and s['id'] != exclude]
    if candidate is not None:
        selected.append((exclude, candidate))
    definitions = [d for _, d in selected]
    # Enabling the setting must also account for already-issued visits whose
    # ordinary schedule was paused or edited while active.
    issued = [row for row in store.work() if row['page'] == page and row['end'] > now
              and row['state'] == 'accepted' and row['record'].get('grant_id')]
    for i, row in enumerate(issued):
        for other in issued[i + 1:]:
            if max(row['start'], other['start']) < min(row['end'], other['end']):
                raise ValueError('Revoke overlapping issued invitations before enabling Wall Tablet mode')
        start = datetime.fromtimestamp(row['start'], timezone.utc)
        end = datetime.fromtimestamp(row['end'], timezone.utc)
        window = dict(row['record'], kind='once', timezone='UTC', date=start.date().isoformat(),
                      start_time=start.strftime('%H:%M'), end_time=end.strftime('%H:%M'), end_day_offset=(end.date() - start.date()).days)
        for schedule_id, definition in selected:
            if schedules_overlap(window, definition, now, ignore_b_start=row['start'] if schedule_id == row['schedule'] else None):
                raise ValueError('Wall Tablet visits cannot overlap an issued invitation')
    for i, a in enumerate(definitions):
        if a['kind'] == 'weekly' and schedules_overlap(a, a, now, same_schedule=True):
            raise ValueError('Wall Tablet visits cannot overlap; this weekly schedule overlaps its own next occurrence')
        for b in definitions[i + 1:]:
            if schedules_overlap(a, b, now):
                raise ValueError('Wall Tablet visits cannot overlap; choose separate times or back-to-back visits')


def publish_projection(runtime, now):
    store = TabletStore(runtime.PAGE_STORE.directory)
    for summary in runtime.PAGE_STORE.list_pages():
        if not summary.get('wall_tablet'):
            continue
        with runtime.page_action_lock(summary['id']):
            page = runtime.PAGE_STORE.load(summary['id'])
            active = []
            for row in runtime.SCHEDULE_STORE.work():
                if (row['page'] == page['id'] and row['state'] == 'accepted'
                        and row['record'].get('channel') == 'tablet' and row['start'] <= now < row['end']):
                    schedule = runtime.SCHEDULE_STORE.get(row['schedule'])
                    if schedule['status'] == 'enabled':
                        grant = next((g for g in page['access_grants'] if g['id'] == row['record'].get('grant_id')), None)
                        url = (grant or {}).get('qurl_link') or row['record'].get('grant', {}).get('qurl_link')
                        if grant and url:
                            active.append({'visit': row['id'], 'grant_id': grant['id'], 'token_hash': grant['token_hash'],
                                           'start': row['start'], 'end': row['end'], 'url': url,
                                           'issued_at': now, 'valid_until': now + LEASE_SECONDS})
            store.publish(page['id'], active[0] if len(active) == 1 else None)


def guest_share(runtime, page, schedule_id, now):
    """Owner-only lookup of the current invitation, never minting new access."""
    if runtime.GUEST_ACCESS.mode() != 'local' or not page.get('wall_tablet'):
        raise ValueError('Guest sharing requires Wall Tablet mode with local-only access')
    schedule = runtime.SCHEDULE_STORE.get(schedule_id)
    if (schedule['page'] != page['id'] or schedule['status'] != 'enabled'
            or schedule['definition'].get('channel') != 'tablet'):
        raise ValueError('Choose an enabled Wall Tablet guest')
    projection = active_projection(TabletStore(runtime.PAGE_STORE.directory).load(page['id']), page, now)
    row = next((row for row in runtime.SCHEDULE_STORE.work()
                if projection and row['id'] == projection['visit'] and row['schedule'] == schedule_id
                and row['page'] == page['id'] and row['state'] == 'accepted'
                and row['start'] <= now < row['end']), None)
    if not row:
        raise ValueError('Guest access is not available to share. Refresh after the stay starts.')
    return {'url': projection['url'], 'start': row['start'], 'end': row['end'],
            'timezone': schedule['definition']['timezone'], 'language': schedule['definition'].get('language', 'en')}


def page_change(runtime, page_id, payload, previous=None):
    try:
        enabled, _ = validate_setting(payload)
        if enabled:
            if runtime.GUEST_ACCESS.mode() != 'local' or not runtime.MANAGED_GUEST_MODE:
                raise ValueError('Wall Tablet mode currently requires local-only access')
            if any(r.get('id') in CARD_IDS for r in payload.get('resources', [])):
                raise ValueError('Rename controls with reserved IDs wall-access or wall-wifi before enabling Wall Tablet mode')
        changing = previous is not None and bool(previous.get('wall_tablet')) != enabled
        if changing:
            from pages import validate_page
            validate_page({**payload, 'access_grants': previous['access_grants']}, required_id=page_id)
            if payload.get('access_mode_confirmation') != 'SWITCH':
                raise ValueError('Confirm changing page mode: existing guest access ends, schedules stop, and tablet enrollment is removed.')
            with runtime.GUEST_ACCESS.locked(exclusive=True):
                TabletStore(runtime.PAGE_STORE.directory).revoke(page_id)
                runtime.SCHEDULE_STORE.pause_page(page_id, time.time(), revoke=True)
                runtime.PAGE_STORE.revoke_page_access_grants(page_id)
        elif enabled:
            check_schedules(runtime.SCHEDULE_STORE, page_id, time.time())
    except ValueError as error:
        raise runtime.PageConfigError(str(error)) from error


def handle_admin(handler, path, runtime, payload=None):
    parts = path.removeprefix('/api/admin/pages/').split('/')
    if not path.startswith('/api/admin/pages/') or len(parts) != 2 or parts[1] != 'tablets':
        return False
    if not handler._require_admin():
        return True
    page_id = parts[0]
    try:
        with runtime.page_action_lock(page_id):
            page = runtime.PAGE_STORE.load(page_id)
            store = TabletStore(runtime.PAGE_STORE.directory)
            if payload is not None:
                if not page.get('wall_tablet') or runtime.GUEST_ACCESS.mode() != 'local':
                    raise ValueError('Save Wall Tablet mode in local-only access before pairing or configuring Wi-Fi')
                action = payload.get('action')
                if action in {'enroll', 'replace'}:
                    if action == 'replace' and payload.get('confirmation') != 'REPLACE':
                        raise ValueError('Confirm replacement of the existing tablet')
                    with runtime.GUEST_ACCESS.locked(exclusive=True):
                        tablet, secret = store.enroll(page_id, payload.get('label'), time.time(), replace=action == 'replace')
                    url = origin(runtime.GUEST_ACCESS.local_config()) + f'/t/{page_id}/{tablet}/'
                    handler._send_json(200, {'pairing_url': url + '#pair=' + secret, 'expires_in': 600})
                    return True
                with runtime.GUEST_ACCESS.locked(exclusive=True):
                    if action == 'revoke':
                        tablet = payload.get('tablet_id', '')
                        if not isinstance(tablet, str) or not TABLET_ID.fullmatch(tablet):
                            raise ValueError('Choose a tablet')
                        store.revoke(page_id, tablet)
                    elif action == 'wifi':
                        store.wifi(page_id, payload.get('wifi'))
                    else:
                        raise ValueError('Unknown tablet action')
            handler._send_json(200, store.public(page_id))
    except (ValueError, runtime.PageNotFoundError) as error:
        handler._send_json(400, {'error': str(error)})
    except (OSError, sqlite3.Error):
        handler._send_json(503, {'error': 'Tablet storage unavailable'})
    return True


def tablet_context(broker, page_id, tablet, secret, *, pairing=False):
    """Called only after the per-page capability establishes local transport."""
    if broker.GUEST_TRANSPORT.get() != 'local' or broker._guest_access().mode() != 'local':
        return None
    config = broker._guest_access().local_config()
    if not broker.local_dns_allowed(broker.LOCAL_DNS_STATUS, config['hostname'], config['private_ip']) or not broker.local_certificate_allowed(broker.LOCAL_CERT_STATUS, config['hostname'], config['private_ip']):
        return None
    page = broker.GUEST_GRANT_STORE.load(page_id)
    if not page.get('wall_tablet'):
        return None
    data = TabletStore(broker.GUEST_GRANT_STORE.directory).load(page_id)
    registration = data['tablets'].get(tablet)
    if not registration or len(data['tablets']) != 1:
        return None
    sessions = TabletSessions(broker.GUEST_SESSION_STORE.path.with_name('tablets.sqlite3'))
    if not pairing and not sessions.valid(page_id, tablet, secret, registration):
        return None
    return page, data, registration, sessions


def tablet_dispatch(broker, page_id, payload):
    tablet, secret, operation = payload.get('tablet_id'), payload.get('secret'), payload.get('operation')
    if not isinstance(tablet, str) or not TABLET_ID.fullmatch(tablet) or not isinstance(secret, str) or not SECRET.fullmatch(secret):
        return None
    if operation not in {'pair', 'status', 'view', 'action'}:
        raise ValueError('Invalid tablet operation')
    expected = {'tablet_id','secret','operation'} | ({'visit','resource_id','action_id','parameters','proximity'} if operation == 'action' else set())
    if set(payload) != expected:
        raise ValueError('Invalid tablet request')
    context = tablet_context(broker, page_id, tablet, secret, pairing=operation == 'pair')
    if not context:
        return None
    page, data, registration, sessions = context
    if operation == 'pair':
        session = sessions.pair(page_id, tablet, secret, registration, time.time())
        return {'session': session} if session else None
    if operation == 'status':
        return {'paired': True}
    projection = active_projection(data, page, time.time())
    if operation == 'action' and (not projection or payload['visit'] != projection['visit']):
        return None
    marker = broker.TABLET_CONTEXT.set((tablet, projection['visit'] if projection else ''))
    try:
        if operation == 'action':
            return broker._guest_action(page_id, projection['grant_id'], secret,
                                        payload['resource_id'], payload['action_id'], payload['parameters'], payload['proximity'])
        if projection:
            result = broker._guest_page_view(page_id, projection['grant_id'], secret)
            if not result:
                return None
        else:
            result = {k: page[k] for k in ('id','title','description','show_branding','guest_language','show_language_selector','columns','compact_cards','translations')}
            result.update(resources=[], group_by_area=False)
        # Recheck after HA reads, before returning any secret-bearing QR content.
        current = tablet_context(broker, page_id, tablet, secret)
        if not current:
            return None
        latest = active_projection(current[1], current[0], time.time())
        if projection and (not latest or any(latest[k] != projection[k] for k in ('visit', 'grant_id', 'token_hash', 'url', 'start', 'end'))):
            return None
        wifi = current[1]['wifi']
        result['wall_tablet'] = {'active': bool(projection), 'visit': projection['visit'] if projection else '',
                                'expires_at': projection['end'] if projection else None,
                                'fresh_for': max(0, min(LEASE_SECONDS, projection['valid_until'] - time.time(), projection['end'] - time.time())) if projection else LEASE_SECONDS}
        cards = [{'id': 'wall-access', 'name': 'Use controls on your phone', 'domain': 'wall_qr',
                  'qr': projection['url'] if projection else '', 'actions': [],
                  'message': ''}] if projection else []
        if wifi and page.get('tablet_wifi_enabled') and projection:
            cards.append({'id': 'wall-wifi', 'name': 'Join Wi-Fi', 'domain': 'wall_qr',
                          'qr': wifi_payload(wifi), 'message': wifi['ssid'], 'actions': []})
        order = page.get('tablet_card_order', [])
        all_resources = result['resources'] + cards
        all_resources.sort(key=lambda r: order.index(r['id']) if r['id'] in order else len(order))
        # QR cards live in their own explicit area when grouping is enabled.
        for card in cards:
            card.update(**page.get('tablet_card_areas', {}).get(card['id'], {'area_id':'wall-tablet', 'area_name':'Wall Tablet'}), qr_expanded=page.get('tablet_qr_expanded', False))
        result['resources'] = all_resources
        return result
    finally:
        broker.TABLET_CONTEXT.reset(marker)


def layout_resources(page):
    resources = list(page['resources'])
    if page.get('wall_tablet'):
        for id, name in [('wall-access', 'Use controls on your phone'), ('wall-wifi', 'Join Wi-Fi')]:
            if id == 'wall-wifi' and not page.get('tablet_wifi_enabled'):
                continue
            resources.append({'id': id, 'name': name, 'domain': 'wall_qr', 'actions': [],
                              'qr': '', 'message': 'QR appears on the paired tablet',
                              'qr_expanded': page.get('tablet_qr_expanded', False),
                              **page.get('tablet_card_areas', {}).get(id, {'area_id': 'wall-tablet', 'area_name': 'Wall Tablet'})})
        order = page.get('tablet_card_order', [])
        resources.sort(key=lambda r: order.index(r['id']) if r['id'] in order else len(order))
    return resources


def occupied_month(store, page, month, zone_name, now, exclude=None):
    from zoneinfo import ZoneInfo
    from schedules import occurrence_window, end_day_offset
    if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
        raise ValueError('Choose a calendar month')
    first = date.fromisoformat(month + '-01')
    if not 1971 <= first.year <= 9998:
        raise ValueError('Choose a supported calendar year')
    following = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
    from zoneinfo import available_timezones
    if not isinstance(zone_name, str) or zone_name not in available_timezones():
        raise ValueError('Choose a supported timezone')
    zone = ZoneInfo(zone_name)
    start = datetime.combine(first, datetime.min.time(), zone).timestamp()
    end = datetime.combine(following, datetime.min.time(), zone).timestamp()
    windows = {}
    schedules = store.schedules(page)
    guests = {row['id']: row['guest_id'] for row in schedules}
    def add(label, a, b, schedule, issued=False):
        if a < end and b > start and b > now:
            key = (schedule, a, b)
            windows[key] = {'label': label, 'start': a, 'end': b, 'schedule_id': schedule,
                            'guest_id': guests.get(schedule, schedule),
                            'issued': issued or windows.get(key, {}).get('issued', False)}
    for row in schedules:
        if row['status'] != 'enabled' or row['id'] == exclude:
            continue
        d = row['definition']
        day = datetime.fromtimestamp(start, ZoneInfo(d['timezone'])).date() - timedelta(days=end_day_offset(d) + 1)
        last = datetime.fromtimestamp(end, ZoneInfo(d['timezone'])).date() + timedelta(days=1)
        while day <= last:
            w = occurrence_window(d, day)
            if w and not w['reason']:
                add(d['label'], w['start'], w['end'], row['id'])
            day += timedelta(days=1)
    # Already-issued windows keep their original end after schedule edits.
    for row in store.work():
        if row['page'] == page and row['state'] == 'accepted' and row['record'].get('grant_id'):
            add(row['record'].get('label', 'Guest'), row['start'], row['end'], row['schedule'], True)
    return sorted(windows.values(), key=lambda w: (w['start'], w['end'], w['label']))
