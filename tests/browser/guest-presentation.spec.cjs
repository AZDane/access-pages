const {test, expect} = require('@playwright/test');
const path = require('path');

const invitation = '/g/page-a/grant_aaaaaaaaaaaaaaaa/?bootstrap=bootstrap-secret-a-1234567890';
const actions = (...ids) => ids.map(id => ({id, name: id === 'media_pause' ? 'Pause' : id.replaceAll('_', ' ').replace(/^./, letter => letter.toUpperCase())}));
function guestPage() {
  return {
    id: 'page-a', title: 'Guestroom Bom', description: '',
    columns: '4', show_branding: true, expandable_details: true, show_language_selector: true,
    compact_cards: true, group_by_area: true,
    resources: [
      {id: 'air', name: 'Air conditioner', domain: 'climate', state: 'cool',
        state_attributes: {current_temperature: 27, temperature: 24},
        capabilities: {climate: {temperature: {min: 16, max: 30, step: 1, value: 24, unit: '°C'},
          hvac_modes: ['off', 'cool', 'heat', 'auto', 'dry', 'fan_only']}},
        actions: actions('set_temperature', 'set_hvac_mode')},
      {id: 'bed', name: 'Bedside light', domain: 'switch', state: 'off', capabilities: {},
        actions: actions('turn_on', 'turn_off')},
      {id: 'light', name: 'Reading light beside the guest bedroom window', domain: 'light', state: 'on',
        capabilities: {brightness: {min: 1, max: 100, step: 1, value: 60}},
        actions: actions('turn_on', 'turn_off')},
      {id: 'receiver', name: 'Room speaker', domain: 'media_player', state: 'playing',
        capabilities: {volume: {min: 0, max: 100, step: 1, value: 35}, muted: false,
          source: {options: ['Radio', 'Bluetooth'], value: 'Radio'}},
        actions: actions('media_pause', 'volume_set', 'volume_mute', 'select_source')},
      {id: 'radio', name: 'Radio station', domain: 'input_select', state: 'Jazz',
        capabilities: {select: {options: ['Jazz', 'Classical', 'News', 'Pop', 'Local', 'Relax'], value: 'Jazz'}},
        actions: actions('select_option')},
      {id: 'sensor', name: 'Hall temperature', domain: 'sensor', state: '26',
        state_attributes: {unit_of_measurement: '°C'}, capabilities: {}, actions: []},
    ].map((resource, index) => ({...resource, area_id: index < 5 ? 'bedroom' : 'hall',
      area_name: index < 5 ? 'Bedroom' : 'Hall'})),
  };
}

test.beforeEach(async ({request}) => {
  // Each UI test starts with its own bootstrap budget, just as it gets a fresh
  // browser context. The fixture keeps the real limiter and its normal limits.
  expect((await request.post('/__reset-session-budget')).ok()).toBe(true);
});

async function showGuest(page, data, theme = 'midnight') {
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', route => {
    if (new URL(route.request().url()).hostname !== '127.0.0.1') return route.abort();
    return route.fallback();
  });
  await page.route(/\/g\/page-a\/grant_aaaaaaaaaaaaaaaa\/(?:\?.*)?$/, async route => {
    const response = await route.fetch({maxRedirects: 0});
    if (response.status() === 303) return route.fulfill({response});
    const html = (await response.text()).replace(/data-theme="[^"]*"/g, '')
      .replace('<html ', `<html data-theme="${theme}" `);
    await route.fulfill({response, body: html});
  });
  let reads = 0;
  let status = 200;
  await page.route('**/api/access/page-a', async route => {
    reads++;
    await route.fulfill({status, json: status === 200 ? data : {error: 'Access expired'}});
  });
  await page.clock.install();
  await page.goto(invitation);
  await expect(page.locator('.resource-card')).toHaveCount(data.resources.length);
  return {errors, expire: () => {status = 410;}, refresh: async () => {
    const previous = reads;
    await page.clock.fastForward(3100);
    await expect.poll(() => reads).toBeGreaterThan(previous);
    if (status === 200) await expect(page.locator('#status')).toHaveClass(/connected/);
    else await expect(page.locator('#status')).toContainText('expired');
  }};
}

for (const [theme, colorScheme] of [['midnight', 'dark'], ['home_assistant', 'light'], ['home_assistant', 'dark']]) {
  test(`ordered adaptive columns: ${theme} ${colorScheme}`, async ({page}) => {
    await page.emulateMedia({colorScheme});
    const data = guestPage();
    const session = await showGuest(page, data, theme);
    await expect(page.locator('#description')).toBeHidden();
    await expect(page.getByText(/Only the controls approved/)).toHaveCount(0);
    await expect(page.locator('#guest-branding')).toBeVisible();
    const expectedOrder = data.resources.map(resource => resource.id);
    for (const columns of ['1', '2', '3', '4']) {
      data.columns = columns;
      data.group_by_area = Number(columns) % 2 === 0;
      data.compact_cards = Number(columns) % 2 === 1;
      await session.refresh();
      await expect(page.locator('#resources')).toHaveAttribute('data-columns', columns);
      for (const [width, height] of [[320, 740], [390, 844], [844, 390], [768, 1024], [1024, 768], [1440, 900]]) {
        await page.setViewportSize({width, height});
        await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
        const layout = await page.evaluate(() => {
          const cards = [...document.querySelectorAll('.resource-card')];
          const controls = [...document.querySelectorAll('#resources button, #resources select, #resources input')];
          return {
            overflow: document.documentElement.scrollWidth > innerWidth,
            order: cards.map(card => card.dataset.resourceId),
            cards: cards.map(card => {
              const box = card.getBoundingClientRect();
              return {x: box.x, y: box.y, bottom: box.bottom, height: box.height,
                group: card.closest(".resource-area")?.querySelector("h2").textContent || "all",
                overflow: card.scrollWidth > card.clientWidth};
            }),
            controls: controls.filter(control => control.getClientRects().length).map(control => {
              const box = control.getBoundingClientRect();
              return {height: box.height, width: box.width, overflow: control.scrollWidth > control.clientWidth};
            }),
          };
        });
        const label = `${theme} ${columns} columns at ${width}`;
        expect(layout.overflow, label).toBe(false);
        expect(layout.order, label).toEqual(expectedOrder);
        expect(layout.cards.every(card => !card.overflow), label).toBe(true);
        const firstRow = layout.cards.filter(card => Math.abs(card.y - layout.cards[0].y) < 2);
        expect(firstRow.length, label).toBeLessThanOrEqual(Number(columns));
        if (width === 1440) expect(firstRow.length, label).toBe(Number(columns));
        if (width <= 390) expect(firstRow.length, label).toBe(1);
        for (const [index, card] of layout.cards.entries()) {
          if (!index) continue;
          const above = layout.cards.slice(0, index).filter(other => other.group === card.group && Math.abs(other.x - card.x) < 2).at(-1);
          if (above) {
            expect(card.y - above.bottom, `${label}: avoid holes beneath shorter cards`).toBeGreaterThanOrEqual(11);
            expect(card.y - above.bottom, `${label}: avoid holes beneath shorter cards`).toBeLessThanOrEqual(14);
          }
          const previous = layout.cards[index - 1];
          expect(card.y > previous.y || (Math.abs(card.y - previous.y) < 2 && card.x > previous.x), label).toBe(true);
        }
        if (firstRow.length > 1) expect(firstRow[1].height, label).toBeLessThan(firstRow[0].height);
        for (const control of layout.controls) {
          expect(control.height, label).toBeGreaterThanOrEqual(44);
          expect(control.width, label).toBeGreaterThanOrEqual(44);
          expect(control.overflow, label).toBe(false);
        }
      }
    }
    data.description = 'Welcome! Make yourself at home.';
    data.show_branding = false;
    await session.refresh();
    await expect(page.locator('#description')).toHaveText(data.description);
    await expect(page.locator('#description')).toBeVisible();
    await expect(page.locator('#guest-branding')).toBeHidden();
    await expect(page.locator('#guest-footer-branding')).toBeVisible();
    if (process.env.LAYOUT_SCREENSHOT_DIR) {
      await page.setViewportSize({width: 1180, height: 820});
      await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR, `${theme}-${colorScheme}-tablet.png`), fullPage: true});
    }
    // Enlarged text must reduce columns rather than squeeze controls.
    await page.addStyleTag({content: 'html { font-size: 200%; }'});
    await page.setViewportSize({width: 768, height: 1024});
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    expect(await page.locator('.resource-card').evaluateAll(cards => cards.every(card => card.scrollWidth <= card.clientWidth))).toBe(true);
    // Embedded pages must respond to available content width, not just viewport width.
    await page.setViewportSize({width: 1280, height: 900});
    await page.addStyleTag({content: 'html {font-size: 100%;} .shell {width: min(100%, 360px) !important;}'});
    expect(await page.locator('.resource-card').evaluateAll(cards => cards.every(card => card.scrollWidth <= card.clientWidth))).toBe(true);
    const first = await page.locator('.resource-card').nth(0).boundingBox();
    const second = await page.locator('.resource-card').nth(1).boundingBox();
    expect(second.y).toBeGreaterThan(first.y);
    expect(session.errors).toEqual([]);
  });
}

test('details preserve approved commands, keyboard focus, polling, and expiry', async ({page}) => {
  const data = guestPage();
  const session = await showGuest(page, data);
  const commands = [];
  await page.route('**/api/access/page-a/receiver/select_source', async route => {
    const payload = route.request().postDataJSON();
    commands.push(payload);
    data.resources[3].capabilities.source.value = payload.source;
    await route.fulfill({json: {success: true}});
  });
  const opener = page.getByRole('button', {name: 'Room speaker: More settings'});
  await opener.focus();
  await session.refresh();
  await expect(opener).toBeFocused();
  await page.keyboard.press('Enter');
  const dialog = page.getByRole('dialog', {name: 'Room speaker settings'});
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole('button', {name: 'Close', exact: true})).toBeFocused();
  await page.keyboard.press('Tab');
  const source = dialog.getByRole('combobox');
  await expect(source).toBeFocused();
  await session.refresh();
  await expect(source).toBeFocused();
  await source.selectOption('Bluetooth');
  await expect.poll(() => commands).toEqual([{source: 'Bluetooth'}]);
  await expect(source).toBeEnabled();
  await expect(source).toHaveValue('Bluetooth');
  await expect(source).toBeFocused();
  await page.keyboard.press('Shift+Tab');
  await expect(dialog.getByRole('button', {name: 'Close', exact: true})).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(dialog).toBeHidden();
  await expect(opener).toBeFocused();
  await page.setViewportSize({width: 390, height: 844});
  await opener.click();
  const bounds = await dialog.boundingBox();
  expect(Math.abs(bounds.y + bounds.height - 844)).toBeLessThan(2);
  if (process.env.LAYOUT_SCREENSHOT_DIR) {
    await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR, 'phone-details.png')});
  }
  await page.context().setOffline(true);
  await expect(source).toBeDisabled();
  await expect(dialog.getByRole('button', {name: 'Close', exact: true})).toBeEnabled();
  await expect(dialog.locator('#device-details-status')).toContainText('offline');
  await page.context().setOffline(false);
  await expect(source).toBeEnabled();
  // Removing the only supplementary permission closes the open dialog.
  data.resources[3].actions = data.resources[3].actions.filter(action => action.id !== 'select_source');
  await session.refresh();
  await expect(dialog).toBeHidden();
  await expect(opener).toHaveCount(0);
  data.resources[3].actions.push(...actions('select_source'));
  await session.refresh();
  await opener.click();
  session.expire();
  await session.refresh();
  await expect(dialog).toBeHidden();
  await expect(page.locator('#device-details-content')).toBeEmpty();
  await expect(page.locator('.resource-card')).toHaveCount(0);
  expect(session.errors).toEqual([]);
});

for (const expandable of [false, true]) {
  test(`source picker survives changing live state: ${expandable ? 'details' : 'inline'}`, async ({page}) => {
    const data = guestPage();
    data.expandable_details = expandable;
    const session = await showGuest(page, data);
    if (expandable) await page.getByRole('button', {name: 'Room speaker: More settings'}).click();
    const source = page.getByRole('combobox', {name: 'Room speaker Input / source'});
    await source.focus();
    const original = await source.elementHandle();
    // A native picker belongs to its original DOM node. Refocusing a replacement
    // cannot preserve an open picker, even when the options are unchanged.
    for (const volume of [40, 45]) {
      data.resources[3].capabilities.volume.value = volume;
      data.resources[3].state_attributes = {media_title: `Track ${volume}`};
      data.resources[3].capabilities.source.value = 'Bluetooth';
      await session.refresh();
      await expect(source).toBeFocused();
      expect(await original.evaluate(node => node.isConnected)).toBe(true);
      await expect(source).toHaveValue('Radio');
      await expect(page.locator('[data-resource-id="receiver"] input[type="range"]')).toHaveValue(String(volume));
    }
    // Unrelated permission changes must still take effect while the picker is open.
    data.resources[3].actions = data.resources[3].actions.filter(action => action.id !== 'volume_mute');
    await session.refresh();
    await expect(page.locator('[data-resource-id="receiver"]').getByRole('button', {name: 'Mute', exact: true})).toHaveCount(0);
    expect(await original.evaluate(node => node.isConnected)).toBe(true);
    const commands = [];
    await page.route('**/api/access/page-a/receiver/select_source', async route => {
      commands.push(route.request().postDataJSON());
      await route.fulfill({json: {success: true}});
    });
    await source.selectOption('Bluetooth');
    await expect.poll(() => commands).toEqual([{source: 'Bluetooth'}]);
    await expect(source).toBeEnabled();
    await expect(source).toHaveValue('Bluetooth');
    // Once interaction ends, show the latest device value even if no new state
    // change occurs between the focused and unfocused refreshes.
    await source.focus();
    data.resources[3].capabilities.source.value = 'Radio';
    await session.refresh();
    await expect(source).toHaveValue('Bluetooth');
    await source.blur();
    await session.refresh();
    await expect(source).toHaveValue('Radio');
    expect(commands).toHaveLength(1);
    // An owner changing the allowed options must invalidate the old picker.
    await source.focus();
    const beforeChange = await source.elementHandle();
    data.resources[3].capabilities.source.options = ['Radio'];
    data.resources[3].capabilities.source.value = 'Radio';
    await session.refresh();
    expect(await beforeChange.evaluate(node => node.isConnected)).toBe(false);
    await expect(source.locator('option')).toHaveCount(2);
    await source.focus();
    data.resources[3].actions = data.resources[3].actions.filter(action => action.id !== 'select_source');
    await session.refresh();
    await expect(source).toHaveCount(0);
    data.resources[3].actions.push(...actions('select_source'));
    await session.refresh();
    if (expandable) await page.getByRole('button', {name: 'Room speaker: More settings'}).click();
    await source.focus();
    session.expire();
    await session.refresh();
    await expect(source).toHaveCount(0);
    await expect(page.locator('.resource-card')).toHaveCount(0);
    expect(session.errors).toEqual([]);
  });
}

test('legacy defaults keep inline settings and preview new layouts', async ({page}) => {
  const data = guestPage();
  data.columns = 'auto';
  data.expandable_details = false;
  const session = await showGuest(page, data);
  await expect(page.locator('#resources .media-source-parameter')).toBeVisible();
  await expect(page.locator('.device-details-open')).toHaveCount(0);
  data.columns = '3';
  data.expandable_details = true;
  data.description = 'Welcome! Make yourself at home.';
  await session.refresh();
  await expect(page.locator('#resources .media-source-parameter')).toHaveCount(0);
  if (process.env.LAYOUT_SCREENSHOT_DIR) {
    for (const [name, width, height] of [['tablet-landscape', 1180, 820], ['tablet-portrait', 820, 1180], ['phone', 390, 844]]) {
      await page.setViewportSize({width, height});
      await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR, `${name}.png`), fullPage: true});
    }
  }
  expect(session.errors).toEqual([]);
});

test('supported device details and unknown dimming preserve raw values and approval', async ({page}) => {
  const data = guestPage();
  const air = data.resources[0];
  air.state = 'off';
  air.state_attributes = {current_temperature: 23, temperature: 24};
  air.capabilities.climate.hvac_modes = ['off', 'auto', 'cool', 'dry', 'fan_only'];
  Object.assign(air.capabilities.climate, {
    preset_mode: {value: 'none', options: ['none', 'sleep', 'quiet', 'smart', 'speed', 'nano', 'nanosleep', 'drycomfort']},
    fan_mode: {value: 'auto', options: ['auto', 'low', 'medium', 'high', 'turbo']},
    swing_mode: {value: 'off', options: ['off', 'vertical', 'horizontal', 'both']},
  });
  air.actions.push(...actions('set_preset_mode', 'set_fan_mode', 'set_swing_mode'));
  const light = data.resources[2];
  light.name = 'Reading light';
  light.state = 'off';
  light.capabilities.brightness.value = null;
  light.capabilities.color = {value: null};
  light.capabilities.color_temperature = {min: 2200, max: 6500, step: 1, value: null};
  light.actions.push(...actions('set_color', 'set_color_temperature'));
  const session = await showGuest(page, data);
  const commands = [];
  await page.route(/\/api\/access\/page-a\/(air|light)\//, async route => {
    commands.push({path: new URL(route.request().url()).pathname, payload: route.request().postDataJSON()});
    await route.fulfill({json: {success: true}});
  });
  const lightCard = page.locator('.resource-card[data-resource-id="light"]');
  const brightness = lightCard.getByRole('spinbutton', {name: 'Reading light Brightness %'});
  await expect(brightness).toHaveValue('');
  await expect(lightCard.getByText('Current value unavailable')).toBeVisible();
  await expect(lightCard.getByRole('button', {name: 'Apply', exact: true})).toBeDisabled();
  await brightness.fill('45');
  await session.refresh();
  await expect(brightness).toHaveValue('45');
  await lightCard.getByRole('button', {name: 'Apply', exact: true}).click();
  await expect.poll(() => commands.at(-1)?.payload).toEqual({brightness_pct: 45});
  await expect(brightness).toHaveValue('');
  await page.getByRole('button', {name: 'Air conditioner: More settings'}).click();
  let dialog = page.getByRole('dialog');
  const preset = dialog.getByRole('combobox', {name: 'Air conditioner Preset'});
  await preset.focus();
  await preset.selectOption('nano');
  await expect.poll(() => commands.at(-1)?.payload).toEqual({preset_mode: 'nano'});
  await expect(preset).toBeFocused();
  await dialog.getByRole('combobox', {name: 'Air conditioner Fan mode'}).selectOption('turbo');
  await expect.poll(() => commands.at(-1)?.payload).toEqual({fan_mode: 'turbo'});
  await dialog.getByRole('combobox', {name: 'Air conditioner Swing mode'}).selectOption('both');
  await expect.poll(() => commands.at(-1)?.payload).toEqual({swing_mode: 'both'});
  await expect(dialog.getByRole('combobox').first()).toBeEnabled();
  if (process.env.LAYOUT_SCREENSHOT_DIR) {
    await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR, 'climate-details.png')});
  }
  await page.keyboard.press('Escape');
  await page.getByRole('button', {name: 'Reading light: More settings'}).click();
  dialog = page.getByRole('dialog');
  const colorGroup = dialog.locator('.additional-light-setting').nth(0);
  await expect(colorGroup.getByRole('button', {name: 'Apply', exact: true})).toBeDisabled();
  await colorGroup.getByLabel('Reading light Colour', {exact: true}).fill('#12ab56');
  await colorGroup.getByRole('button', {name: 'Apply', exact: true}).click();
  await expect.poll(() => commands.at(-1)?.payload).toEqual({rgb_color: [18, 171, 86]});
  const temperatureGroup = dialog.locator('.additional-light-setting').nth(1);
  const temperature = temperatureGroup.getByRole('spinbutton');
  await temperature.fill('2700');
  await session.refresh();
  await expect(temperature).toHaveValue('2700');
  await temperatureGroup.getByRole('button', {name: 'Apply', exact: true}).click();
  await expect.poll(() => commands.at(-1)?.payload).toEqual({color_temp_kelvin: 2700});
  await expect(temperature).toBeEnabled();
  await page.setViewportSize({width: 390, height: 844});
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  if (process.env.LAYOUT_SCREENSHOT_DIR) {
    await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR, 'light-details-phone.png')});
  }
  // Live removal closes the panel; advertised capabilities alone grant nothing.
  light.actions = actions('turn_on', 'turn_off');
  await session.refresh();
  await expect(dialog).toBeHidden();
  await expect(page.getByRole('button', {name: 'Reading light: More settings'})).toHaveCount(0);
  if (process.env.LAYOUT_SCREENSHOT_DIR) {
    light.actions.push(...actions('set_color', 'set_color_temperature'));
    await session.refresh();
    await page.setViewportSize({width: 1180, height: 820});
    await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR, 'device-controls-tablet.png'), fullPage: true});
  }
  expect(session.errors).toEqual([]);
});

const guestCatalog = require('../../static/guest-translations.json');
test.describe('guest language fallback', () => {
  test.use({locale: 'ja-JP'});
  test('unsupported browser language and unavailable catalogue retain English controls', async ({page}) => {
    await page.route('**/guest-translations.json', route => route.abort());
    const session = await showGuest(page, guestPage());
    await expect(page.locator('html')).toHaveAttribute('lang', 'en');
    await expect(page.locator('[data-resource-id="bed"]').getByRole('button', {name: 'Turn on', exact: true})).toBeVisible();
    await page.locator('#guest-language').selectOption('fr');
    await expect(page.locator('html')).toHaveAttribute('lang', 'fr');
    await expect(page.locator('[data-resource-id="bed"]').getByRole('button', {name: 'Turn on', exact: true})).toBeVisible();
    expect(session.errors).toEqual([]);
  });
});
for (const language of ['en', 'th', 'nl', 'es', 'fr', 'de', 'da']) {
  test.describe(`guest language ${language}`, () => {
    test.use({locale: `${language}-${language === 'en' ? 'US' : language === 'da' ? 'DK' : language.toUpperCase()}`});
    test('automatic language, owner copy, manual selection, expiry and responsive text', async ({page}) => {
      const data = guestPage();
      data.title = 'Owner original title';
      data.description = 'Owner original welcome';
      data.translations = {[language]: {title: `${language} room`, description: `${language} welcome`, resource_names: {bed: `${language} bedside`}}};
      const session = await showGuest(page, data);
      await expect(page.locator('html')).toHaveAttribute('lang', language);
      await expect(page.locator('#title')).toHaveText(`${language} room`);
      await expect(page.locator('#description')).toHaveText(`${language} welcome`);
      const bed = page.locator('[data-resource-id="bed"]');
      await expect(bed.getByRole('heading')).toHaveText(`${language} bedside`);
      await expect(bed.getByRole('button', {name: guestCatalog[language]['Turn on'], exact: false})).toBeVisible();
      await page.locator('[data-resource-id="receiver"] .device-details-open').click();
      await expect(page.locator('#device-details')).toContainText(guestCatalog[language]['Input / source']);
      await page.locator('#device-details-close').click();
      for (const theme of ['midnight', 'home_assistant']) {
        await page.evaluate(theme => {document.documentElement.dataset.theme = theme;}, theme);
        if (language === 'th') {
          await page.evaluate(() => document.fonts.load('16px "Access Pages Thai"', 'ภาษาไทย'));
          expect(await page.evaluate(() => document.fonts.check('16px "Access Pages Thai"', 'ภาษาไทย'))).toBe(true);
          expect(await page.locator('body').evaluate(element => getComputedStyle(element).fontFamily)).toContain('Access Pages Thai');
        }
        for (const colorScheme of ['light', 'dark']) {
          await page.emulateMedia({colorScheme});
          for (const [width, height] of [[320, 740], [844, 390], [820, 1180], [1180, 820]]) {
            await page.setViewportSize({width, height});
            expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
            expect(await page.locator('.resource-card').evaluateAll(cards => cards.every(card => card.scrollWidth <= card.clientWidth))).toBe(true);
          }
        }
      }
      await page.setViewportSize({width: 390, height: 844});
      await page.evaluate(() => {document.documentElement.style.fontSize = '200%';});
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      await page.evaluate(() => {document.documentElement.style.fontSize = '';});
      if (process.env.LAYOUT_SCREENSHOT_DIR) {
        await page.setViewportSize({width: 390, height: 844});
        await page.evaluate(() => document.fonts.ready);
        await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR, `language-${language}-phone.png`), fullPage: true});
      }
      await page.locator('#guest-language').selectOption(language === 'en' ? 'th' : 'en');
      await expect(page.locator('#title')).toHaveText('Owner original title');
      await expect(page.locator('#description')).toHaveText('Owner original welcome');
      await page.reload();
      await expect(page.locator('html')).toHaveAttribute('lang', language === 'en' ? 'th' : 'en');
      await page.locator('#guest-language').selectOption(language);
      await expect(page.locator('#title')).toHaveText(`${language} room`);
      session.expire();
      await page.clock.fastForward(3100);
      await expect(page.locator('#status')).toHaveText(guestCatalog[language]['This access link has expired or been revoked.']);
      await expect(page.locator('.resource-card')).toHaveCount(0);
      await page.locator('#guest-language').selectOption('en');
      await expect(page.locator('#status')).toHaveText(guestCatalog.en['This access link has expired or been revoked.']);
      await expect(page.locator('.resource-card')).toHaveCount(0);
      expect(session.errors).toEqual([]);
    });
  });
}


test('hidden language selector uses owner language and footer branding stays visible', async ({page}) => {
  await page.addInitScript(() => {
    if (!localStorage.getItem('access-pages-language')) localStorage.setItem('access-pages-language', 'en');
  });
  const data = guestPage();
  data.guest_language = 'da';
  delete data.show_language_selector; // Missing settings default to hidden.
  const session = await showGuest(page, data);
  await expect(page.locator('html')).toHaveAttribute('lang', 'da');
  await expect(page.locator('#guest-language')).toBeHidden();
  await expect(page.locator('#guest-branding')).toBeVisible();
  await expect(page.locator('#guest-branding img[alt="Access Pages"]')).toBeVisible();
  await expect(page.locator('#guest-footer-branding')).toBeVisible();
  data.show_branding = false;
  data.guest_language = 'de';
  await session.refresh();
  await expect(page.locator('html')).toHaveAttribute('lang', 'de');
  await expect(page.locator('#guest-branding')).toBeHidden();
  await expect(page.locator('#guest-footer-branding')).toBeVisible();
  data.show_language_selector = true;
  await session.refresh();
  await expect(page.locator('#guest-language')).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await page.locator('#guest-language').selectOption('th');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('lang', 'th');
});
