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

// A live refresh can still be in a route.fetch callback after the final
// assertion. Finish those callbacks before Playwright disposes their responses.
// Keep errors visible; do not use ignoreErrors or retry a failed journey.
test.afterEach(async ({context}) => {
  for (const page of context.pages()) await page.unrouteAll({behavior: 'wait'});
  await context.unrouteAll({behavior: 'wait'});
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
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Enter a page name.');
  await expect(app.locator('#editor')).toBeVisible();
  await app.getByLabel('Page name', {exact: true}).fill('Browser owner');
  await app.locator('#open-picker').click();
  await app.locator('#picker-search').fill('Other light');
  await app.getByRole('checkbox', {name: /Other light/}).check();
  await app.getByRole('button', {name: 'Apply selections', exact: true}).click();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await expect(app.locator('#editor')).toBeHidden();
  await expect(app.locator('.page-card').filter({hasText: 'Browser owner'})).toBeVisible();
  await app.locator('.page-card').filter({hasText: 'Browser owner'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await app.getByLabel('Description shown to the guest').fill('Saved through real ingress');
  await app.locator('#guest-columns').selectOption('3');
  await app.locator('#show-branding').uncheck();
  await expect(app.locator('#show-language-selector')).not.toBeChecked();
  await app.locator('#show-language-selector').check();
  await app.getByLabel('Default guest language', {exact: true}).selectOption('da');
  await app.locator('#expandable-details').check();
  await app.locator('#guest-translations-editor summary').click();
  await app.locator('#translation-language').selectOption('th');
  await app.getByLabel('Translated Room title', {exact: true}).fill('ห้องพัก');
  await app.getByLabel('Translated Welcome message', {exact: true}).fill('ยินดีต้อนรับ');
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await expect(app.locator('#editor')).toBeHidden();
  await page.reload();
  await app.locator('.page-card').filter({hasText: 'Browser owner'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await expect(app.getByLabel('Description shown to the guest')).toHaveValue('Saved through real ingress');
  await expect(app.locator('#guest-columns')).toHaveValue('3');
  await expect(app.locator('#show-branding')).not.toBeChecked();
  await expect(app.getByLabel('Default guest language', {exact: true})).toHaveValue('da');
  await expect(app.locator('#show-language-selector')).toBeChecked();
  await expect(app.locator('#expandable-details')).toBeChecked();
  await app.locator('#guest-translations-editor summary').click();
  await app.locator('#translation-language').selectOption('th');
  await expect(app.getByLabel('Translated Room title', {exact: true})).toHaveValue('ห้องพัก');
  await expect(app.getByLabel('Translated Welcome message', {exact: true})).toHaveValue('ยินดีต้อนรับ');
  await app.locator('#preview').click();
  await expect(app.getByRole('heading', {name: 'Browser owner', exact: true})).toBeVisible();
  await expect(app.getByText('Saved through real ingress', {exact: true})).toBeVisible();
  await expect(app.locator('#resources')).toHaveAttribute('data-columns', '3');
  await expect(app.locator('#guest-branding')).toBeHidden();
  await expect(app.locator('#guest-footer-branding')).toBeVisible();
  await expect(app.locator('html')).toHaveAttribute('lang', 'da');
  await app.locator('#guest-language').selectOption('th');
  await expect(app.getByRole('heading', {name: 'ห้องพัก', exact: true})).toBeVisible();
  await app.locator('#guest-language').selectOption('en');
  await expect(app.getByRole('heading', {name: 'Browser owner', exact: true})).toBeVisible();
  const count = (await (await request.get('/__calls')).json()).length;
  await app.getByRole('button', {name: 'Turn on', exact: true}).click();
  await expect.poll(async () => (await (await request.get('/__calls')).json()).length).toBe(count + 1);
  await app.getByRole('button', {name: '← Back to Access Pages', exact: true}).click();
  await expect(app.getByRole('heading', {name: 'Pages', exact: true})).toBeVisible();
  expect(escapedRequests).toEqual([]);
});

test('owner saves and reopens the Sony Bravia remote profile', async ({page}) => {
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.getByRole('button', {name: '+ New page', exact: true}).click();
  await app.getByLabel('Page name', {exact: true}).fill('Sony guest');
  await app.locator('#open-picker').click();
  await app.locator('#picker-search').fill('Sony remote');
  await app.getByRole('checkbox', {name: /Sony remote/}).check();
  await app.getByRole('button', {name: 'Apply selections', exact: true}).click();
  await expect(app.getByLabel('Remote integration')).toHaveValue('');
  await app.locator('#save').click();
  await expect(app.locator('#status')).toContainText('Choose the Remote integration');
  await app.getByLabel('Remote integration').selectOption('sony_bravia');
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await app.locator('.page-card').filter({hasText: 'Sony guest'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await expect(app.getByLabel('Remote integration')).toHaveValue('sony_bravia');
  await app.getByLabel('Remote integration').selectOption('apple_tv');
  await expect(app.getByRole('checkbox', {name: /command_mute/})).toHaveCount(0);
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await app.locator('.page-card').filter({hasText: 'Sony guest'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await expect(app.getByLabel('Remote integration')).toHaveValue('apple_tv');
});

test('compact cards work with Areas on desktop and remain usable on mobile', async ({page, request}) => {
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
  await app.locator('.page-card').filter({hasText: 'Compact browser'}).getByRole('button', {name: 'Preview', exact: true}).click();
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
  expect(defaultMobileSecond.y).toBeGreaterThan(defaultMobileFirst.y);
  expect(Math.abs(defaultMobileSecond.x - defaultMobileFirst.x)).toBeLessThan(3);
  expect(await cards.first().evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true);
  await app.locator('#resources').evaluate((element) => element.classList.add('compact-cards'));
  const button = await app.getByRole('button', {name: 'Turn on'}).first().boundingBox();
  expect(button.height).toBeGreaterThanOrEqual(44);
  const count = (await (await request.get('/__calls')).json()).length;
  await app.getByRole('button', {name: 'Turn on'}).nth(1).click();
  await expect.poll(async () => (await (await request.get('/__calls')).json()).length).toBe(count + 1);

  await app.getByRole('button', {name: '← Back to Access Pages', exact: true}).click();
  let broadAreasAvailable = false;
  await page.route('**/api/admin/discovery*', async route => {
    const response = await route.fetch();
    const data = await response.json();
    if (!broadAreasAvailable) {
      data.area_metadata_available = false;
      data.entities = data.entities.map(entity => ({...entity, area_id: '', area_name: ''}));
    } else {
      data.entities = data.entities.map(entity => ({
        ...entity, area_name: entity.area_name ? `${entity.area_name} refreshed` : '',
      }));
    }
    await route.fulfill({response, json: data});
  });
  await app.locator('.page-card').filter({hasText: 'Compact browser'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await expect(app.locator('.area-order-row')).toHaveCount(2);
  await expect(app.locator('.area-order-row')).toContainText(['Garden', 'Hall']);
  await app.getByRole('button', {name: 'Move Hall up'}).click();
  await expect(app.locator('.area-order-row').first()).toContainText('Hall');
  broadAreasAvailable = true;
  await app.getByRole('button', {name: 'Refresh', exact: true}).click();
  await expect(app.locator('.area-order-row').first()).toContainText('Hall refreshed');
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await page.reload();
  await app.locator('.page-card').filter({hasText: 'Compact browser'}).getByRole('button', {name: 'Preview', exact: true}).click();
  await expect(app.locator('.resource-area > h2')).toHaveText(['Hall', 'Garden']);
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

  await app.locator('.page-card').filter({hasText: 'One compact light'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await app.locator('#compact-cards').check();
  await app.locator('#preview').click();
  await expect(app.locator('#status')).toHaveText('Save page, then preview your changes.');
  await expect(app.locator('#status')).toHaveAttribute('role', 'status');
  await expect(app.locator('#compact-cards')).toBeVisible();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await app.locator('.page-card').filter({hasText: 'One compact light'}).getByRole('button', {name: 'Preview', exact: true}).click();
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
  const regularCard = await page.locator('.resource-card').boundingBox();
  expect(await page.locator('.action-grid').evaluate(element =>
    getComputedStyle(element).gridTemplateColumns.split(' ').length)).toBe(2);
  await page.locator('#resources').evaluate(element => element.classList.add('compact-cards'));
  const compactCard = await page.locator('.resource-card').boundingBox();
  expect(regularCard.height - compactCard.height).toBeGreaterThanOrEqual(16);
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
  await app.locator('.page-card').filter({hasText: 'Stable compact light'}).getByRole('button', {name: 'Preview', exact: true}).click();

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

test('guest media card offers contextual controls and an approved source list', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const commands = [];
  const player = {
    id: 'receiver', name: 'Living room receiver', domain: 'media_player',
    state: 'playing', state_attributes: {source: 'AUX1', media_title: 'Radio'},
    capabilities: {
      muted: false,
      volume: {min: 0, max: 100, step: 1, value: 34},
      source: {options: ['AUX1', 'HDMI 1'], value: 'AUX1'},
    },
    actions: ['media_play', 'media_pause', 'media_previous_track',
      'media_next_track', 'volume_mute', 'volume_set', 'select_source']
      .map(id => ({id, name: id.replaceAll('_', ' ')})),
  };
  await page.route('**/api/access/page-a', async route => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({response, json: {...data, resources: [player]}});
  });
  await page.route('**/api/access/page-a/receiver/*', async route => {
    const action = new URL(route.request().url()).pathname.split('/').pop();
    const payload = route.request().postDataJSON();
    commands.push({action, payload});
    if (action === 'volume_set') player.capabilities.volume.value = Math.round(payload.volume_level * 100);
    if (action === 'volume_mute') player.capabilities.muted = payload.is_volume_muted;
    if (action === 'select_source') {
      player.capabilities.source.value = payload.source;
      player.state_attributes.source = payload.source;
    }
    if (action === 'media_pause') player.state = 'paused';
    await route.fulfill({json: {success: true}});
  });
  await page.goto(invitation);
  const card = page.locator('.resource-card');
  const panelAlignment = await card.evaluate(element => {
    const actions = element.querySelector('.action-grid');
    const sound = element.querySelector('.parameter-group');
    return {
      widths: [actions.getBoundingClientRect().width, sound.getBoundingClientRect().width],
      padding: [getComputedStyle(actions).paddingLeft, getComputedStyle(sound).paddingLeft],
      border: getComputedStyle(actions).borderTopWidth,
    };
  });
  expect(Math.abs(panelAlignment.widths[0] - panelAlignment.widths[1])).toBeLessThan(1);
  expect(panelAlignment.padding[0]).toBe(panelAlignment.padding[1]);
  expect(panelAlignment.border).toBe('1px');
  await expect(card.getByRole('button', {name: 'media pause'})).toBeVisible();
  await expect(card.getByRole('button', {name: 'media play'})).toHaveCount(0);
  await expect(card.getByRole('button', {name: 'Mute', exact: true})).toBeVisible();
  await expect(card.getByRole('button', {name: 'Unmute', exact: true})).toHaveCount(0);
  await expect(card.getByRole('button', {name: 'media previous track'})).toBeVisible();
  await expect(card.getByRole('button', {name: 'media next track'})).toBeVisible();
  await card.getByLabel('Living room receiver Input / source').selectOption('HDMI 1');
  await expect.poll(() => commands.at(-1)).toEqual({action: 'select_source', payload: {source: 'HDMI 1'}});
  await card.getByRole('button', {name: 'Raise Volume % by 5%'}).click();
  await expect.poll(() => commands.at(-1)).toEqual({action: 'volume_set', payload: {volume_level: 0.39}});
  await card.getByRole('button', {name: 'Mute', exact: true}).click();
  await expect.poll(() => commands.at(-1)).toEqual({action: 'volume_mute', payload: {is_volume_muted: true}});
  await expect(card.getByRole('button', {name: 'Unmute', exact: true})).toBeVisible();
  await card.getByRole('button', {name: 'media pause'}).click();
  await expect(card.getByRole('button', {name: 'media play'})).toBeVisible();
  expect(await card.evaluate(element => element.scrollWidth <= element.clientWidth)).toBe(true);
});

test('guest TV remote renders only approved keys and sends no command payload', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const calls = [];
  const remote = {
    id: 'tv-remote', name: 'TV remote', domain: 'remote', state: 'on',
    state_attributes: {}, capabilities: {}, area_id: 'tv', area_name: 'TV Room',
    actions: [
      {id: 'command_up', name: 'Up'},
      {id: 'command_select', name: 'Select'},
      {id: 'command_back', name: 'Back'},
      {id: 'command_play_pause', name: 'Play / pause'},
      {id: 'command_volume_down', name: 'Volume down'},
      {id: 'command_volume_up', name: 'Volume up'},
    ],
  };
  const light = {
    id: 'light', name: 'China Light', domain: 'light', state: 'off',
    state_attributes: {}, area_id: 'tv', area_name: 'TV Room',
    actions: [{id: 'turn_on', name: 'Turn on'}],
  };
  await page.route('**/api/access/page-a', async route => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({response, json: {...data, compact_cards: true,
      group_by_area: true, resources: [remote, light]}});
  });
  await page.route('**/api/access/page-a/tv-remote/*', async route => {
    calls.push({
      action: new URL(route.request().url()).pathname.split('/').pop(),
      payload: route.request().postDataJSON(),
    });
    await route.fulfill({json: {success: true}});
  });
  await page.goto(invitation);
  const card = page.locator('.remote-resource-card');
  const remoteBox = await card.boundingBox();
  const lightBox = await page.locator('.resource-card').filter({hasText: 'China Light'}).boundingBox();
  expect(Math.abs(remoteBox.width - lightBox.width)).toBeLessThan(3);
  await expect(card.getByRole('button', {name: 'TV remote: Up'})).toBeVisible();
  await expect(card.getByRole('button', {name: 'TV remote: Select'})).toBeVisible();
  await expect(card.getByRole('button', {name: 'Back'})).toBeVisible();
  await expect(card.getByRole('button', {name: 'TV remote: Right'})).toHaveCount(0);
  await expect(card.getByRole('button', {name: 'home'})).toHaveCount(0);
  const volume = card.getByRole('group', {name: 'Volume'});
  const volumeDown = await volume.getByRole('button', {name: 'Volume down'}).boundingBox();
  const volumeUp = await volume.getByRole('button', {name: 'Volume up'}).boundingBox();
  const playback = await card.getByRole('group', {name: 'Playback'}).getByRole('button').boundingBox();
  expect(volumeDown).not.toBeNull();
  expect(volumeUp).not.toBeNull();
  expect(playback).not.toBeNull();
  expect(Math.abs(volumeDown.y - volumeUp.y)).toBeLessThan(2);
  expect(volumeDown.x).toBeLessThan(volumeUp.x);
  expect(volumeDown.y).toBeGreaterThan(playback.y);
  expect(playback.width).toBeGreaterThan(volumeDown.width);
  await card.getByRole('button', {name: 'TV remote: Up'}).click();
  await expect.poll(() => calls.at(-1)).toEqual({action: 'command_up', payload: {}});
  await volume.getByRole('button', {name: 'Volume up'}).click();
  await expect.poll(() => calls.at(-1)).toEqual({action: 'command_volume_up', payload: {}});
});

test('failed remote command keeps the guest at the control with a readable error', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const sensors = Array.from({length: 12}, (_, index) => ({
    id: `sensor-${index}`, name: `Status ${index + 1}`, domain: 'sensor',
    state: '42', state_attributes: {}, actions: [{id: 'view', name: 'Display'}],
  }));
  const remote = {
    id: 'tv-remote', name: 'Living Room', domain: 'remote', state: 'on',
    state_attributes: {}, capabilities: {},
    actions: [{id: 'command_play_pause', name: 'Play / pause'}],
  };
  await page.route('**/api/access/page-a', async route => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({response, json: {...data, resources: [...sensors, remote]}});
  });
  await page.route('**/api/access/page-a/tv-remote/command_play_pause', async route => {
    await route.fulfill({status: 409, json: {error: 'Home Assistant rejected this remote key'}});
  });
  await page.goto(invitation);
  const play = page.getByRole('button', {name: 'Play / pause'});
  await play.scrollIntoViewIfNeeded();
  const before = await page.evaluate(() => window.scrollY);
  expect(before).toBeGreaterThan(100);
  await play.click();
  await expect(page.locator('#action-feedback')).toContainText('Home Assistant rejected this remote key');
  await expect(page.locator('#action-feedback')).toBeInViewport();
  await page.waitForTimeout(3500);
  await expect(page.locator('#action-feedback')).toContainText('Home Assistant rejected this remote key');
  const after = await page.evaluate(() => window.scrollY);
  expect(Math.abs(after - before)).toBeLessThan(100);
});

test('compact media neighbors align height and Play preserves scroll position', async ({page}) => {
  await page.setViewportSize({width: 1280, height: 900});
  const area = {area_id: 'tv', area_name: 'TV Room'};
  const sensors = Array.from({length: 16}, (_, index) => ({
    id: `sensor-${index}`, name: `Status ${index + 1}`, domain: 'sensor',
    state: '42', state_attributes: {unit_of_measurement: '%'},
    actions: [{id: 'view', name: 'Display'}], ...area,
  }));
  const light = {
    id: 'light', name: 'China Light', domain: 'light', state: 'off',
    state_attributes: {}, actions: [
      {id: 'turn_on', name: 'Turn on'}, {id: 'turn_off', name: 'Turn off'},
    ], ...area,
  };
  const tv = {
    id: 'tv', name: 'TV', domain: 'media_player', state: 'off',
    state_attributes: {}, capabilities: {muted: false,
      volume: {min: 0, max: 100, step: 1, value: 50}},
    actions: [
      {id: 'media_play', name: 'Play'}, {id: 'media_pause', name: 'Pause'},
      {id: 'volume_mute', name: 'Mute or unmute'},
      {id: 'volume_set', name: 'Set volume'},
    ], ...area,
  };
  await page.route('**/api/access/page-a', async route => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({response, json: {...data, compact_cards: true,
      group_by_area: true, resources: [...sensors, light, tv]}});
  });
  await page.route('**/api/access/page-a/tv/media_play', async route => {
    tv.state = 'playing';
    await route.fulfill({json: {success: true}});
  });
  await page.goto(invitation);
  const lightCard = page.locator('.resource-card').filter({has: page.getByRole('heading', {name: 'China Light'})});
  const tvCard = page.locator('.resource-card').filter({has: page.getByRole('heading', {name: 'TV', exact: true})});
  const compactLight = await lightCard.boundingBox();
  const compactTv = await tvCard.boundingBox();
  expect(Math.abs(compactLight.y - compactTv.y)).toBeLessThan(3);
  expect(Math.abs(compactTv.height - compactLight.height)).toBeLessThan(3);

  await page.setViewportSize({width: 390, height: 844});
  const mobileLight = await lightCard.boundingBox();
  const mobileTv = await tvCard.boundingBox();
  expect(mobileTv.y).toBeGreaterThan(mobileLight.y);
  expect(Math.abs(mobileTv.width - mobileLight.width)).toBeLessThan(3);
  await tvCard.getByRole('button', {name: 'Play', exact: true}).scrollIntoViewIfNeeded();
  const before = await page.evaluate(() => window.scrollY);
  expect(before).toBeGreaterThan(100);
  await tvCard.getByRole('button', {name: 'Play', exact: true}).click();
  await expect(tvCard.locator('.entity-state')).toContainText('Playing');
  const after = await page.evaluate(() => window.scrollY);
  expect(Math.abs(after - before)).toBeLessThan(100);
});

test('regular fan card keeps four speed choices on one row', async ({page}) => {
  await page.route('**/api/access/page-a', async route => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({response, json: {...data, compact_cards: false,
      resources: [{
        id: 'fan', name: 'TV Room Fan', domain: 'fan', state: 'off',
        state_attributes: {percentage: 0},
        capabilities: {fan_percentage: {value: 0, values: [33, 66, 100]}},
        actions: [
          {id: 'turn_off', name: 'Turn off'},
          {id: 'set_percentage', name: 'Set percentage'},
        ],
      }]}});
  });
  await page.goto(invitation);
  const choices = page.locator('.resource-card .fan-speed-four-choices button');
  await expect(choices).toHaveText(['Off', '33%', '66%', '100%']);
  for (const width of [680, 390, 320]) {
    await page.setViewportSize({width, height: 844});
    const boxes = await choices.evaluateAll(buttons => buttons.map(button => {
      const box = button.getBoundingClientRect();
      return {top: box.top, right: box.right};
    }));
    expect(Math.max(...boxes.map(box => box.top)) - Math.min(...boxes.map(box => box.top))).toBeLessThan(2);
    expect(boxes.at(-1).right).toBeLessThanOrEqual(width);
  }
});

test('mobile guest can use only saved controls and loses access after owner revocation', async ({page, context, request}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.goto(invitation);
  await expect(page).toHaveURL(new RegExp(guestRoot + '$'));
  await expect(page.getByRole('heading', {name: 'Page A', exact: true})).toBeVisible();
  await expect(page.locator('#description')).toBeVisible();
  await expect(page.locator('#description')).toHaveText('Welcome! Use the approved guest controls below.');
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


test('owner can hide the guest language selector and keep a fixed language after reload', async ({page, request}) => {
  const prefix = '/api/hassio_ingress/browser-test';
  expect((await request.post(`${prefix}/api/admin/pages`, {data: {
    id: 'fixed-language', title: 'Fixed language', description: '', resources: [{
      id: 'other', name: 'Other light', entity_id: 'switch.other', domain: 'switch',
      actions: [{id: 'turn_on', service: 'turn_on', name: 'Turn on'}],
    }],
  }})).ok()).toBe(true);
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  const edit = () => app.locator('.page-card').filter({hasText: 'Fixed language'}).getByRole('button', {name: 'Edit', exact: true}).click();
  await edit();
  await app.getByLabel('Default guest language', {exact: true}).selectOption('da');
  await expect(app.locator('#show-language-selector')).not.toBeChecked();
  await app.locator('#show-branding').uncheck();
  await app.locator('#save').click();
  await expect(app.locator('#status')).toHaveText('Page saved.');
  await page.reload();
  await edit();
  await expect(app.getByLabel('Default guest language', {exact: true})).toHaveValue('da');
  await expect(app.locator('#show-language-selector')).not.toBeChecked();
  await app.locator('#preview').click();
  await expect(app.locator('html')).toHaveAttribute('lang', 'da');
  await expect(app.locator('#guest-language')).toBeHidden();
  await expect(app.locator('#guest-branding')).toBeHidden();
  await expect(app.locator('#guest-footer-branding')).toBeVisible();
});
