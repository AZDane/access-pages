const {test, expect} = require('@playwright/test');
const fs = require('fs');
const path = require('path');

const widths = [390, 320, 375, 480, 768, 1280];

// Use the guest document and its real styles. These representative cards have
// the same structure and classes as cards produced by access.js, while keeping
// the visual test independent of Home Assistant state and permissions.
async function showGuestCards(page, {compact, grouped}) {
  await page.evaluate(({compact, grouped}) => {
    document.getElementById('title').textContent = 'Smart Home Guest Experience';
    document.getElementById('description').textContent =
      'Welcome! Use the controls below to make yourself comfortable during your stay.';
    document.getElementById('status').textContent = 'Connected';
    const cards = [
      `<article class="resource-card" data-test="long-name">
        <div class="resource-header"><div class="resource-identity"><h2>Very long living room ambient lighting display name</h2></div>
          <div class="entity-state state-on"><span class="state-dot"></span><div><strong>On</strong><span>Brightness 100%</span></div></div></div>
        <div class="action-grid"><button>Turn off</button></div></article>`,
      `<article class="resource-card" data-test="two-actions">
        <div class="resource-header"><div class="resource-identity"><h2>Guest entry</h2></div>
          <div class="entity-state state-closed"><span class="state-dot"></span><div><strong>Closed</strong></div></div></div>
        <div class="action-grid"><button>Lock</button><button>Unlock</button></div></article>`,
      `<article class="resource-card compact-read-only-resource read-only-resource" data-test="sensor">
        <div class="resource-header"><div class="resource-identity"><h2>Outdoor humidity and temperature sensor</h2></div>
          <div class="entity-state state-on"><span class="state-dot"></span><div><strong>72.5 °F</strong><span>Temperature reading</span></div></div></div></article>`,
      `<article class="resource-card compact-read-only-resource read-only-resource" data-test="sensor-two">
        <div class="resource-header"><div class="resource-identity"><h2>Hall temperature</h2></div>
          <div class="entity-state state-on"><span class="state-dot"></span><div><strong>68 °F</strong><span>Reading</span></div></div></article>`,
      `<article class="resource-card complex-resource-card" data-test="climate">
        <div class="resource-header"><div class="resource-identity"><h2>Upstairs guest bedroom climate control with a long display name</h2></div>
          <div class="entity-state state-cooling"><span class="state-dot"></span><div><strong>72 °F</strong><span>Cooling · Set to 70 °F</span></div></div></div>
        <div class="climate-controls"><div class="climate-group"><span class="climate-label">Target temperature</span>
          <div class="temperature-adjuster"><button class="temperature-button" aria-label="Decrease target temperature">−</button><strong class="temperature-value">70 °F</strong><button class="temperature-button" aria-label="Increase target temperature">+</button></div></div>
          <div class="climate-group"><label class="climate-label" for="climate-mode">Mode</label><select class="climate-select" id="climate-mode"><option>Cool</option><option>Heat</option></select></div></div></article>`,
    ];
    const resources = document.getElementById('resources');
    resources.classList.toggle('compact-cards', compact);
    resources.innerHTML = grouped
      ? `<section class="resource-area"><h2>Living room</h2><div class="resource-area-grid">${cards.join('')}</div></section>`
      : cards.join('');
  }, {compact, grouped});
}

test('guest cards and welcome message remain usable across content widths', async ({page}) => {
  // Load the real guest template and assets without sharing a revocable grant
  // with the stateful journey tests.
  await page.goto('/__ready');
  const guestTemplate = fs.readFileSync(path.join(__dirname, '../../static/access.html'), 'utf8');
  await page.setContent(guestTemplate, {waitUntil: 'networkidle'});
  const screenshotDir = process.env.LAYOUT_SCREENSHOT_DIR;

  for (const grouped of [true, false]) {
    for (const compact of [true, false]) {
      await showGuestCards(page, {compact, grouped});
      for (const width of widths) {
        await page.setViewportSize({width, height: 844});
        const layout = await page.evaluate(() => {
          const box = (selector) => {
            const rect = document.querySelector(selector).getBoundingClientRect();
            return {x: rect.x, y: rect.y, width: rect.width, height: rect.height,
              right: rect.right, bottom: rect.bottom};
          };
          const controls = [...document.querySelectorAll('#resources button, #resources select')];
          return {
            documentWidth: document.documentElement.scrollWidth,
            clientWidth: document.documentElement.clientWidth,
            descriptionVisible: getComputedStyle(document.getElementById('description')).display !== 'none',
            contentWidth: box('.shell').width,
            first: box('[data-test="long-name"]'),
            second: box('[data-test="two-actions"]'),
            sensor: box('[data-test="sensor"]'),
            climate: box('[data-test="climate"]'),
            climateControls: box('[data-test="climate"] .climate-controls'),
            title: box('[data-test="long-name"] h2'),
            state: box('[data-test="long-name"] .entity-state'),
            sensorTitle: box('[data-test="sensor"] h2'),
            sensorState: box('[data-test="sensor"] .entity-state'),
            controls: controls.map(control => ({
              text: control.textContent,
              temperatureButton: control.classList.contains('temperature-button'),
              width: control.getBoundingClientRect().width,
              height: control.getBoundingClientRect().height,
              scrollWidth: control.scrollWidth,
              clientWidth: control.clientWidth,
            })),
            cards: [...document.querySelectorAll('.resource-card')].map(card => ({
              scrollWidth: card.scrollWidth,
              clientWidth: card.clientWidth,
            })),
          };
        });

        if (screenshotDir && compact && grouped && width === 390) {
          await page.screenshot({path: path.join(screenshotDir, 'guest-390.png'), fullPage: true});
        }
        const label = `${width}px, compact=${compact}, grouped=${grouped}`;
        expect(layout.descriptionVisible, label).toBe(true);
        expect(layout.documentWidth, label).toBeLessThanOrEqual(layout.clientWidth);
        for (const card of layout.cards) {
          expect(card.scrollWidth, label).toBeLessThanOrEqual(card.clientWidth);
        }
        expect(layout.climateControls.right, label).toBeLessThanOrEqual(layout.climate.right);
        for (const control of layout.controls) {
          expect(control.width, `${label}: ${control.text}`).toBeGreaterThanOrEqual(
            control.temperatureButton ? 44 : 88);
          expect(control.height, `${label}: ${control.text}`).toBeGreaterThanOrEqual(44);
          expect(control.scrollWidth, `${label}: ${control.text}`).toBeLessThanOrEqual(control.clientWidth);
        }
        expect(layout.title.right, label).toBeLessThanOrEqual(layout.first.right - 12);
        expect(layout.sensorTitle.right, label).toBeLessThanOrEqual(layout.sensor.right - 12);
        expect(layout.sensorState.right, label).toBeLessThanOrEqual(layout.sensor.right);
        const overlaps = (a, b) =>
          a.x < b.right - 1 && b.x < a.right - 1 && a.y < b.bottom - 1 && b.y < a.bottom - 1;
        expect(overlaps(layout.title, layout.state), label).toBe(false);
        expect(overlaps(layout.sensorTitle, layout.sensorState), label).toBe(false);
        if (compact && width <= 480) {
          expect(layout.second.y, label).toBeGreaterThan(layout.first.y);
          expect(Math.abs(layout.second.x - layout.first.x), label).toBeLessThan(2);
        }
        if (compact && width >= 768) {
          expect(Math.abs(layout.second.y - layout.first.y), label).toBeLessThan(2);
          expect(layout.second.x, label).toBeGreaterThan(layout.first.x);
          expect(Math.abs(layout.second.height - layout.first.height), label).toBeLessThan(2);
        }
      }
    }
  }
});
