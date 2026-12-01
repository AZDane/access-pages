// Capture reproducible local comparisons with system Chrome. No live service.
const {chromium} = require('../../tests/browser/node_modules/playwright');
const {join} = require('node:path');
const {pathToFileURL} = require('node:url');

async function main() {
  const browser = await chromium.launch({executablePath: '/usr/bin/google-chrome', headless: true});
  try {
    const url = pathToFileURL(join(__dirname, 'prototype.html')).href;
    for (const [name, viewport] of [
      ['desktop', {width: 1100, height: 900}],
      ['mobile', {width: 390, height: 844}],
    ]) {
      for (const variant of ['before', 'after']) {
        const page = await browser.newPage({viewport, deviceScaleFactor: 1});
        await page.goto(`${url}?variant=${variant}&layout=compact&grouped=true`);
        await page.locator('.resource-card').last().waitFor();
        await page.screenshot({path: join(__dirname, `${name}-${variant}.png`), fullPage: true});
        await page.close();
      }
    }
    for (const mode of ['light', 'dark']) {
      for (const [name, viewport] of [
        ['desktop', {width: 1100, height: 900}],
        ['mobile', {width: 390, height: 844}],
      ]) {
        const page = await browser.newPage({viewport, deviceScaleFactor: 1, colorScheme: mode});
        await page.goto(`${url}?variant=before&layout=compact&grouped=true&theme=home_assistant`);
        await page.locator('.resource-card').last().waitFor();
        await page.screenshot({path: join(__dirname, `home-assistant-${mode}-${name}.png`), fullPage: true});
        await page.close();
      }
    }
  } finally {
    await browser.close();
  }
}

main().catch((error) => { console.error(error); process.exitCode = 1; });
