const {test: base, expect} = require('@playwright/test');

const test = base.extend({
  browserFailures: [async ({context}, use) => {
    const errors = [];
    context.on('page', page => page.on('pageerror', error => errors.push(error.message)));
    context.on('response', response => {
      if (response.status() >= 500) errors.push(`${response.status()} ${new URL(response.url()).pathname}`);
    });
    await use();
    expect(errors, 'Unhandled browser errors or server failures').toEqual([]);
  }, {auto: true}],
});

const guestRoot = '/g/page-a/grant_aaaaaaaaaaaaaaaa/';
const invitation = guestRoot + '?bootstrap=bootstrap-secret-a-1234567890';

// Browser contexts are fresh for each test. Each journey owns different page
// data; retries are disabled so a second attempt cannot hide state-dependent bugs.
test.beforeEach(async ({context}) => {
  await context.route('**/*', route => {
    const url = new URL(route.request().url());
    return url.hostname === '127.0.0.1' ? route.continue() : route.abort();
  });
});

test('owner creates, edits and previews a page inside an ingress iframe', async ({page, request}) => {
  const escapedRequests = [];
  page.on('request', req => {
    const path = new URL(req.url()).pathname;
    if (path.startsWith('/api/admin/') || path.startsWith('/static/')) escapedRequests.push(path);
  });
  expect((await request.get('/api/admin/pages')).status()).toBe(401);
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.getByRole('button', {name: '+ New page', exact: true}).click();
  await app.getByLabel('Page name', {exact: true}).fill('Browser owner');
  await app.locator('#open-picker').click();
  await app.locator('#picker-search').fill('Other light');
  await app.getByRole('checkbox', {name: /Other light/}).check();
  await app.getByRole('button', {name: 'Apply selections', exact: true}).click();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await app.getByLabel('Description shown to the guest').fill('Saved through real ingress');
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await page.reload();
  await app.locator('.page-card').filter({hasText: 'Browser owner'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await expect(app.getByLabel('Description shown to the guest')).toHaveValue('Saved through real ingress');
  await app.locator('#preview').click();
  await expect(app.getByRole('heading', {name: 'Browser owner', exact: true})).toBeVisible();
  await expect(app.getByText('Saved through real ingress', {exact: true})).toBeVisible();
  const count = (await (await request.get('/__calls')).json()).length;
  await app.getByRole('button', {name: 'Turn on', exact: true}).click();
  await expect.poll(async () => (await (await request.get('/__calls')).json()).length).toBe(count + 1);
  await app.getByRole('button', {name: '← Back to Access Pages', exact: true}).click();
  await expect(app.getByRole('heading', {name: 'Pages', exact: true})).toBeVisible();
  expect(escapedRequests).toEqual([]);
});

test('compact cards work with Areas on desktop and reduce mobile scrolling', async ({page, request}) => {
  await page.setViewportSize({width: 1280, height: 900});
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.getByRole('button', {name: '+ New page', exact: true}).click();
  await app.getByLabel('Page name', {exact: true}).fill('Compact browser');
  await app.locator('#group-by-area').check();
  await app.locator('#compact-cards').check();
  await app.locator('#open-picker').click();
  await app.locator('#picker-search').fill('light');
  await app.getByRole('checkbox', {name: /Garden light/}).check();
  await app.getByRole('checkbox', {name: /Patio light/}).check();
  await app.getByRole('checkbox', {name: /Other light/}).check();
  await app.getByRole('button', {name: 'Apply selections', exact: true}).click();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await app.locator('#preview').click();
  await expect(app.locator('.resource-area > h2')).toHaveText(['Garden', 'Hall']);
  const cards = app.locator('.resource-card');
  await expect(cards).toHaveCount(3);
  const first = await cards.nth(0).boundingBox();
  const second = await cards.nth(1).boundingBox();
  expect(first).not.toBeNull();
  expect(second).not.toBeNull();
  expect(Math.abs(first.y - second.y)).toBeLessThan(3);
  expect(second.x).toBeGreaterThan(first.x);
  await expect(app.getByRole('button', {name: 'Turn on'})).toHaveCount(3);

  await page.setViewportSize({width: 390, height: 844});
  const mobileFirst = await cards.nth(0).boundingBox();
  const mobileSecond = await cards.nth(1).boundingBox();
  expect(mobileSecond.y).toBeGreaterThan(mobileFirst.y);
  expect(Math.abs(mobileSecond.x - mobileFirst.x)).toBeLessThan(3);
  await app.locator('#resources').evaluate((element) => element.classList.remove('compact-cards'));
  const defaultMobileFirst = await cards.nth(0).boundingBox();
  const defaultMobileSecond = await cards.nth(1).boundingBox();
  expect(defaultMobileFirst.height - mobileFirst.height).toBeGreaterThanOrEqual(10);
  expect(defaultMobileSecond.height - mobileSecond.height).toBeGreaterThanOrEqual(10);
  await app.locator('#resources').evaluate((element) => element.classList.add('compact-cards'));
  const button = await app.getByRole('button', {name: 'Turn on'}).first().boundingBox();
  expect(button.height).toBeGreaterThanOrEqual(44);
  const count = (await (await request.get('/__calls')).json()).length;
  await app.getByRole('button', {name: 'Turn on'}).nth(1).click();
  await expect.poll(async () => (await (await request.get('/__calls')).json()).length).toBe(count + 1);
});

test('preview requires saved settings and a lone compact card stays narrow', async ({page}) => {
  await page.setViewportSize({width: 1280, height: 900});
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.getByRole('button', {name: '+ New page', exact: true}).click();
  await app.getByLabel('Page name', {exact: true}).fill('One compact light');
  await app.locator('#open-picker').click();
  await app.locator('#picker-search').fill('Garden light');
  await app.getByRole('checkbox', {name: /Garden light/}).check();
  await app.getByRole('button', {name: 'Apply selections', exact: true}).click();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');

  await app.locator('#compact-cards').check();
  await app.locator('#preview').click();
  await expect(app.locator('#status')).toHaveText('Save page, then preview your changes.');
  await expect(app.locator('#status')).toHaveAttribute('role', 'status');
  await expect(app.locator('#compact-cards')).toBeVisible();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await app.locator('#preview').click();
  await expect(app.locator('#resources')).toHaveClass(/compact-cards/);
  const card = await app.locator('.resource-card').boundingBox();
  expect(card).not.toBeNull();
  expect(card.width).toBeLessThan(500);

  await page.setViewportSize({width: 390, height: 844});
  const mobileCard = await app.locator('.resource-card').boundingBox();
  expect(mobileCard.width).toBeGreaterThan(280);
  expect(await app.locator('.resource-card').evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true);
});

test('optional Home Assistant appearance keeps guest controls legible in both color modes', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.goto(invitation);
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'midnight');
  await expect(page.locator('.ha-entity-icon')).toHaveCount(0);

  // Replace only the selected HTML theme value before the module starts.
  // The production allowlist and guest shell are covered by test_themes.py.
  await page.route(/\/g\/page-a\/grant_aaaaaaaaaaaaaaaa\/$/, async route => {
    const response = await route.fetch();
    const body = (await response.text()).replace('data-theme="midnight"', 'data-theme="home_assistant"');
    await route.fulfill({response, body});
  });
  await page.emulateMedia({colorScheme: 'light'});
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'home_assistant');
  await expect(page.locator('.ha-entity-icon')).toHaveCount(1);
  await expect(page.getByRole('button', {name: 'Turn on', exact: true})).toBeVisible();
  const light = await page.evaluate(() => ({
    background: getComputedStyle(document.body).backgroundColor,
    button: getComputedStyle(document.querySelector('.action-grid button')).backgroundColor,
    overflow: document.documentElement.scrollWidth > innerWidth,
  }));
  expect(light).toEqual({background: 'rgb(250, 250, 250)', button: 'rgb(0, 109, 145)', overflow: false});

  await page.emulateMedia({colorScheme: 'dark'});
  const dark = await page.evaluate(() => ({
    background: getComputedStyle(document.body).backgroundColor,
    button: getComputedStyle(document.querySelector('.action-grid button')).backgroundColor,
    overflow: document.documentElement.scrollWidth > innerWidth,
  }));
  expect(dark).toEqual({background: 'rgb(17, 17, 17)', button: 'rgb(8, 122, 164)', overflow: false});
});

test('compact light stays in its grid slot when turning on reveals brightness', async ({page}) => {
  await page.setViewportSize({width: 1280, height: 900});
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.getByRole('button', {name: '+ New page', exact: true}).click();
  await app.getByLabel('Page name', {exact: true}).fill('Stable compact light');
  await app.locator('#group-by-area').check();
  await app.locator('#compact-cards').check();
  await app.locator('#open-picker').click();
  await app.locator('#picker-search').fill('light');
  await app.getByRole('checkbox', {name: /Garden light/}).check();
  await app.locator('#picker-search').fill('Test lamp');
  await app.getByRole('checkbox', {name: /Test lamp/}).check();
  await app.getByRole('button', {name: 'Apply selections', exact: true}).click();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await app.locator('#preview').click();

  const lamp = app.locator('.resource-card').filter({has: app.getByRole('heading', {name: 'Test lamp'})});
  const neighbor = app.locator('.resource-card').filter({has: app.getByRole('heading', {name: 'Garden light'})});
  await expect(lamp.locator('.range-parameter')).toHaveCount(0);
  const before = await lamp.boundingBox();
  const neighborBefore = await neighbor.boundingBox();
  expect(Math.abs(before.y - neighborBefore.y)).toBeLessThan(3);
  await lamp.getByRole('button', {name: 'Turn on'}).click();
  await expect(lamp.locator('.range-parameter')).toBeVisible();
  await expect(lamp).toHaveClass(/parameter-resource-card/);
  const after = await lamp.boundingBox();
  const neighborAfter = await neighbor.boundingBox();
  expect(Math.abs(after.y - neighborAfter.y)).toBeLessThan(3);
  expect(Math.abs(after.x - before.x)).toBeLessThan(3);
  expect(Math.abs(after.width - before.width)).toBeLessThan(3);
  expect(await lamp.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true);

  await page.setViewportSize({width: 390, height: 844});
  await expect(lamp.locator('.range-parameter')).toBeVisible();
  expect(await lamp.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true);
  await lamp.getByRole('button', {name: 'Turn off'}).click();
  await expect(lamp.locator('.range-parameter')).toHaveCount(0);
});

test('mobile guest can use only saved controls and loses access after owner revocation', async ({page, context, request}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.goto(invitation);
  await expect(page).toHaveURL(new RegExp(guestRoot + '$'));
  await expect(page.getByRole('heading', {name: 'Page A', exact: true})).toBeVisible();
  await expect(page.getByRole('button', {name: 'Turn off', exact: true})).toHaveCount(0);
  await expect(page.getByRole('button', {name: 'Turn on', exact: true})).toBeVisible();
  const cookie = (await context.cookies()).find(cookie => cookie.name === 'access_pages_guest');
  expect(cookie).toMatchObject({secure: true, httpOnly: true, sameSite: 'Lax', path: guestRoot});
  const count = (await (await request.get('/__calls')).json()).length;
  await page.getByRole('button', {name: 'Turn on', exact: true}).click();
  await expect.poll(async () => (await (await request.get('/__calls')).json()).length).toBe(count + 1);

  // Submit from the browser with its real session cookie. The backend must
  // reject a control absent from saved policy, even if the caller invents it.
  const denied = await page.evaluate(async root => (await fetch(root + 'api/access/page-a/garden/turn_off', {
    method: 'POST', headers: {'Content-Type': 'application/json', 'X-Guest-Request': '1'}, body: '{}',
  })).status, guestRoot);
  expect(denied).toBe(404);
  expect((await (await request.get('/__calls')).json()).length).toBe(count + 1);

  const owner = await context.newPage();
  await owner.goto('/ha');
  const app = owner.frameLocator('iframe[title="Access Pages"]');
  await app.locator('.page-card').filter({hasText: 'Page A'}).getByRole('button', {name: 'Guests', exact: true}).click();
  await app.getByRole('button', {name: 'Revoke this link', exact: true}).click();
  await app.locator('#confirm-dialog').getByRole('button', {name: 'Cancel', exact: true}).click();
  await expect(app.getByRole('button', {name: 'Revoke this link', exact: true})).toBeVisible();
  await app.getByRole('button', {name: 'Revoke this link', exact: true}).click();
  await app.locator('#accept-confirm').click();
  await expect(app.getByRole('button', {name: 'Revoke this link', exact: true})).toHaveCount(0);
  await page.bringToFront();
  await expect(page.locator('#status')).toContainText('expired or been revoked', {timeout: 15_000});
  await expect(page.locator('#resources')).toBeEmpty();
  const revoked = await page.evaluate(async root => (await fetch(root + 'api/access/page-a/garden/turn_on', {
    method: 'POST', headers: {'Content-Type': 'application/json', 'X-Guest-Request': '1'}, body: '{}',
  })).status, guestRoot);
  expect(revoked).toBe(401);
  expect((await (await request.get('/__calls')).json()).length).toBe(count + 1);
});

test('owner reviews unverified QR details and confirms the invitation recipient', async ({page}) => {
  await page.route('**/api/admin/guest-access', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({
      mode: 'local', local_mode_supported: true, local_config: null, local_status: {},
    }),
  }));
  await page.route('**/api/admin/pages/page-a/qr-requests', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({
      enabled: true, smtp_ready: true, local_ready: true, enablement_ready: true,
      qr_url: 'https://demo.duckdns.org:8443/request/' + 'A'.repeat(43),
      pending: [{id: 'req_' + 'A'.repeat(16), visitor_name: 'Test Visitor',
        visitor_email: 'visitor@example.test', expires_at: Date.now() / 1000 + 3600,
        notification: 'accepted'}],
      delivery_issues: [],
    }),
  }));
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.locator('.page-card').filter({hasText: 'Page A'}).getByRole('button', {name: 'Guests', exact: true}).click();
  const panel = app.locator('#qr-requests-panel');
  await expect(panel.getByRole('heading', {name: 'Guest request QR code'})).toBeVisible();
  await expect(panel).toContainText('The code never opens controls');
  await expect(panel.getByRole('img', {name: 'QR code to request guest access'})).toBeVisible();
  const downloadPromise = page.waitForEvent('download');
  await panel.getByRole('button', {name: 'Download request QR image'}).click();
  expect((await downloadPromise).suggestedFilename()).toBe('access-request-qr.svg');
  await panel.getByRole('button', {name: 'Review and create guest'}).click();
  await expect(app.locator('#qurl-label')).toHaveValue('Test Visitor');
  await expect(app.locator('#verification-email')).toHaveValue('visitor@example.test');
  await expect(app.locator('#verification-email')).not.toHaveAttribute('readonly', '');
  await expect(app.locator('#qr-request-review')).toContainText('not been verified');
  await expect(app.getByRole('button', {name: 'Create guest and email invitation'})).toBeVisible();
  let approvalBody;
  await page.route('**/api/admin/pages/page-a/qr-requests/approve', async route => {
    approvalBody = route.request().postDataJSON();
    await route.fulfill({status: 200, contentType: 'application/json',
      body: JSON.stringify({grant_id: 'grant_test', email_delivery: 'accepted'})});
  });
  await app.getByRole('button', {name: 'Create guest and email invitation'}).click();
  await expect(app.locator('#user-dialog-status')).toContainText('confirm the guest details');
  expect(approvalBody).toBeUndefined();
  await app.locator('#qr-owner-confirm').check();
  await app.locator('#verification-email').fill('confirmed@example.test');
  await expect(app.locator('#qr-owner-confirm')).not.toBeChecked();
  await app.locator('#qr-owner-confirm').check();
  await app.getByRole('button', {name: 'Create guest and email invitation'}).click();
  await expect.poll(() => approvalBody).toMatchObject({
    request_id: 'req_' + 'A'.repeat(16), label: 'Test Visitor',
    recipient_email: 'confirmed@example.test', lifetime: '24h',
  });
});

test('owner email link opens the specific pending request without granting access', async ({page}) => {
  await page.route('**/api/admin/guest-access', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({
      mode: 'local', local_mode_supported: true, local_config: null, local_status: {},
    }),
  }));
  await page.route('**/api/admin/pages/page-a/qr-requests', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({
      available: true, enabled: true, smtp_ready: true, local_ready: true,
      enablement_ready: true, qr_url: '',
      pending: [{id: 'req_' + 'A'.repeat(16), visitor_name: 'Visitor Claim',
        visitor_email: 'claimed@example.test', expires_at: Date.now() / 1000 + 3600,
        notification: 'accepted'}], delivery_issues: [],
    }),
  }));
  await page.goto('/ha?qr_page=page-a&qr_request=req_' + 'A'.repeat(16));
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await expect(app.locator('#qr-request-review')).toBeVisible();
  await expect(app.locator('#qr-claimed-name')).toHaveText('Visitor Claim');
  await expect(app.locator('#qr-claimed-email')).toHaveText('claimed@example.test');
  await expect(app.locator('#qr-owner-confirm')).not.toBeChecked();
});

test('App-wide QR setting off explains setup and hides page QR controls', async ({page}) => {
  await page.route('**/api/admin/guest-access', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({
      mode: 'local', local_mode_supported: true, local_config: null, local_status: {},
    }),
  }));
  await page.route('**/api/admin/pages/page-a/qr-requests', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({available: false}),
  }));
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.locator('.page-card').filter({hasText: 'Page A'}).getByRole('button', {name: 'Guests', exact: true}).click();
  await expect(app.locator('#qr-app-setup')).toBeVisible();
  await expect(app.locator('#qr-app-setup')).toContainText('qr_guest_requests_enabled');
  await expect(app.locator('#qr-enable')).toBeHidden();
  await expect(app.locator('#qr-pending-list')).toBeHidden();
});

test('owner cannot enable wall QR before Local Only HTTPS is configured', async ({page}) => {
  await page.route('**/api/admin/guest-access', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({
      mode: 'local', local_mode_supported: true, local_config: null, local_status: {},
    }),
  }));
  await page.route('**/api/admin/pages/page-a/qr-requests', route => route.fulfill({
    status: 200, contentType: 'application/json', body: JSON.stringify({
      enabled: false, smtp_ready: true, local_ready: false, enablement_ready: false,
      qr_url: '', pending: [], delivery_issues: [],
    }),
  }));
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.locator('.page-card').filter({hasText: 'Page A'}).getByRole('button', {name: 'Guests', exact: true}).click();
  const panel = app.locator('#qr-requests-panel');
  await expect(panel.getByRole('heading', {name: 'Set up the guest HTTPS address'})).toBeVisible();
  await expect(panel.getByRole('button', {name: 'Enable request QR code'})).toBeHidden();
  await expect(panel.getByRole('heading', {name: 'Pending requests'})).toBeHidden();
  await expect(panel.getByRole('heading', {name: 'Invitation delivery needs attention'})).toBeHidden();
  await panel.getByRole('button', {name: 'Open Local Only HTTPS setup'}).click();
  await expect(app.locator('#guest-access-panel')).toBeVisible();
  await expect(app.locator('#local-guest-settings')).toHaveAttribute('open', '');
});
