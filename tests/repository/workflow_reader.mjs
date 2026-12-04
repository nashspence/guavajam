// Actual browser actions for Website generation and search's two-edition example.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import path from 'node:path';
import {chromium, firefox} from 'playwright';

const [input, output] = process.argv.slice(2);
const fixture = JSON.parse(await fs.readFile(input, 'utf8'));
await fs.mkdir(output, {recursive:true});
const browser = await ({chromium, firefox}[fixture.browser]).launch();
const checks = [], errors = [], requests = [];
const check = (name, observation) => checks.push({name, passed:true, observation});
try {
  const page = await browser.newPage({viewport:{width:1280,height:900}});
  page.on('pageerror', error => errors.push(error.message));
  page.on('request', request => requests.push(request.url()));
  page.setDefaultTimeout(20000);
  await page.goto(fixture.origin);
  const latest = fixture.editions.at(-1), first = fixture.editions[0];
  for (const revision of [first, latest]) {
    const link = page.locator('a[href*="' + revision + '"]').first();
    assert(await link.count(), 'Each accepted edition is linked');
  }
  check('both accepted editions appear in the generated history', fixture.editions);
  await page.goto(fixture.origin + 'editions/' + latest + '/read/');
  await page.getByText('The tide was low.', {exact:false}).first().waitFor();
  assert((await page.locator('body').innerText()).includes('The observation was made from the shore.'));
  await page.screenshot({path:path.join(output,'latest-edition.png'),fullPage:true});
  check('latest edition contains both recorded observations', latest);
  await page.goto(fixture.origin + 'editions/' + first + '/read/');
  assert(!(await page.locator('body').innerText()).includes('The observation was made from the shore.'));
  check('earlier edition keeps its earlier wording', first);
  await page.goto(fixture.origin + 'editions/' + latest + '/read/search.html');
  const hidden = await page.locator('#guavajam-index-search').evaluate(node=>node.hidden);
  if (hidden) await page.locator('#guavajam-search-toggle').click();
  await page.locator('input[name=q]').fill('shore');
  await page.locator('#guavajam-search button[type=submit]').click();
  await page.waitForFunction(() => {
    const results=document.querySelector('#guavajam-search-results');
    return !results.hidden && !results.hasAttribute('aria-busy') &&
      /1 (total|passage)/.test(document.querySelector('#guavajam-search-status').textContent);
  });
  assert((await page.locator('#guavajam-search-results').innerText()).includes('shore'));
  const result = page.locator('#guavajam-search-results a').first();
  const href = await result.getAttribute('href');
  assert(href.includes(latest));
  await page.screenshot({path:path.join(output,'passage-search.png'),fullPage:true});
  await result.click();
  assert(new URL(page.url()).hash, 'Search result opens an anchored source passage');
  assert((await page.locator('body').innerText()).includes('The observation was made from the shore.'));
  check('search finds shore and opens the exact source passage', {query:'shore',url:page.url()});
  assert(requests.some(url => url.includes('.wasm')));
  assert(requests.some(url => url.includes('.sqlite.gz')));
  assert.deepEqual(errors,[]);
  check('browser search loaded the required runtime without page errors',
        {runtime:requests.filter(url=>/\.wasm|\.sqlite\.gz/.test(url)),page_errors:errors});
  await fs.writeFile(path.join(output,'receipt.json'), JSON.stringify({
    browser:fixture.browser + ' ' + browser.version(), checks, requests
  },null,2)+'\n');
} finally { await browser.close(); }
