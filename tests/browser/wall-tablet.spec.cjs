const {test, expect} = require('@playwright/test');
test('wall pairing, QR separation, responsive layout, offline expiry and revocation', async ({page, browser, request}) => {
  const setup = await (await request.post('/__wall/setup')).json();
  const phones = [];
  try {
    await page.goto(setup.url);
    await expect(page.getByRole('button', {name: 'Pair this tablet'})).toBeVisible();
    expect(page.url()).not.toContain('#pair=');
    await page.getByRole('button', {name: 'Pair this tablet'}).click();
    const qr = page.locator('[data-resource-id="wall-access"] svg');
    await page.getByRole('button', {name:'Open room controls',exact:true}).click();
    await expect(qr).toBeVisible();
    await expect(page.getByText('Join Wi-Fi', {exact:true})).toBeVisible();
    const cookies = await page.context().cookies();
    const tabletCookie = cookies.find(c => c.name === 'access_pages_tablet');
    expect(tabletCookie).toMatchObject({secure:true,httpOnly:true,sameSite:'Strict'});
    await page.reload();
    await expect(qr).toBeHidden();
    await page.getByRole('button', {name:'Open room controls',exact:true}).click();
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
    await request.post('/__wall/inactive');
    await expect(page.getByText('No active guest stay',{exact:true})).toBeVisible();
    await expect(qr).toHaveCount(0);
    await expect(page.locator('[data-resource-id="garden"]')).toHaveCount(0);
    await page.getByRole('button', {name:'Join Wi-Fi',exact:true}).click();
    await expect(page.locator('[data-resource-id="wall-wifi"] svg')).toBeVisible();
    await page.context().setOffline(true);
    await expect(page.locator('.wall-qr-content svg')).toHaveCount(0);
    await page.context().setOffline(false);
    await expect(page.locator('[data-resource-id="wall-wifi"] svg')).toBeVisible();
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
    await frame.getByRole('button',{name:'Move Open room controls earlier',exact:true}).click();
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
    await page.getByRole('button',{name:'Replace tablet and generate QR',exact:true}).click();
    await page.locator('#accept-confirm').click();
    await expect(page.locator('#tablet-pair-result a')).toHaveAttribute('href', /#pair=/);
    await expect(page.getByRole('img', {name:'One-time tablet pairing QR'})).toBeVisible();
    await expect(page.locator('#tablet-pair-result')).toContainText('Owner setup only');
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
    await expect(page.locator('#tablet-pair-result')).toContainText('Pairing QR expired');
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
    await page.locator('#schedule-date').fill('2099-01-01');
    await page.locator('#schedule-end-date').fill('2099-01-15');
    await page.locator('#schedule-timezone').selectOption('UTC');
    await page.locator('#schedule-end').fill('09:00');
    await expect(page.locator('#schedule-limit-help')).toContainText('30 days');
    for (const viewport of [{width:390,height:844},{width:820,height:1180}]) {
      await page.setViewportSize(viewport);
      const dialog = page.locator('#schedule-dialog');
      expect(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
      await expect(page.locator('#schedule-end-date')).toBeVisible();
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
    await page.locator('#schedule-date').fill('2099-01-05');
    await page.locator('#schedule-end-date').fill('2099-01-10');
    await page.locator('#schedule-start').fill('12:00');
    await page.locator('#schedule-end').fill('10:00');
    await page.locator('#save-schedule').click(); await page.locator('#accept-confirm').click();
    await expect(page.locator('#schedule-dialog')).toBeHidden();
    const listing=await (await request.get(`${endpoint}/schedules`)).json();
    id=listing.schedules.find(s=>s.definition.label==='Family A').id;
    await page.getByRole('button',{name:'Add guest',exact:true}).click();
    await page.locator('#schedule-name').fill('Family B');
    await page.locator('#schedule-timezone').selectOption('UTC');
    await page.locator('#schedule-date').fill('2099-01-07');
    await page.locator('#schedule-end-date').fill('2099-01-11');
    await page.locator('#schedule-start').fill('12:00');
    await page.locator('#schedule-end').fill('10:00');
    const occupied=page.locator('#schedule-occupied-calendar');
    await occupied.getByRole('button',{name:'2099-01-07: occupied time',exact:true}).click();
    await expect(occupied.locator('.calendar-detail')).toContainText('Family A');
    await expect(page.locator('#schedule-conflict')).toContainText('cannot overlap');
    for(const width of [390,820]) {
      await page.setViewportSize({width,height:1180});
      expect(await page.locator('#schedule-dialog').evaluate(el=>el.scrollWidth<=el.clientWidth)).toBe(true);
      await page.locator('#schedule-dialog').screenshot({path:testInfo.outputPath(`occupied-${width}.png`)});
    }
    await page.locator('#schedule-date').fill('2099-01-10');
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
