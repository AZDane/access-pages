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
    await expect(qr).toBeVisible();
    await expect(page.getByText('Join Wi-Fi', {exact:true})).toBeVisible();
    const cookies = await page.context().cookies();
    const tabletCookie = cookies.find(c => c.name === 'access_pages_tablet');
    expect(tabletCookie).toMatchObject({secure:true,httpOnly:true,sameSite:'Strict'});
    await page.reload();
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
    await expect(page.getByText('No active visit',{exact:true})).toBeVisible();
    await expect(qr).toHaveCount(0);
    await expect(page.locator('[data-resource-id="garden"]')).toHaveCount(0);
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
    await page.getByRole('button',{name:'Open Wall Tablet setup',exact:true}).click();
    await expect(page.getByText('Browser tablet',{exact:false})).toBeVisible();
    await page.getByLabel('Tablet name',{exact:true}).fill('Owner test tablet');
    await page.clock.install();
    await page.getByRole('button',{name:'Generate pairing QR',exact:true}).click();
    await expect(page.locator('#tablet-pair-result a')).toHaveAttribute('href', /#pair=/);
    await expect(page.getByRole('img', {name:'One-time tablet pairing QR'})).toBeVisible();
    await expect(page.locator('#tablet-pair-result')).toContainText('Owner setup only');
    for (const viewport of [{width:390,height:844},{width:820,height:1180},{width:1180,height:820}]) {
      await page.setViewportSize(viewport);
      expect(await page.locator('#tablet-dialog').evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
      expect((await page.getByRole('img', {name:'One-time tablet pairing QR'}).boundingBox()).width).toBeGreaterThan(180);
      await page.locator('#tablet-dialog').screenshot({path:testInfo.outputPath(`tablet-setup-${viewport.width}.png`)});
    }
    await page.getByRole('button',{name:'3. Wi-Fi (optional)',exact:true}).click();
    const checkbox = page.locator('#tablet-hidden');
    expect((await checkbox.boundingBox()).width).toBeLessThan(30);
    expect((await checkbox.boundingBox()).height).toBeLessThan(30);
    await page.locator('#tablet-dialog').screenshot({path:testInfo.outputPath('tablet-wifi.png')});
    await page.getByRole('button',{name:'1. Pair a tablet',exact:true}).click();
    await page.clock.fastForward(601000);
    await expect(page.locator('#tablet-pair-result')).toContainText('Pairing QR expired');
    await expect(page.locator('#tablet-pair-result svg')).toHaveCount(0);
    await page.getByRole('button',{name:'Close',exact:true}).click();
    await expect(page.locator('#tablet-pair-result')).toBeEmpty();
    await expect(page.locator('#tablet-password')).toHaveValue('');
  } finally { await request.post('/__wall/reset'); }
});

test('owner schedules and edits multi-day visits with responsive date fields', async ({page,request}) => {
  await request.post('/__wall/setup');
  const prefix = '/api/hassio_ingress/browser-test';
  const endpoint = `${prefix}/api/admin/pages/wall-room/schedules`;
  let savedId;
  try {
    await page.goto(`${prefix}/`);
    const card = page.locator('.page-card').filter({hasText:'Guestroom'});
    await card.getByRole('button',{name:'Wall Tablet',exact:true}).click();
    await page.getByRole('button',{name:'2. Visits',exact:true}).click();
    await page.getByRole('button',{name:'Add visit',exact:true}).click();
    await expect(page.getByRole('heading',{name:'Add visit',exact:true})).toBeVisible();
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
    await guest.getByRole('button',{name:'Edit visit',exact:true}).click();
    await expect(page.locator('#schedule-end-date')).toHaveValue('2099-01-15');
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
