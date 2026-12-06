// Open each published demo offline and exercise its first visible control.
const { readFileSync } = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { parseArgs } = require('node:util');

async function main() {
  const { values } = parseArgs({ options: {
    repo: { type: 'string', default: path.resolve(__dirname, '../..') },
    channel: { type: 'string' }, executable: { type: 'string' }, help: { type: 'boolean' },
  } });
  if (values.help) {
    console.log('node demo-check.cjs [--repo CHECKOUT] [--channel chrome | --executable BROWSER]');
    return;
  }
  if (values.channel && values.executable) throw new Error('Choose a channel or an executable.');
  const archive = path.resolve(values.repo, 'research/mac-lab');
  const inventory = JSON.parse(readFileSync(path.join(archive, 'inventory.json'), 'utf8'));
  const names = Object.keys(inventory).filter(k => /^visualizations\/[^/]+\.html$/.test(k))
    .map(k => path.basename(k)).sort();
  if (!names.length) throw new Error('No HTML demos in the inventory.');
  const { chromium } = require('playwright');
  const browser = await chromium.launch({
    channel: values.channel, executablePath: values.executable, headless: true,
    args: ['--disable-background-networking'],
  });
  try {
    for (const name of names) {
      const context = await browser.newContext({ offline: true });
      try {
        const page = await context.newPage();
        const errors = [];
        page.on('pageerror', e => errors.push(e.message));
        page.on('requestfailed', req => errors.push(req.failure()?.errorText || 'Request failed'));
        await page.goto(pathToFileURL(path.join(archive, 'demos', name)).href);
        const controls = page.locator('button:visible:not(:disabled),[role=button]:visible,a[href^="#"]:visible,select:visible');
        await controls.first().click({ timeout: 5000 });
        if (!(await page.locator('body').innerText()).trim() || errors.length) {
          throw new Error(name + ': empty page or browser error ' + errors.join(', '));
        }
        console.log('PASS ' + name);
      } finally {
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
  console.log(names.length + ' demos opened and one control clicked in each.');
}
main().catch(e => { console.error(e.message); process.exitCode = 1; });
