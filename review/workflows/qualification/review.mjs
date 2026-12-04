import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import {createRequire} from 'node:module';

const root = path.dirname(new URL(import.meta.url).pathname);
const receipt = JSON.parse(fs.readFileSync(path.join(root, 'receipt.json')));
const require = createRequire(path.join(process.env.GUAVAJAM_SOFTWARE || path.resolve(root, '../../guavajam-source'), 'package.json'));
const {firefox} = require('playwright');
const site = receipt.render.site;
const server = http.createServer((req, res) => {
  const target = path.resolve(site, '.' + decodeURIComponent(new URL(req.url, 'http://localhost').pathname));
  if (!target.startsWith(site + path.sep) || !fs.existsSync(target) || !fs.statSync(target).isFile()) {
    res.writeHead(404); res.end(); return;
  }
  const mime = {'.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript', '.svg': 'image/svg+xml', '.wasm': 'application/wasm'};
  res.writeHead(200, {'Content-Type': mime[path.extname(target)] || 'application/octet-stream'});
  fs.createReadStream(target).pipe(res);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const browser = await firefox.launch({headless: true});
const cases = [], errors = [];
try {
  for (const width of [390, 1280]) for (const [name, workflow] of Object.entries(receipt.workflows)) {
    const page = await browser.newPage({viewport: {width, height: 1000}, colorScheme: 'light'});
    page.on('pageerror', error => errors.push({name, width, error: String(error)}));
    await page.goto(`http://127.0.0.1:${server.address().port}/editions/${receipt.render.synthetic_revision}/read/${workflow.page}`, {waitUntil: 'networkidle'});
    const result = await page.evaluate(() => {
      const header = document.querySelector('.guavajam-reader-metadata');
      const titleLabel = [...header.querySelectorAll('dt')].find(label => label.textContent.trim() === 'Title');
      const entries = [...document.querySelectorAll('.guavajam-declared-metadata dt')].map(label => {
        const value = label.nextElementSibling;
        const items = [...value.querySelectorAll('li')];
        return {label: label.textContent.trim(),
          value: items.length ? items.map(item => item.textContent.trim()) : value.textContent.trim(),
          transform: getComputedStyle(label).textTransform,
          left: label.getBoundingClientRect().left, right: value.getBoundingClientRect().right};
      });
      return {title: titleLabel.nextElementSibling.textContent.trim(), entries,
              width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth};
    });
    assert.equal(result.title, workflow.title);
    assert.equal(result.entries.length, Object.keys(workflow.metadata).length);
    for (const entry of result.entries) {
      assert.deepEqual(entry.value, workflow.metadata[entry.label]);
      assert.equal(entry.label, entry.label.toLowerCase());
      assert.equal(entry.transform, 'none');
      assert(entry.left >= 0 && entry.right <= width + 1, JSON.stringify({name, entry}));
    }
    assert(result.scrollWidth <= result.width + 1, JSON.stringify({name, result}));
    if ((name === 'guide-assets.md' || name === 'guide-software.md') && width === 390) {
      await page.screenshot({path: path.join(root, `${name.slice(0, -3)}-${width}.png`), fullPage: false});
    }
    cases.push({name, width, ...result});
    await page.close();
  }
  assert.deepEqual(errors, []);
  fs.writeFileSync(path.join(root, 'browser-receipt.json'), JSON.stringify({software: receipt.software, browser: await browser.version(), cases, errors}, null, 2) + '\n');
  console.log(JSON.stringify({workflows: Object.keys(receipt.workflows).length, cases: cases.length, errors, browser: await browser.version()}));
} finally {
  await browser.close();
  await new Promise(resolve => server.close(resolve));
}
