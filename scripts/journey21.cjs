const { chromium } = require('playwright');
const path = require('path');
const assert = require('assert');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  const errors = [];

  for (const width of [390, 1440]) {
    const context = await browser.newContext({ viewport: { width, height: 900 } });
    const page = await context.newPage();
    page.on('pageerror', e => { errors.push(String(e)); console.log('PAGEERROR:', String(e)); });

    const overflow = async () => page.evaluate(() => ({
      scroll: document.documentElement.scrollWidth,
      client: document.documentElement.clientWidth
    }));

    await page.goto(process.env.GAI_QA_URL || 'http://127.0.0.1:8793', { waitUntil: 'domcontentloaded' });
    await page.getByText('Start Your Allocation Analysis', { exact: true }).first().waitFor();
    assert.strictEqual(await page.getByText('Start Your Allocation Analysis', { exact: true }).count(), 1);
    assert.strictEqual(await page.getByText('Workspace', { exact: true }).count(), 0);

    await page.screenshot({ path: path.join(process.cwd(), `home-${width}.png`), fullPage: true });
    let size = await overflow();
    assert(size.scroll <= size.client + 1, `Home overflow ${width}: ${JSON.stringify(size)}`);

    for (const label of ['1W', '1Y']) {
      const control = page.getByText(label, { exact: true }).first();
      if (await control.count()) await control.click();
    }

    await page.getByText('Start Your Allocation Analysis', { exact: true }).first().click();
    await page.getByText('Advanced preferences', { exact: true }).first().click();
    await page.getByText('Open archived replay (frozen)', { exact: true }).first().click();
    await page.getByText('Investment results', { exact: true }).first().waitFor();
    assert.strictEqual(await page.getByText('Investment results', { exact: true }).first().locator('xpath=self::h1').count(), 1);

    await page.screenshot({ path: path.join(process.cwd(), `results-${width}.png`), fullPage: true });
    size = await overflow();
    assert(size.scroll <= size.client + 1, `Results overflow ${width}: ${JSON.stringify(size)}`);

    await page.reload({ waitUntil: 'domcontentloaded' });
    await page.getByText('Investment results', { exact: true }).first().waitFor();
    assert.strictEqual(await page.getByText('Investment results', { exact: true }).count(), 1);
    assert.strictEqual(await page.getByText('Workspace', { exact: true }).count(), 0);
    size = await overflow();
    assert(size.scroll <= size.client + 1, `Reload overflow ${width}: ${JSON.stringify(size)}`);

    await page.getByText('New research', { exact: true }).first().click();
    await page.getByText('Home', { exact: true }).first().click();
    await page.getByText('Start Your Allocation Analysis', { exact: true }).first().waitFor();
    assert.strictEqual(await page.getByText('Workspace', { exact: true }).count(), 0);

    await context.close();
  }

  await browser.close();
  assert.deepStrictEqual(errors, [], 'Unexpected page errors');
  console.log('QA passed; screenshots saved in', process.cwd());
})().catch(e => { console.error(e); process.exit(1); });
