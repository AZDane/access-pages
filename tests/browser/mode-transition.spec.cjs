const {test, expect} = require('@playwright/test');
const {execFileSync} = require('node:child_process');
const path = require('node:path');

// Use the actual onboarding document and assets. Only the supervisor's process
// handoff is simulated; no real LayerV key or running installation is touched.
const setup = JSON.parse(execFileSync('python3', ['-c', `
import ast, json, pathlib, sys
module = ast.parse(pathlib.Path(sys.argv[1]).read_text())
print(json.dumps({node.targets[0].id: ast.literal_eval(node.value)
    for node in module.body if isinstance(node, ast.Assign)
    and isinstance(node.targets[0], ast.Name)
    and node.targets[0].id in {"HTML", "CSS", "JAVASCRIPT"}}))
`, path.resolve(__dirname, '../../homeassistant-app/onboarding.py')], {encoding: 'utf8'}));
const prefix = '/api/hassio_ingress/browser-test/';

test('local-first owner reaches LayerV API key setup in the same mobile ingress frame', async ({page, context}) => {
  await page.setViewportSize({width: 390, height: 844});
  let switched = false;
  let healthReads = 0;
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.hostname !== '127.0.0.1') return route.abort();
    const relative = url.pathname.startsWith(prefix) ? url.pathname.slice(prefix.length) : null;
    if (relative === 'api/admin/guest-access') {
      return route.fulfill({json: {mode: 'local', local_mode_supported: true, local_status: {}}});
    }
    if (relative === 'api/admin/guest-access/mode') {
      expect(route.request().method()).toBe('POST');
      expect(route.request().postDataJSON()).toEqual({mode: 'layerv', confirmation: 'SWITCH'});
      switched = true;
      return route.fulfill({status: 202, json: {success: true, mode: 'layerv'}});
    }
    if (switched && relative === 'health') {
      healthReads++;
      if (healthReads === 1) {
        return route.fulfill({status: 503, contentType: 'text/html', body: '<p>Transitioning…</p>'});
      }
      return route.fulfill({json: {status: 'setup_required'}});
    }
    if (switched && relative === 'admin') {
      return route.fulfill({contentType: 'text/html', body: setup.HTML});
    }
    if (switched && relative === 'onboarding.css') {
      return route.fulfill({contentType: 'text/css', body: setup.CSS});
    }
    if (switched && relative === 'onboarding.js') {
      return route.fulfill({contentType: 'text/javascript', body: setup.JAVASCRIPT});
    }
    return route.continue();
  });
  await page.goto('/ha');
  const app = page.frameLocator('iframe[title="Access Pages"]');
  await app.getByRole('button', {name: 'Switch to LayerV (Recommended)', exact: true}).click();
  await app.getByRole('button', {name: 'Revoke guests and switch', exact: true}).click();
  await expect(app.getByRole('heading', {name: 'Connect to LayerV', exact: true})).toBeVisible();
  await expect(app.getByLabel('LayerV API key', {exact: true})).toBeVisible();
  await expect(app.getByLabel('LayerV API key', {exact: true})).toHaveAttribute('type', 'password');
  await expect(app.getByRole('button', {name: 'Connect LayerV (Recommended)', exact: true})).toBeVisible();
  await expect(page).toHaveURL(/\/ha$/);
  expect(page.frames()[1].url()).toMatch(/\/api\/hassio_ingress\/browser-test\/admin\?mode=/);
  expect(healthReads).toBe(2);
  expect(errors).toEqual([]);
});
