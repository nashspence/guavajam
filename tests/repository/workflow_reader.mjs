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
  for (const [label, revision] of [['v1', first], ['v2', latest]]) {
    const link = page.getByRole('link', {name:label, exact:true});
    assert.equal(await link.count(), 1, 'Each accepted edition has one history link');
    assert((await link.getAttribute('href')).includes(revision));
  }
  check('both accepted editions appear in the generated history', fixture.editions);
  await page.getByRole('link', {name:'v2', exact:true}).click();
  assert.equal(new URL(page.url()).pathname, '/editions/' + latest + '/read/index.html');
  await page.getByText('The tide was low.', {exact:false}).first().waitFor();
  assert((await page.locator('body').innerText()).includes('The observation was made from the shore.'));
  await page.screenshot({path:path.join(output,'latest-edition.png'),fullPage:true});
  check('latest edition contains both recorded observations', latest);
  await page.goBack();
  await page.getByRole('link', {name:'v1', exact:true}).click();
  assert.equal(new URL(page.url()).pathname, '/editions/' + first + '/read/index.html');
  await page.getByText('The tide was low.', {exact:false}).first().waitFor();
  assert(!(await page.locator('body').innerText()).includes('The observation was made from the shore.'));
  check('earlier edition keeps its earlier wording', first);
  await page.goBack();
  await page.getByRole('link', {name:'v2', exact:true}).click();
  await page.getByRole('link', {name:'Search', exact:true}).click();
  assert.equal(new URL(page.url()).pathname, '/editions/' + latest + '/read/search.html');
  check('history links and the reader search control open their selected views',
        {history_links:['v2','v1','v2'], reader_control:'Search', search_url:page.url()});
  // The passages enhancement restores its open state before exposing the toggle.
  // Inspect only after initialization, so a delayed module cannot turn this into a close.
  await page.locator('#guavajam-search-toggle').waitFor({state:'visible'});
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
