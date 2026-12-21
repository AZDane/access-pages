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

test('owner arranges tablet QR placeholders and manages pairing without exposing Wi-Fi in Preview', async ({page,request}) => {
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
    await page.getByRole('button',{name:'Manage tablets and Wi-Fi',exact:true}).click();
    await expect(page.getByText('Browser tablet',{exact:false})).toBeVisible();
    await page.getByLabel('Tablet name',{exact:true}).fill('Owner test tablet');
    await page.getByRole('button',{name:'Create one-time pairing link',exact:true}).click();
    await expect(page.locator('#tablet-pair-result a')).toHaveAttribute('href', /#pair=/);
    await expect(page.locator('#tablet-password')).toHaveValue('');
  } finally { await request.post('/__wall/reset'); }
});
