async function chooseDates(page, start, end, available=true) {
  const calendar=page.locator('#schedule-occupied-calendar');
  await calendar.locator('input[type="month"]').fill(start.slice(0,7));
  await calendar.locator(`[data-date="${start}"]`).click();
  if(start.slice(0,7)!==end.slice(0,7)) await calendar.locator('input[type="month"]').fill(end.slice(0,7));
  await calendar.locator(`[data-date="${end}"]`).click();
  if(available) await expect(page.locator('#schedule-end')).toBeEnabled();
}
const {test, expect} = require('@playwright/test');
test('tablet commands retain the visit and authorization refresh recovers without reloading', async ({page,request}) => {
  const setup = await (await request.post('/__wall/setup')).json();
  try {
    const ownerEndpoint = '/api/hassio_ingress/browser-test/api/admin/pages/wall-room';
    const saved = await (await request.get(ownerEndpoint)).json();
    saved.resources[0].actions.push({id:'turn_off',name:'Turn off',service:'turn_off'});
    expect((await request.post(ownerEndpoint,{data:saved})).status()).toBe(200);
    await page.goto(setup.url);
    await page.getByRole('button',{name:'Confirm setup',exact:true}).click();
    const control = page.locator('[data-resource-id="garden"] button:not([disabled])');
    await expect(control).toBeEnabled();
    const calls = (await (await request.get('/__calls')).json()).length;
    await control.click();
    await expect.poll(async () => (await (await request.get('/__calls')).json()).length).toBe(calls + 1);
    await expect(control).toBeEnabled();
    const originalCookie = (await page.context().cookies()).find(c => c.name === 'access_pages_tablet').value;
    const qr = page.locator('.wall-qr-content svg');
    const endpoint = '**/api/access/wall-room';
    const deny = route => route.fulfill({status:401,json:{error:'Tablet access unavailable'}});
    await page.route(endpoint, deny);
    // A freshness boundary may deny a poll even while the stay remains active.
    await expect(page.locator('#status')).toHaveText('Waiting for a fresh tablet connection…');
    await expect(page.locator('#resources')).toBeEmpty();
    await expect(qr).toHaveCount(0);
    await page.unroute(endpoint, deny);
    await expect(control).toBeEnabled();
    await expect(page.locator('[data-resource-id="wall-access"]')).toBeVisible();

    // Model leaving/returning to a suspended tab with an unavailable first read.
    await page.evaluate(() => {
      Object.defineProperty(document, 'hidden', {configurable:true,get:() => true});
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await expect(page.locator('#resources')).toBeEmpty();
    await page.route(endpoint, deny);
    await page.evaluate(() => {
      delete document.hidden;
      document.dispatchEvent(new Event('visibilitychange'));
    });
    await expect(page.locator('#status')).toHaveText('Waiting for a fresh tablet connection…');
    await page.unroute(endpoint, deny);
    await expect(control).toBeEnabled();
    expect((await page.context().cookies()).find(c => c.name === 'access_pages_tablet').value).toBe(originalCookie);
    // A rejected command is never automatically replayed while reconnecting.
    let commands = 0;
    const denyAction = route => { commands++; return route.fulfill({status:401,json:{error:'Tablet access unavailable'}}); };
    await page.route('**/api/access/wall-room/garden/*', denyAction);
    await page.route(endpoint, deny);
    await control.click();
    await expect(page.locator('#status')).toHaveText('Waiting for a fresh tablet connection…');
    await expect(page.locator('#resources')).toBeEmpty();
    await page.unroute(endpoint, deny);
    // The command denial plus its first denied refresh use the 12-second backoff.
    await expect(control).toBeEnabled({timeout:20000});
    expect(commands).toBe(1);
    expect((await (await request.get('/__calls')).json()).length).toBe(calls + 1);

    // Real server revocation remains denied on subsequent automatic retries.
    await request.post('/__wall/revoke');
    await expect(page.locator('#status')).toHaveText('Waiting for a fresh tablet connection…');
    await expect(page.locator('#resources')).toBeEmpty();
    const nextDeniedRead = page.waitForResponse(response => response.url().endsWith('/api/access/wall-room') && response.status() === 401);
    await nextDeniedRead;
    await expect(page.locator('#resources')).toBeEmpty();
    await expect(qr).toHaveCount(0);
    expect((await (await request.get('/__calls')).json()).length).toBe(calls + 1);
  } finally { await request.post('/__wall/reset'); }
});

test('wall pairing, QR separation, responsive layout, offline expiry and revocation', async ({page, browser, request}) => {
  const setup = await (await request.post('/__wall/setup')).json();
  const phones = [];
  try {
    await page.goto(setup.url);
    await expect(page.getByRole('button', {name: 'Confirm setup'})).toBeVisible();
    expect(page.url()).not.toContain('#pair=');
    await page.getByRole('button', {name: 'Confirm setup'}).click();
    const qr = page.locator('[data-resource-id="wall-access"] .wall-qr-content svg');
    await page.getByRole('button', {name:'Use controls on your phone',exact:true}).click();
    await expect(qr).toBeVisible();
    await expect(page.getByRole('button',{name:'Join Wi-Fi',exact:true})).toBeVisible();
    const cookies = await page.context().cookies();
    const tabletCookie = cookies.find(c => c.name === 'access_pages_tablet');
    expect(tabletCookie).toMatchObject({secure:true,httpOnly:true,sameSite:'Strict'});
    await page.reload();
    await expect(qr).toBeHidden();
    await page.getByRole('button', {name:'Use controls on your phone',exact:true}).click();
    await expect(qr).toBeVisible();
    for (const viewport of [{width:390,height:844},{width:820,height:1180},{width:1180,height:820}]) {
      await page.setViewportSize(viewport);
      await expect(qr).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      expect((await qr.boundingBox()).width).toBeGreaterThan(180);
    }
    for (let i=0;i<2;i++) {
      const context = await browser.newContext({ignoreHTTPSErrors:true}); phones.push(context);
      const phone = await context.newPage(); await phone.goto(setup.guest_url);
      await expect(phone.getByRole('heading',{name:'Guestroom',exact:true})).toBeVisible();
      await expect(phone.locator('.wall-qr-card')).toHaveCount(0);
    }
    // An active stay with an actually empty page retains the ordinary empty state.
    const emptyActivePage = async route => {
      const response = await route.fetch();
      const data = await response.json();
      expect(data.wall_tablet.active).toBe(true);
      await route.fulfill({response, json:{...data, resources:[]}});
    };
    await page.route('**/api/access/wall-room', emptyActivePage);
    await page.reload();
    await expect(page.getByText('No controls have been assigned to this access page.',{exact:true})).toBeVisible();
    await expect(page.getByText('Room controls will appear automatically when a scheduled guest stay begins.',{exact:true})).toHaveCount(0);
    await page.unroute('**/api/access/wall-room', emptyActivePage);
    await request.post('/__wall/inactive');
    await expect(page.getByText('Tablet ready',{exact:true})).toBeVisible();
    await expect(page.getByText('Room controls will appear automatically when a scheduled guest stay begins.',{exact:true})).toBeVisible();
    await expect(page.getByText('To activate access, add a guest and select their stay dates in Access Pages.',{exact:true})).toBeVisible();
    await expect(page.getByText('No controls have been assigned to this access page.',{exact:true})).toHaveCount(0);
    await expect(qr).toHaveCount(0);
    await expect(page.locator('[data-resource-id="garden"]')).toHaveCount(0);
    await expect(page.getByRole('button', {name:'Join Wi-Fi',exact:true})).toHaveCount(0);
    await page.context().setOffline(true);
    await expect(page.locator('.wall-qr-content svg')).toHaveCount(0);
    await page.context().setOffline(false);
    await expect(page.locator('[data-resource-id="wall-wifi"]')).toHaveCount(0);
    await request.post('/__wall/revoke');
    await expect(page.locator('.wall-qr-content svg')).toHaveCount(0);
  } finally {
    for (const context of phones) await context.close();
    await request.post('/__wall/reset');
  }
});

test('owner arranges tablet QR placeholders and manages pairing without exposing Wi-Fi in Preview', async ({page,request}, testInfo) => {
  await request.post('/__wall/setup');
  const prefix = '/api/hassio_ingress/browser-test';
  try {
    const endpoint = `${prefix}/api/admin/pages/wall-room`;
    const saved = await (await request.get(endpoint)).json();
    expect(saved.wall_tablet).toBe(true);
    expect(JSON.stringify(saved)).not.toContain('synthetic-password');
    const preview = await (await request.post(`${endpoint}/preview`, {data:{}})).json();
    await page.goto(`${prefix}/${preview.preview_url}`);
    await expect(page.getByText('QR appears on the paired tablet',{exact:true})).toHaveCount(2);
    await expect(page.locator('.wall-qr-content svg')).toHaveCount(0);
    await page.getByRole('button',{name:'Arrange layout',exact:true}).click();
    const frame = page.frameLocator('iframe[title="Editable guest layout"]');
    await frame.getByRole('button',{name:'Move Use controls on your phone earlier',exact:true}).click();
    await page.getByRole('button',{name:'Save layout',exact:true}).click();
    await expect(page.getByRole('dialog',{name:'Arrange layout'})).toHaveCount(0);
    const after = await (await request.get(endpoint)).json();
    expect(after.tablet_card_order[0]).toBe('wall-access');
    expect(after.resources).toEqual(saved.resources);
    expect(after.access_grants).toEqual(saved.access_grants);
    const unauthorized = await request.post('/api/admin/pages/wall-room/tablets', {data:{action:'enroll',label:'Intruder'}});
    expect(unauthorized.status()).toBe(401);
    await page.goto(`${prefix}/`);
    const entry = page.locator('#page-list').getByText('Guestroom',{exact:true});
    await expect(entry).toBeVisible();
    await entry.locator('..').locator('..').getByRole('button',{name:'Edit',exact:true}).click();
    await expect(page.getByLabel('Wall Tablet mode', {exact:false})).toBeChecked();
    await page.getByRole('button',{name:'Open Tablet setup',exact:true}).click();
    await expect(page.getByText('Browser tablet',{exact:false})).toBeVisible();
    await page.getByLabel('Tablet name',{exact:true}).fill('Owner test tablet');
    await page.clock.install();
    await page.getByRole('button',{name:'Replace tablet',exact:true}).click();
    await page.locator('#accept-confirm').click();
    await expect(page.locator('#tablet-pair-result a')).toHaveAttribute('href', /#pair=/);
    await page.getByText('Show QR code',{exact:true}).click();
    await expect(page.getByRole('img', {name:'One-time tablet pairing QR'})).toBeVisible();
    await expect(page.locator('#tablet-pair-result')).toContainText('Owner setup only');
    await expect(page.locator('#tablet-pair-result')).toContainText('Setup works before a guest stay starts');
    await page.evaluate(() => { navigator.share = async data => { window.sentSetup = data; }; });
    await page.getByRole('button',{name:'Send setup link…',exact:true}).click();
    expect((await page.evaluate(() => window.sentSetup)).url).toContain('#pair=');
    for (const viewport of [{width:390,height:844},{width:820,height:1180},{width:1180,height:820}]) {
      await page.setViewportSize(viewport);
      expect(await page.locator('#tablet-dialog').evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
      expect((await page.getByRole('img', {name:'One-time tablet pairing QR'}).boundingBox()).width).toBeGreaterThan(180);
      await page.locator('#tablet-dialog').screenshot({path:testInfo.outputPath(`tablet-setup-${viewport.width}.png`)});
    }
    await page.getByRole('button',{name:'Wi-Fi (optional)',exact:true}).click();
    const checkbox = page.locator('#tablet-hidden');
    expect((await checkbox.boundingBox()).width).toBeLessThan(30);
    expect((await checkbox.boundingBox()).height).toBeLessThan(30);
    await page.locator('#tablet-dialog').screenshot({path:testInfo.outputPath('tablet-wifi.png')});
    await page.getByRole('button',{name:'Tablet',exact:true}).click();
    await page.clock.fastForward(601000);
    await expect(page.locator('#tablet-pair-result')).toContainText('Setup link expired');
    await expect(page.locator('#tablet-pair-result svg')).toHaveCount(0);
    await page.getByRole('button',{name:'Close',exact:true}).click();
    await expect(page.locator('#tablet-pair-result')).toBeEmpty();
    await expect(page.locator('#tablet-password')).toHaveValue('');
  } finally { await request.post('/__wall/reset'); }
});

test('owner schedules and edits multi-day visits with responsive date fields', async ({page,request}, testInfo) => {
  await request.post('/__wall/setup');
  const prefix = '/api/hassio_ingress/browser-test';
  const endpoint = `${prefix}/api/admin/pages/wall-room/schedules`;
  let savedId;
  try {
    await page.goto(`${prefix}/`);
    const card = page.locator('.page-card').filter({hasText:'Guestroom'});
    await card.getByRole('button',{name:'Guests',exact:true}).click();
    await page.getByRole('button',{name:'Add guest',exact:true}).click();
    await expect(page.getByRole('heading',{name:'Add guest',exact:true})).toBeVisible();
    await expect(page.locator('#schedule-email')).toBeHidden();
    await expect(page.locator('#schedule-channel')).toBeHidden();
    await expect(page.locator('#schedule-guest')).toBeHidden();
    await page.locator('#schedule-name').fill('Two week visit');
    await page.locator('#schedule-timezone').selectOption('UTC');
    await chooseDates(page, '2099-01-01', '2099-01-15');
    await page.locator('#schedule-end').fill('09:00');
    await expect(page.locator('#schedule-limit-help')).toContainText('30 days');
    for (const viewport of [{width:390,height:844},{width:820,height:1180}]) {
      await page.setViewportSize(viewport);
      const dialog = page.locator('#schedule-dialog');
      expect(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
      await expect(page.locator('#schedule-end-date')).toBeHidden();
      await expect(page.locator('#schedule-selection')).toContainText('2099-01-15');
    }
    await page.locator('#preview-schedule').click();
    await expect(page.locator('#schedule-preview')).toContainText('Jan 15, 2099');
    await page.locator('#save-schedule').click();
    await page.locator('#accept-confirm').click();
    await expect(page.locator('#schedule-dialog')).not.toBeVisible();
    const listing = await (await request.get(endpoint)).json();
    const row = listing.schedules.find(s => s.definition.label === 'Two week visit');
    savedId = row.id;
    expect(row.definition.end_day_offset).toBe(14);
    expect(row.definition.channel).toBe('tablet');
    await expect(page.locator('#schedule-list')).not.toContainText('Two week visit');
    const guest = page.locator('.tablet-visit').filter({hasText:'Two week visit'});
    await guest.locator('summary').click();
    await guest.getByRole('button',{name:'Edit guest',exact:true}).click();
    await expect(page.locator('#schedule-end-date')).toHaveValue('2099-01-15');
    await expect(page.locator('#schedule-occupied-calendar')).toBeVisible();
    await page.locator('#schedule-dialog').screenshot({path:testInfo.outputPath('guest-calendar.png')});
    await page.locator('#schedule-kind').selectOption('weekly');
    await expect(page.locator('#schedule-end-date-field')).toBeHidden();
    await expect(page.locator('#schedule-end-days')).toHaveValue('14');
    await page.locator('input[name="schedule-weekday"][value="0"]').check();
    await page.locator('#preview-schedule').click();
    await expect(page.locator('#schedule-form-status')).toContainText('overlaps its own next occurrence');
    await page.locator('#schedule-end-days').fill('7');
    const pending = page.waitForRequest(r => r.method() === 'POST' && r.url().includes('/schedules/'));
    await page.locator('#preview-schedule').click();
    await expect(page.locator('#schedule-form-status')).toContainText('Review these times');
    const weekly = (await pending).postDataJSON().definition;
    expect(weekly.date).toBe('');
    expect(weekly.end_date).toBe('');
    expect(weekly.end_day_offset).toBe(7);
  } finally {
    if(savedId) await request.post(`${endpoint}/${savedId}`, {data:{action:'delete'}});
    await request.post('/__wall/reset');
  }
});

test('Wall Tablet guests show occupied dates and reject overlaps without hiding existing access', async ({page,request}, testInfo) => {
  await request.post('/__wall/setup');
  const prefix='/api/hassio_ingress/browser-test', endpoint=`${prefix}/api/admin/pages/wall-room`;
  let id;
  try {
    await page.goto(`${prefix}/`);
    await page.locator('.page-card').filter({hasText:'Guestroom'}).getByRole('button',{name:'Guests',exact:true}).click();
    await page.getByRole('button',{name:'Add guest',exact:true}).click();
    await page.locator('#schedule-name').fill('Family A');
    await page.locator('#schedule-timezone').selectOption('UTC');
    await chooseDates(page, '2099-01-05', '2099-01-10');
    await page.locator('#schedule-start').fill('12:00');
    await page.locator('#schedule-end').fill('10:00');
    await page.locator('#save-schedule').click(); await page.locator('#accept-confirm').click();
    await expect(page.locator('#schedule-dialog')).toBeHidden();
    const listing=await (await request.get(`${endpoint}/schedules`)).json();
    id=listing.schedules.find(s=>s.definition.label==='Family A').id;
    await page.getByRole('button',{name:'Add guest',exact:true}).click();
    await page.locator('#schedule-name').fill('Family B');
    await page.locator('#schedule-timezone').selectOption('UTC');
    await page.locator('input[aria-label="Calendar month"]').fill('2099-01');
    const occupied=page.locator('#schedule-occupied-calendar');
    await expect(occupied.getByRole('button',{name:'2099-01-07: occupied time',exact:true})).toBeDisabled();
    await chooseDates(page, '2099-01-04', '2099-01-11', false);
    await expect(page.locator('#schedule-selection')).toContainText('cross an existing guest stay');
    for(const width of [390,820]) {
      await page.setViewportSize({width,height:1180});
      expect(await page.locator('#schedule-dialog').evaluate(el=>el.scrollWidth<=el.clientWidth)).toBe(true);
      await page.locator('#schedule-dialog').screenshot({path:testInfo.outputPath(`occupied-${width}.png`)});
    }
    await chooseDates(page, '2099-01-10', '2099-01-11');
    await expect(page.locator('#schedule-start')).toHaveAttribute('min','10:00');
    await page.locator('#schedule-start').fill('10:00');
    await page.locator('#schedule-end').focus();
    await expect(page.locator('#schedule-conflict')).toContainText('do not overlap');
    expect((await request.post(`${endpoint}/qurls`,{data:{label:'Bypass',lifetime:'1h'}})).status()).toBe(400);
    const saved=await (await request.get(endpoint)).json();
    expect((await request.post(endpoint,{data:{...saved,wall_tablet:false}})).status()).toBe(400);
    expect((await (await request.get(endpoint)).json()).access_grants).toEqual(saved.access_grants);
    expect((await request.post(endpoint,{data:{...saved,wall_tablet:false,access_mode_confirmation:'SWITCH'}})).status()).toBe(200);
    const switched=await (await request.get(endpoint)).json();
    expect(switched.access_grants).toEqual([]);
    expect((await (await request.get(`${endpoint}/tablets`)).json()).tablets).toEqual([]);
  } finally {
    if(id) await request.post(`${endpoint}/schedules/${id}`,{data:{action:'delete'}});
    await request.post('/__wall/reset');
  }
});

test('QR cards can be ordered in Edit, assigned to an area, and settings hide when mode is off', async ({page,request},testInfo)=>{
  await request.post('/__wall/setup');
  const prefix='/api/hassio_ingress/browser-test', endpoint=`${prefix}/api/admin/pages/wall-room`;
  try {
    await page.goto(`${prefix}/`);
    await page.locator('.page-card').filter({hasText:'Guestroom'}).getByRole('button',{name:'Edit',exact:true}).click();
    await expect(page.locator('#wall-tablet-options')).toBeVisible();
    await expect(page.locator('#tablet-wifi-between-visits')).toHaveCount(0);
    const qr=page.locator('[data-entity-id="wall-access"]');
    await expect(qr).toBeVisible();
    await qr.getByRole('button',{name:'Move Use controls on your phone up',exact:true}).click();
    await qr.getByLabel('Area group').selectOption({label:'Garden'});
    await page.locator('#group-by-area').check();
    await page.locator('#save').click();
    await expect.poll(async()=> (await (await request.get(endpoint)).json()).tablet_card_order[0]).toBe('wall-access');
    const saved=await (await request.get(endpoint)).json();
    expect(saved.tablet_card_areas['wall-access'].area_name).toBe('Garden');
    expect(saved.resources.some(r=>r.domain==='wall_qr')).toBe(false);
    await page.locator('.page-card').filter({hasText:'Guestroom'}).getByRole('button',{name:'Edit',exact:true}).click();
    await page.locator('#wall-tablet').uncheck();
    await expect(page.locator('#wall-tablet-options')).toBeHidden();
    await expect(page.locator('[data-entity-id="wall-access"]')).toHaveCount(0);
    await page.locator('#wall-tablet').check();
    await expect(page.locator('#tablet-wifi-enabled')).toBeChecked();
    await expect(page.locator('[data-entity-id="wall-wifi"]')).toBeVisible();
    await page.locator('#save').click();
    const preview=await (await request.post(`${endpoint}/preview`,{data:{}})).json();
    await page.goto(`${prefix}/${preview.preview_url}`);
    await expect(page.locator('[data-resource-id="wall-access"]')).toBeVisible();
    await expect(page.locator('.resource-area').filter({has:page.locator('[data-resource-id="garden"]')}).locator('[data-resource-id="wall-access"]')).toBeVisible();
    expect(await page.locator('[data-resource-id="wall-access"] .wall-qr-toggle').evaluate(el=>el.getBoundingClientRect().height)).toBeLessThan(80);
    await page.screenshot({path:testInfo.outputPath('compact-qr-preview.png')});
  }finally { await request.post('/__wall/reset'); }
});

test('calendar selects a same-day slot and a cross-month stay; Start now uses save time', async({page,request},testInfo)=>{
  await request.post('/__wall/setup');
  const prefix='/api/hassio_ingress/browser-test',endpoint=`${prefix}/api/admin/pages/wall-room/schedules`;
  try {
    await page.goto(`${prefix}/`);
    await page.locator('.page-card').filter({hasText:'Guestroom'}).getByRole('button',{name:'Guests',exact:true}).click();
    await page.getByRole('button',{name:'Add guest',exact:true}).click();
    await page.locator('#schedule-name').fill('Calendar test');
    await page.locator('#schedule-timezone').selectOption('UTC');
    await chooseDates(page,'2099-01-31','2099-02-02');
    await expect(page.locator('#schedule-selection')).toContainText('2099-01-31 → 2099-02-02');
    await page.locator('#preview-schedule').click();
    await expect(page.locator('#schedule-preview')).toContainText('Feb 2, 2099');
    await chooseDates(page,'2099-02-05','2099-02-05');
    await page.locator('#schedule-start').fill('10:00');await page.locator('#schedule-end').fill('12:00');
    await page.locator('#preview-schedule').click();
    await expect(page.locator('#schedule-preview')).toContainText('Feb 5, 2099');
    const today=new Date().toISOString().slice(0,10),tomorrow=new Date(Date.now()+86400000).toISOString().slice(0,10);
    await chooseDates(page,today,tomorrow);
    await page.locator('#schedule-now').check();
    await expect(page.locator('#schedule-start')).toBeDisabled();
    await expect(page.locator('#schedule-end')).toBeEnabled();
    await page.locator('#schedule-end').fill('12:00');
    const before=Date.now()/1000;
    await page.locator('#save-schedule').click();await page.locator('#accept-confirm').click();
    await expect(page.locator('#schedule-dialog')).toBeHidden();
    const list=await(await request.get(endpoint)).json(),row=list.schedules.find(s=>s.definition.label==='Calendar test');
    expect(row.definition.start_now_at).toBeGreaterThanOrEqual(before-1);
    expect(row.definition.end_time).toBe('12:00');
    await request.post(`${endpoint}/${row.id}`,{data:{action:'delete'}});
  }finally{await request.post('/__wall/reset');}
});

test('guest colors, diagonal changeovers and selected stays agree across calendars', async ({page,request},testInfo)=>{
  await request.post('/__wall/setup');
  const prefix='/api/hassio_ingress/browser-test', endpoint=`${prefix}/api/admin/pages/wall-room/schedules`, ids=[];
  try {
    for(const [label,date,end_date,start_time,end_time] of [
      ['Family A','2099-01-05','2099-01-10','12:00','10:00'],
      ['Family B','2099-01-10','2099-01-13','10:00','09:00'],
      ['Day visitor','2099-01-15','2099-01-15','10:00','14:00'],
      ['Midnight stay','2099-01-20','2099-01-22','00:00','00:00'],
    ]) {
      const result=await request.post(endpoint,{data:{action:'save',definition:{label,date,end_date,start_time,end_time,kind:'once',timezone:'UTC',channel:'tablet',delivery:'at_start',verification_required:false}}});
      expect(result.ok(),await result.text()).toBe(true);
    }
    const listing=await(await request.get(endpoint)).json();ids.push(...listing.schedules.map(s=>s.id));
    await page.goto(`${prefix}/`);
    await page.locator('.page-card').filter({hasText:'Guestroom'}).getByRole('button',{name:'Guests',exact:true}).click();
    const calendar=page.locator('#tablet-guest-calendar');
    const familyA=page.locator('#tablet-visit-list .tablet-visit').filter({hasText:'Family A'});
    const familyB=page.locator('#tablet-visit-list .tablet-visit').filter({hasText:'Family B'});
    await familyA.locator('summary').click();
    const cell=date=>calendar.locator(`[data-date="2099-01-${date}"]`);
    expect(listing.timezone).toBe('UTC');
    for(const [day,pattern] of [['05','arrival'],['06','full'],['10','changeover'],['13','departure'],['15','same-day'],['20','full']]) await expect(cell(day)).toHaveAttribute('data-occupancy',pattern);
    await expect(cell('22')).not.toHaveClass(/occupied/);
    await expect(calendar.locator('.selected-guest-day')).toHaveCount(6);
    const colorA=await familyA.evaluate(el=>el.style.getPropertyValue('--guest-color'));
    const colorB=await familyB.evaluate(el=>el.style.getPropertyValue('--guest-color'));
    expect(colorA).not.toBe(colorB);
    const background=await cell('10').evaluate(el=>el.style.getPropertyValue('--booking-background'));
    expect(background).toContain(colorA);expect(background).toContain(colorB);
    await familyB.locator('summary').click();
    await expect(calendar.locator('.selected-guest-day')).toHaveCount(4);
    await expect(cell('05')).not.toHaveClass(/selected-guest-day/);
    await expect(calendar.locator('.calendar-detail')).toContainText('Selected guest: Family B');
    await cell('10').click();
    await expect(calendar.locator('.calendar-detail')).toContainText('Family A');
    await expect(calendar.locator('.calendar-detail')).toContainText('Family B');
    await page.setViewportSize({width:820,height:1180});
    await calendar.screenshot({path:testInfo.outputPath('colored-calendar.png')});
    await page.getByRole('button',{name:'Add guest',exact:true}).click();
    await page.locator('#schedule-timezone').selectOption('UTC');
    await page.locator('#schedule-occupied-calendar input[type="month"]').fill('2099-01');
    const formCalendar=page.locator('#schedule-occupied-calendar');
    await expect(formCalendar.locator('[data-date="2099-01-10"]')).toHaveAttribute('data-occupancy','changeover');
    expect(await formCalendar.locator('[data-date="2099-01-10"]').evaluate(el=>el.style.getPropertyValue('--booking-background'))).toContain(colorA);
    expect(await page.locator('#schedule-name').evaluate(el=>Boolean(el.compareDocumentPosition(document.getElementById('schedule-occupied-calendar')) & Node.DOCUMENT_POSITION_FOLLOWING))).toBe(true);
    for(const width of [390,820]) {
      await page.setViewportSize({width,height:1180});
      expect(await page.locator('#schedule-dialog').evaluate(el=>el.scrollWidth<=el.clientWidth)).toBe(true);
      await page.locator('#schedule-dialog').screenshot({path:testInfo.outputPath(`colored-form-${width}.png`)});
    }
  } finally {
    for(const id of ids) await request.post(`${endpoint}/${id}`,{data:{action:'delete'}});
    await request.post('/__wall/reset');
  }
});


test('early local invitation explains start without consuming the one-time link', async ({page, request}) => {
  const setup = await (await request.post('/__wall/setup')).json();
  try {
    await request.post('/__wall/early');
    const early = await page.goto(setup.guest_url);
    expect(early.status()).toBe(403);
    await expect(page.getByRole('heading',{name:'Your access has not started yet'})).toBeVisible();
    await expect(page.getByText(/Please open this same link then/)).toBeVisible();
    await expect(page.getByText(/UTC/)).toBeVisible();
    expect((await page.context().cookies()).some(c => c.name === 'access_pages_guest')).toBe(false);
    const bad = await request.get(setup.guest_url.replace(/bootstrap=.*/, 'bootstrap=' + 'x'.repeat(43)));
    expect(bad.status()).toBe(401);
    expect(await bad.text()).not.toContain('starts_at');
    await page.reload();
    await expect(page.getByRole('heading',{name:'Your access has not started yet'})).toBeVisible();
    await request.post('/__wall/start-early');
    await page.goto(setup.guest_url);
    await expect(page.getByRole('heading',{name:'Guestroom',exact:true})).toBeVisible();
    expect((await page.context().cookies()).some(c => c.name === 'access_pages_guest')).toBe(true);
    await expect(page.locator('.wall-qr-card')).toHaveCount(0);
  } finally { await request.post('/__wall/reset'); }
});

test('guest sharing shows local scope, downloads the same QR, emails and clears at expiry', async ({page, request}, testInfo) => {
  const setup = await (await request.post('/__wall/setup')).json();
  const prefix = '/api/hassio_ingress/browser-test';
  const endpoint = `${prefix}/api/admin/pages/wall-room/schedules`;
  const now = Math.floor(Date.now()/1000), end = now + 120;
  const definition = {label:'Family stay', channel:'tablet', timezone:'UTC',kind:'once',date:new Date().toISOString().slice(0,10),start_time:'00:00',end_time:'23:59',end_day_offset:0};
  let emailed;
  // UI boundary fixture; real sharing authorization and unchanged grants are covered by GuestSharingTests.
  await page.route('**/api/admin/pages/wall-room/schedules**', async route => {
    const req=route.request();
    if(req.method()==='GET') return route.fulfill({json:{schedules:[
      {id:'active-test',guest_id:'family',status:'enabled',definition,upcoming:[],impact:{active:1},share_available_until:end},
      {id:'future-test',guest_id:'future',status:'enabled',definition:{...definition,label:'Next guest'},upcoming:[{start:now+86400}],impact:{active:0}}
    ],guests:[],scheduled_grants:{},active_invitations:[],smtp_configured:true,supported:true,timezone:'UTC',timezones:['UTC'],max_lifetime_days:30}});
    const body=req.postDataJSON();
    if(body.action==='availability') return route.fulfill({json:{windows:[]}});
    if(body.action==='share_guest') return route.fulfill({json:{url:setup.guest_url,start:now-1,end,timezone:'UTC',language:'en'}});
    if(body.action==='email_guest') { emailed=body; return route.fulfill({json:{sent:true}}); }
    return route.continue();
  });
  try {
    await page.goto(`${prefix}/`);
    await page.locator('.page-card').filter({hasText:'Guestroom'}).getByRole('button',{name:'Guests',exact:true}).click();
    const next=page.locator('[data-schedule-id="future-test"]'); await next.locator('summary').click();
    await expect(next.getByRole('button',{name:'Share guest access'})).toBeDisabled();
    await expect(next).toContainText('Guest access will be available to share on');
    const active=page.locator('[data-schedule-id="active-test"]'); await active.locator('summary').click();
    await active.getByRole('button',{name:'Share guest access'}).click();
    const dialog=page.locator('#tablet-share-dialog');
    await expect(dialog).toContainText('Works only when connected to the local network');
    await dialog.getByText('Show QR code',{exact:true}).click();
    await expect(dialog.getByRole('img',{name:'Guest access QR'})).toBeVisible();
    const [download]=await Promise.all([page.waitForEvent('download'),dialog.getByRole('button',{name:'Download QR'}).click()]);
    expect(download.suggestedFilename()).toBe('access-pages-guest-qr.svg');
    await dialog.getByLabel('Guest email').fill('guest@example.test');
    await dialog.getByRole('button',{name:'Email invitation'}).click();
    await expect(dialog).toContainText('Invitation emailed');
    expect(emailed).toEqual({action:'email_guest',email:'guest@example.test'});
    for(const width of [390,820]) {
      await page.setViewportSize({width,height:1180});
      expect(await dialog.evaluate(el=>el.scrollWidth<=el.clientWidth)).toBe(true);
      await dialog.screenshot({path:testInfo.outputPath(`share-${width}.png`)});
    }
    await page.clock.install(); await page.clock.fastForward(121000);
    await expect(dialog).toContainText('This guest stay has ended');
    await expect(dialog.locator('svg')).toHaveCount(0);
    await expect(dialog.getByRole('button',{name:'Copy guest link'})).toHaveCount(0);
  } finally { await request.post('/__wall/reset'); }
});
