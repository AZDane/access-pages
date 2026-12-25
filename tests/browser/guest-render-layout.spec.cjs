const {test, expect} = require('@playwright/test');
const path = require('path');

const guestRoot = '/g/page-a/grant_aaaaaaaaaaaaaaaa/';
const invitation = guestRoot + '?bootstrap=bootstrap-secret-a-1234567890';
const widths = [320, 375, 390, 480, 768, 1280];
const action = (id, name) => ({id, name, service: id});
const area = (id, name) => ({area_id: id, area_name: name});
const resources = [
  {
    id: 'thermostat', name: 'Downstairs Thermostat with a Long Display Name',
    domain: 'climate', state: 'cool', ...area('downstairs', 'Downstairs'),
    state_attributes: {current_temperature: 72, temperature: 74,
      temperature_unit: '°F', hvac_action: 'idle'},
    capabilities: {climate: {temperature: {min: 60, max: 85, step: 1,
      value: 74, unit: '°F'}, hvac_modes: ['cool', 'off']}},
    actions: [action('set_temperature', 'Set temperature'),
      action('set_hvac_mode', 'Set mode')],
  },
  {
    id: 'driveway', name: 'Driveway Light with a Very Long Display Name',
    domain: 'light', state: 'off', state_attributes: {},
    actions: [action('turn_on', 'Turn on'), action('turn_off', 'Turn off')],
    ...area('downstairs', 'Downstairs'),
  },
  {
    id: 'entry', name: 'Guest Entry Light', domain: 'light', state: 'off',
    state_attributes: {}, actions: [action('turn_on', 'Turn on')],
    ...area('downstairs', 'Downstairs'),
  },
  {
    id: 'living-temperature', name: 'Living Room Temperature and Humidity Sensor',
    domain: 'sensor', state: '72.0',
    state_attributes: {unit_of_measurement: '°F', device_class: 'temperature'},
    actions: [], ...area('study', 'Study'),
  },
  {
    id: 'study-temperature', name: 'Study Temperature', domain: 'sensor',
    state: '74.0', state_attributes: {unit_of_measurement: '°F',
      device_class: 'temperature'}, actions: [], ...area('study', 'Study'),
  },
];

test('real guest cards respond to their content width in both modes', async ({page}) => {
  let compact = true;
  let grouped = true;
  await page.route('**/api/access/page-a', async route => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({response, json: {...data,
      title: 'Smart Home Guest Experience',
      description: 'Welcome! Use these controls to make yourself comfortable.',
      compact_cards: compact, group_by_area: grouped, resources}});
  });

  await page.goto(invitation);
  for (const mode of [true, false]) {
    for (const group of [true, false]) {
      compact = mode;
      grouped = group;
      await page.reload();
      await expect(page.locator('.resource-card')).toHaveCount(resources.length);
      for (const width of widths) {
        // A wide host with a narrow guest pane must get the same card layout as
        // a phone. This was absent from the prior viewport-only layout test.
        const outerWidth = width <= 480 ? 1280 : width;
        await page.setViewportSize({width: outerWidth, height: 844});
        await page.locator('.shell').evaluate((shell, contentWidth) => {
          shell.style.width = contentWidth <= 480 ? `${contentWidth}px` : '';
        }, width);
        const layout = await page.evaluate(() => {
          const box = element => {
            const rect = element.getBoundingClientRect();
            return {x: rect.x, y: rect.y, right: rect.right, bottom: rect.bottom,
              width: rect.width, height: rect.height};
          };
          const cards = [...document.querySelectorAll('.resource-card')];
          const byName = name => cards.find(card => card.querySelector('h2').textContent === name);
          return {
            content: box(document.querySelector('.shell')),
            description: box(document.querySelector('#description')),
            descriptionVisible: getComputedStyle(document.querySelector('#description')).display !== 'none',
            documentWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
            cards: cards.map(card => ({...box(card), gridWidth: box(card.parentElement).width,
              scrollWidth: card.scrollWidth,
              clientWidth: card.clientWidth, title: box(card.querySelector('h2')),
              state: box(card.querySelector('.entity-state'))})),
            driveway: box(byName('Driveway Light with a Very Long Display Name')),
            entry: box(byName('Guest Entry Light')),
            climate: box(byName('Downstairs Thermostat with a Long Display Name')),
            controls: [...document.querySelectorAll('#resources button, #resources select')]
              .map(control => ({...box(control), text: control.textContent,
                scrollWidth: control.scrollWidth, clientWidth: control.clientWidth})),
          };
        });
        const label = `${width}px content, compact=${compact}, grouped=${grouped}`;
        if (process.env.LAYOUT_SCREENSHOT_DIR && width === 375 && grouped) {
          await page.screenshot({path: path.join(process.env.LAYOUT_SCREENSHOT_DIR,
            `real-guest-${compact ? 'compact' : 'regular'}.png`), fullPage: true});
        }
        expect(layout.descriptionVisible, label).toBe(true);
        expect(layout.description.width, label).toBeGreaterThan(200);
        expect(layout.documentWidth, label).toBeLessThanOrEqual(layout.clientWidth);
        for (const card of layout.cards) {
          expect(card.scrollWidth, label).toBeLessThanOrEqual(card.clientWidth);
          expect(card.title.right, label).toBeLessThanOrEqual(card.right - 10);
          const overlap = card.title.x < card.state.right - 1 &&
            card.state.x < card.title.right - 1 &&
            card.title.y < card.state.bottom - 1 &&
            card.state.y < card.title.bottom - 1;
          expect(overlap, label).toBe(false);
        }
        for (const control of layout.controls) {
          expect(control.width, `${label}: ${control.text}`).toBeGreaterThanOrEqual(44);
          expect(control.height, `${label}: ${control.text}`).toBeGreaterThanOrEqual(44);
          expect(control.scrollWidth, `${label}: ${control.text}`)
            .toBeLessThanOrEqual(control.clientWidth);
        }
        if (width <= 480) {
          for (const card of layout.cards) {
            // Area groups now have their own border and padding. A single
            // column fills its grid, not the outer guest pane.
            expect(Math.abs(card.width - card.gridWidth), label).toBeLessThan(1);
          }
          expect(layout.entry.y, label).toBeGreaterThan(layout.driveway.y);
        } else if (compact && width >= 768) {
          expect(layout.entry.x, label).toBeGreaterThan(layout.driveway.x);
          expect(Math.abs(layout.entry.y - layout.driveway.y), label).toBeLessThan(3);
          expect(Math.abs(layout.entry.height - layout.driveway.height), label).toBeLessThan(3);
        }
      }
    }
  }
});
