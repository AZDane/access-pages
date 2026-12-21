const {test, expect} = require('@playwright/test');
const prefix = '/api/hassio_ingress/browser-test';
const makePage = id => ({id, title: 'Arrange room', description: 'Welcome', group_by_area: true,
  columns: '2', compact_cards: true, show_branding: false, expandable_details: true,
  translations: {da: {title: 'Værelse'}},
  resources: [['garden', 'Garden light'], ['patio', 'Patio light'], ['other', 'Other light']]
    .map(([id, name]) => ({id, name, entity_id: `switch.${id}`, domain: 'switch',
      actions: ['turn_on', 'turn_off'].map(id => ({id, service: id, name: id === 'turn_on' ? 'Turn on' : 'Turn off'}))}))});
async function start(page, request, id) {
  await page.setViewportSize({width: 1280, height: 1000});
  const response = await request.post(`${prefix}/api/admin/pages`, {data: makePage(id)});
  expect(response.status()).toBe(201);
  const saved = await response.json();
  const preview = await (await request.post(`${prefix}/api/admin/pages/${id}/preview`, {data: {}})).json();
  await page.goto(`${prefix}/${preview.preview_url}`);
  await expect(page.locator('.resource-card')).toHaveCount(3);
  await page.getByRole('button', {name: 'Arrange layout', exact: true}).click();
  const frame = page.frameLocator('iframe[title="Editable guest layout"]');
  await expect(frame.getByRole('button', {name: 'Move Garden light down', exact: true})).toBeVisible();
  return {frame, saved, endpoint: `${prefix}/api/admin/pages/${id}`};
}
const ids = frame => frame.locator('.resource-card').evaluateAll(cards => cards.map(c => c.dataset.resourceId));

test('owner arranges and saves through ingress, with accurate sizes and commands paused', async ({page, request}) => {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const {frame, saved, endpoint} = await start(page, request, 'arrange-save');
  const calls = (await (await request.get('/__calls')).json()).length;
  await frame.getByRole('button', {name: 'Move Garden light down', exact: true}).click();
  await expect.poll(() => ids(frame)).toEqual(['patio', 'garden', 'other']);
  await frame.getByRole('button', {name: 'Move Hall area up', exact: true}).click();
  await expect.poll(() => ids(frame)).toEqual(['other', 'patio', 'garden']);
  await page.getByLabel('Columns', {exact: true}).selectOption('3');
  await page.getByLabel('Compact cards', {exact: true}).uncheck();
  for (const [value, width] of [['phone', 390], ['portrait', 768], ['landscape', 1024]]) {
    await page.getByLabel('Preview size').selectOption(value);
    await expect.poll(() => frame.locator('body').evaluate(() => innerWidth)).toBe(width);
    expect(await frame.locator('body').evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  }
  await expect(frame.locator('#resources')).toHaveAttribute('data-columns', '3');
  await frame.locator('.action-grid button:not([disabled])').first().evaluate(button => button.click());
  expect((await (await request.get('/__calls')).json()).length).toBe(calls);
  await page.getByRole('button', {name: 'Save layout', exact: true}).click();
  await expect(page.getByRole('dialog', {name: 'Arrange layout'})).toHaveCount(0);
  const after = await (await request.get(endpoint)).json();
  expect(after.resources.map(r => r.id)).toEqual(['other', 'patio', 'garden']);
  expect(after.columns).toBe('3');
  expect(after.compact_cards).toBe(false);
  expect({...after, resources: saved.resources, columns: saved.columns, compact_cards: saved.compact_cards}).toEqual(saved);
  await page.reload();
  await expect(page.locator('#resources')).toHaveAttribute('data-columns', '3');
  await page.locator('.action-grid button:not([disabled])').first().click();
  await expect.poll(async () => (await (await request.get('/__calls')).json()).length).toBe(calls + 1);
  expect(errors).toEqual([]);
});

test('pointer drag reorders within areas, cancel discards, and concurrent edits are retained', async ({page, request}) => {
  const {frame, saved, endpoint} = await start(page, request, 'arrange-cancel');
  const handle = frame.getByRole('button', {name: 'Drag Garden light', exact: true});
  const target = frame.locator('[data-resource-id="patio"]');
  await handle.scrollIntoViewIfNeeded();
  const a = await handle.boundingBox();
  const b = await target.boundingBox();
  await page.mouse.move(a.x + a.width / 2, a.y + a.height / 2);
  await page.mouse.down();
  await page.mouse.move(b.x + b.width / 2, b.y + b.height - 8, {steps: 10});
  await page.mouse.up();
  await expect.poll(() => ids(frame)).toEqual(['patio', 'garden', 'other']);
  await page.getByRole('button', {name: 'Cancel', exact: true}).click();
  expect(await (await request.get(endpoint)).json()).toEqual(saved);
  await page.getByRole('button', {name: 'Arrange layout', exact: true}).click();
  await frame.getByRole('button', {name: 'Move Garden light down', exact: true}).click();
  expect((await request.post(endpoint, {data: {...saved, columns: '4'}})).ok()).toBe(true);
  await page.getByRole('button', {name: 'Save layout', exact: true}).click();
  await expect(page.locator('.layout-message')).toContainText('changed elsewhere');
  expect((await (await request.get(endpoint)).json()).columns).toBe('4');
  await page.getByRole('button', {name: 'Cancel', exact: true}).click();
});

test('layout route requires owner access and rejects permission changes or incomplete order', async ({request}) => {
  const id = 'arrange-boundary';
  const saved = await (await request.post(`${prefix}/api/admin/pages`, {data: makePage(id)})).json();
  const expected = Object.fromEntries(['resources', 'group_by_area', 'columns', 'compact_cards'].map(k => [k, saved[k]]));
  const data = {expected, order: ['other', 'garden', 'patio'], columns: '3', compact_cards: false};
  const endpoint = `${prefix}/api/admin/pages/${id}/layout`;
  const preview = await (await request.post(`${prefix}/api/admin/pages/${id}/preview`, {data: {}})).json();
  const token = new URL(preview.preview_url, 'https://example.test').searchParams.get('preview_token');
  expect((await request.post(`/api/admin/pages/${id}/layout?preview_token=${encodeURIComponent(token)}`, {data})).status()).toBe(401);
  for (const invalid of [{...data, resources: []}, {...data, order: ['other', 'garden']},
    {...data, order: ['other', 'garden', 'garden']}, {...data, compact_cards: 'true'}]) {
    expect((await request.post(endpoint, {data: invalid})).status()).toBe(400);
  }
  expect(await (await request.get(`${prefix}/api/admin/pages/${id}`)).json()).toEqual(saved);
});

test('touch drag works and hiding handles shows the final card spacing', async ({page, request, context}) => {
  const {frame} = await start(page, request, 'arrange-touch');
  const handle = frame.getByRole('button', {name: 'Drag Garden light', exact: true});
  await handle.scrollIntoViewIfNeeded();
  const a = await handle.boundingBox();
  const b = await frame.locator('[data-resource-id="patio"]').boundingBox();
  const cdp = await context.newCDPSession(page);
  await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x: a.x + 20, y: a.y + 20}]});
  await cdp.send('Input.dispatchTouchEvent', {type: 'touchMove', touchPoints: [{x: b.x + b.width / 2, y: b.y + b.height - 12}]});
  await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
  await expect.poll(() => ids(frame)).toEqual(['patio', 'garden', 'other']);
  await expect.poll(() => frame.locator('[data-resource-id="patio"]').evaluate(card => card.offsetHeight)).toBeGreaterThan(100);
  const height = await frame.locator('[data-resource-id="patio"]').evaluate(card => card.offsetHeight);
  await page.getByLabel('Show arrange handles').uncheck();
  await expect(handle).toBeHidden();
  expect(await frame.locator('[data-resource-id="patio"]').evaluate(card => card.offsetHeight)).toBeLessThan(height);
  await page.getByRole('button', {name: 'Cancel', exact: true}).click();
});
