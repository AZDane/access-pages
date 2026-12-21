/* Design simulation only. No requests, storage, credentials or authorization. */
const $ = id => document.getElementById(id);
const phones = [];
let target = 24;
let lampOn = false;
let playing = true;
const activeVisit = () => ['a', 'b'].includes($('visit').value) ? $('visit').value : null;
const displayActive = () => activeVisit() && $('connection').value === 'online';
const escapeWifi = value => value.replace(/([\\;,:" ])/g, character => character === ' ' ? ' ' : `\\${character}`);

function drawQr(id, text) {
  const canvas = $(id);
  const qr = qrcodegen.QrCode.encodeText(text, qrcodegen.QrCode.Ecc.MEDIUM);
  const scale = 6;
  canvas.width = canvas.height = (qr.size + 8) * scale;
  const context = canvas.getContext('2d');
  context.fillStyle = 'white';
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = '#07101d';
  for (let y = 0; y < qr.size; y++) for (let x = 0; x < qr.size; x++) {
    if (qr.getModule(x, y)) context.fillRect((x + 4) * scale, (y + 4) * scale, scale, scale);
  }
}

function renderPhones() {
  $('phones').replaceChildren();
  for (const phone of phones) {
    // Revoking the display alone does not extend or reassign phone invitations.
    const active = !phone.ended && phone.visit === activeVisit();
    if (!active) phone.ended = true;
    const card = document.createElement('div');
    card.className = `phone${active ? '' : ' ended'}`;
    const heading = document.createElement('strong');
    heading.textContent = `Phone ${phone.number} · visit ${phone.visit.toUpperCase()}`;
    const status = document.createElement('span');
    status.textContent = active ? 'Room controls available' : 'Visit ended · scan the new QR to return';
    const note = document.createElement('p');
    note.textContent = 'No Wi-Fi card or tablet credential.';
    card.append(heading, status, note);
    $('phones').append(card);
  }
}

function render() {
  const active = displayActive();
  const wifi = $('wifi-enabled').checked;
  $('active').hidden = !active;
  $('inactive').hidden = Boolean(active);
  $('scan').disabled = !active;
  $('wifi-card').hidden = !wifi;
  $('written-password').hidden = true;
  $('written-password').textContent = '';
  $('reveal').textContent = 'Show password';
  $('reveal').setAttribute('aria-expanded', 'false');
  $('room-qr-title').textContent = wifi ? '2. Open room controls' : 'Open room controls';
  $('wifi-password').disabled = $('security').value === 'nopass';
  const state = $('connection').value;
  $('display-status').textContent = active ? 'Live status' : state === 'online' ? 'Between visits' : state === 'offline' ? 'Reconnecting' : 'Display disconnected';
  $('inactive-title').textContent = state === 'revoked' ? 'This display is disconnected' : state === 'offline' ? 'Reconnecting…' : 'Room controls are resting';
  $('inactive-message').textContent = state === 'revoked' ? 'Ask your host to reconnect this tablet.' : state === 'offline' ? 'Controls will return when the connection is restored.' : 'Your room controls will appear automatically when your visit begins.';
  // Remove old invitation pixels when inactive, rather than only hiding them.
  for (const id of ['wifi-qr', 'room-qr']) $(id).getContext('2d').clearRect(0, 0, $(id).width, $(id).height);
  if (active) {
    const ssid = $('ssid').value || 'Access Pages demo';
    const security = $('security').value;
    const password = security === 'nopass' ? '' : $('wifi-password').value;
    if (wifi) drawQr('wifi-qr', `WIFI:T:${security};S:${escapeWifi(ssid)};P:${escapeWifi(password)};;`);
    drawQr('room-qr', `https://guest.example.invalid/visit-${activeVisit()}`);
    $('network-name').textContent = ssid;
    $('reveal').hidden = security === 'nopass';
  }
  renderPhones();
}

for (const id of ['visit', 'connection', 'wifi-enabled', 'security', 'ssid', 'wifi-password']) $(id).addEventListener('change', render);
$('owner-toggle').addEventListener('click', () => {
  $('owner').hidden = !$('owner').hidden;
  $('owner-toggle').setAttribute('aria-expanded', String(!$('owner').hidden));
});
$('reveal').addEventListener('click', () => {
  const reveal = $('written-password').hidden;
  $('written-password').hidden = !reveal;
  $('written-password').textContent = reveal ? $('wifi-password').value : '';
  $('reveal').textContent = reveal ? 'Hide password' : 'Show password';
  $('reveal').setAttribute('aria-expanded', String(reveal));
});
$('scan').addEventListener('click', () => {
  if (displayActive()) phones.push({number: phones.length + 1, visit: activeVisit(), ended: false});
  renderPhones();
});
$('phone-clear').addEventListener('click', () => { phones.length = 0; renderPhones(); });
$('cooler').addEventListener('click', () => { target = Math.max(16, target - 1); $('temperature').textContent = `${target}°C`; });
$('warmer').addEventListener('click', () => { target = Math.min(30, target + 1); $('temperature').textContent = `${target}°C`; });
$('lamp').addEventListener('click', () => { lampOn = !lampOn; $('lamp-state').textContent = lampOn ? 'On' : 'Off'; $('lamp').textContent = lampOn ? 'Turn off' : 'Turn on'; });
$('speaker').addEventListener('click', () => { playing = !playing; $('speaker-state').textContent = playing ? 'Playing' : 'Paused'; $('speaker').textContent = playing ? 'Pause' : 'Play'; });
render();
