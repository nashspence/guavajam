// Review-only browser experiment over the actual synthetic signed candidate.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

const [softwarePath, receiptPath, outputPath, ...flags] = process.argv.slice(2);
assert(softwarePath && receiptPath && outputPath,
  'Usage: node review_documentation_browser.mjs SOFTWARE RECEIPT OUTPUT [--search-only]');
assert(flags.every(flag => flag === '--search-only'), 'Unknown review option');
const software = path.resolve(softwarePath);
const tests = path.join(software, 'some-implementations/a-guavajam-static-website-generator/tests');
const {chromium, firefox, webkit} = await import(pathToFileURL(path.join(software, 'node_modules/playwright/index.mjs')));
const {metadataField, metadataValue} = await import(pathToFileURL(path.join(tests, 'picker_contract.mjs')));
const {clickDisclosureArrow} = await import(pathToFileURL(path.join(tests, 'interaction_contract.mjs')));
const sourceReceipt = JSON.parse(await fs.readFile(receiptPath, 'utf8'));
const root = path.resolve(sourceReceipt.site);
const revision = sourceReceipt.synthetic_revision;
const searchOnly = flags.includes('--search-only');
const output = path.resolve(outputPath);
await fs.mkdir(output, {recursive: true});
const server = http.createServer(async (request, response) => {
  try {
    const url = new URL(request.url, 'http://localhost');
    const relative = decodeURIComponent(url.pathname.slice(1));
    const filename = path.resolve(root, !relative || relative.endsWith('/') ? relative + 'index.html' : relative);
    assert(filename.startsWith(root + path.sep));
    const content = await fs.readFile(filename);
    const types = {'.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript',
      '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.sqlite': 'application/vnd.sqlite3',
      '.json': 'application/json', '.gz': 'application/gzip'};
    response.writeHead(200, {'Content-Type': types[path.extname(filename)] ?? 'application/octet-stream',
      'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-cache', 'Content-Length': content.length});
    response.end(content);
  } catch { response.writeHead(404); response.end('Not found'); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = `http://127.0.0.1:${server.address().port}/`;
const readerBase = `${base}editions/${revision}/read/`;
const receipt = {software_revision: sourceReceipt.software_revision, synthetic_revision: revision,
  cases: [], search: [], engines: [], screenshots: [], failures: [],
  limits: ['Synthetic signed site; no production publication or public provider operation.',
    'Viewport and root-font enlargement simulations are not physical-device or novice-reader studies.']};

async function inspectReader(page, record, width, font, engine) {
  await page.setViewportSize({width, height: 900});
  await page.goto(readerBase + record.reader);
  await page.evaluate(size => {document.documentElement.style.fontSize = size;}, font);
  const state = await page.evaluate(expected => {
    const header = document.querySelector('.guavajam-reader-metadata');
    const keys = [...document.querySelectorAll('.guavajam-declared-metadata dt')].map(node => node.textContent);
    const fields = Object.fromEntries([...document.querySelectorAll('.guavajam-declared-metadata .guavajam-metadata-field')]
      .map(node => [node.querySelector('dt').textContent, node.querySelector('dd').textContent]));
    const turns = [...document.querySelectorAll('.guavajam-supporting-element > ol')]
      .filter(node => node.children.length === 1 && node.querySelector('pre') && node.querySelector('blockquote'));
    const malformed = turns.filter(node => {
      const item = node.children[0];
      const invocations = [...item.querySelectorAll('pre')].filter(block => !block.closest('blockquote'));
      return item.tagName !== 'LI' || invocations.length !== 1 ||
        !item.textContent.includes('Invoke this:') || !item.querySelector('blockquote') ||
        getComputedStyle(node).listStylePosition !== 'inside';
    }).length;
    const editionLinks = [...document.querySelectorAll('main a[href]')]
      .filter(link => link.origin === location.origin && link.pathname.endsWith('.html') &&
        link.pathname.includes('/editions/'));
    const wrongEditions = editionLinks.filter(link => !link.pathname.includes('/editions/' + expected.revision + '/'))
      .map(link => link.href);
    return {title: header?.querySelector('h1')?.textContent, main: document.querySelectorAll('main').length,
      viewport: innerWidth, scrollWidth: document.documentElement.scrollWidth, keys, fields,
      turns: turns.length, malformed, wrongEditions, localEditionLinks: editionLinks.length};
  }, {revision});
  assert(state.title && state.main === 1, 'one named main reader');
  assert(state.scrollWidth <= state.viewport + 1, `global horizontal overflow ${state.scrollWidth}/${state.viewport}`);
  assert.equal(state.malformed, 0, 'numbered invocation and quoted response stay in one native list item');
  assert.deepEqual(state.wrongEditions, [], 'reader links retain exact edition');
  if (record.type) {
    assert(state.keys.every(key => key === key.toLowerCase()), 'declared metadata labels remain lowercase');
    assert.equal(state.fields.type, record.type);
    assert.equal(state.fields.basis, record.basis);
  }
  receipt.cases.push({engine, reader: record.reader, width, font, passed: true,
    turns: state.turns, local_edition_links: state.localEditionLinks});
}

async function waitTotal(page, total) {
  await page.waitForFunction(expected => {
    const results = document.querySelector('#guavajam-search-results');
    return results && !results.hidden && !results.hasAttribute('aria-busy') &&
      document.querySelector('#guavajam-search-status').textContent === expected;
  }, `${total} total`, {timeout: 30000});
}

async function checkMetadataPresentation(page, selector) {
  const labels = await page.locator(selector + ' .guavajam-facet-type').evaluateAll(nodes => nodes.map(node => ({
    literal: node.textContent, visible: node.innerText, transform: getComputedStyle(node).textTransform,
    metadata: node.parentElement.classList.contains('guavajam-metadata')
  })));
  assert(labels.length > 0, 'real document metadata labels are present');
  for (const label of labels) {
    assert(label.metadata);
    assert.equal(label.transform, 'none', 'metadata label display preserves declared casing');
    assert.equal(label.visible, label.literal);
    assert.equal(label.literal, label.literal.toLowerCase(), 'this documentation uses lowercase labels');
  }
  const geometry = await page.evaluate(() => ({viewport: innerWidth, width: document.documentElement.scrollWidth}));
  assert(geometry.width <= geometry.viewport + 1, 'metadata filter/result layout has no global horizontal overflow');
}

async function searchDocuments(page, engine, width) {
  await page.setViewportSize({width, height: 900});
  await page.goto(readerBase + 'documents.html');
  await checkMetadataPresentation(page, '#guavajam-static-section .guavajam-facets');
  if (!await page.locator('#guavajam-query').isVisible()) await page.locator('#guavajam-search-toggle').click();
  const filters = page.locator('.guavajam-search-filters');
  if (!await filters.evaluate(node => node.open)) await clickDisclosureArrow(page, {summary: filters.locator('summary')});
  await metadataField(page, 'type');
  await metadataValue(page, 'contract element');
  await waitTotal(page, 45);
  await checkMetadataPresentation(page, '#guavajam-search-results .guavajam-facets');
  receipt.search.push({engine, width, type: 'contract element', expected: 45, passed: true});
  await metadataField(page, 'basis');
  await metadataValue(page, 'authored');
  await waitTotal(page, 18);
  await checkMetadataPresentation(page, '#guavajam-search-results .guavajam-facets');
  receipt.search.push({engine, width, type: 'contract element', basis: 'authored', expected: 18, passed: true});
  const authoredURL = page.url();
  const resultLinks = await page.locator('#guavajam-search-results h3 a').evaluateAll(nodes => nodes.map(node => node.href));
  assert.equal(resultLinks.length, 18);
  assert(resultLinks.every(url => url.includes(`/editions/${revision}/read/supporting/contract-`)));
  const screenshot = `${engine}-documents-contract-authored-${width}.png`;
  await page.screenshot({path: path.join(output, screenshot)});
  receipt.screenshots.push(screenshot);
  await page.goto(readerBase + 'documents.html');
  if (!await page.locator('#guavajam-query').isVisible()) await page.locator('#guavajam-search-toggle').click();
  if (!await filters.evaluate(node => node.open)) await clickDisclosureArrow(page, {summary: filters.locator('summary')});
  await metadataField(page, 'type');
  await metadataValue(page, 'contract element');
  await waitTotal(page, 45);
  await metadataField(page, 'basis');
  await metadataValue(page, 'generated');
  await waitTotal(page, 27);
  await checkMetadataPresentation(page, '#guavajam-search-results .guavajam-facets');
  receipt.search.push({engine, width, type: 'contract element', basis: 'generated', expected: 27, passed: true});
  const generatedLinks = await page.locator('#guavajam-search-results h3 a').evaluateAll(nodes => nodes.map(node => node.href));
  assert(generatedLinks.length > 0 && generatedLinks.every(url => url.includes(`/editions/${revision}/read/supporting/reference-`)));
  await page.goto(authoredURL);
  await waitTotal(page, 18);
  receipt.search.push({engine, width, restored_filter_url: true, expected: 18, passed: true});
}

try {
  for (const [engine, launcher] of Object.entries({chromium, firefox, webkit})) {
    if (process.env.GUAVAJAM_BROWSER_ENGINES && !process.env.GUAVAJAM_BROWSER_ENGINES.split(',').includes(engine)) continue;
    let browser;
    try {
      const executablePath = process.env['GUAVAJAM_' + engine.toUpperCase() + '_EXECUTABLE'];
      browser = await launcher.launch(executablePath ? {executablePath} : {});
    } catch (error) {
      receipt.engines.push({engine, blocked: true, message: error.message.slice(0, 3000)});
      console.log(engine + ': blocked at launch');
      continue;
    }
    const errors = [];
    const context = await browser.newContext({viewport: {width: 1280, height: 900}, reducedMotion: 'reduce'});
    const page = await context.newPage();
    page.setDefaultTimeout(15000);
    page.on('pageerror', error => errors.push(error.message));
    try {
      for (const width of searchOnly ? [] : [390, 1280]) {
        for (const font of ['100%', '200%']) {
          for (const record of sourceReceipt.current_documents) {
            try { await inspectReader(page, record, width, font, engine); }
            catch (error) { receipt.failures.push({engine, reader: record.reader, width, font, message: error.message}); }
          }
          console.log(`${engine}: ${width}px ${font}, ${sourceReceipt.current_documents.length} readers inspected`);
        }
      }
      for (const width of searchOnly ? [] : [390, 1280]) {
        for (const record of [
          ['index.html', 'manuscript', null],
          ['supporting/guide-install.html', 'install', '.guavajam-supporting-element:has(ol)'],
          ['supporting/guide-compose.html', 'first-work', '.guavajam-supporting-element:has(ol)'],
          ['supporting/contract-publication.html', 'contract', null],
        ]) {
          await page.setViewportSize({width, height: 900});
          await page.goto(readerBase + record[0]);
          if (record[2]) await page.locator(record[2]).first().scrollIntoViewIfNeeded();
          const screenshot = `${engine}-${record[1]}-${width}.png`;
          await page.screenshot({path: path.join(output, screenshot)});
          receipt.screenshots.push(screenshot);
        }
      }
      for (const width of [390, 1280]) {
        try { await searchDocuments(page, engine, width); }
        catch (error) { receipt.failures.push({engine, stage: 'search', width, message: error.message,
          status: await page.locator('#guavajam-search-status').textContent().catch(() => null)}); }
      }
      receipt.engines.push({engine, version: browser.version(), page_errors: errors});
    } finally { await browser.close(); }
  }
} finally {
  await new Promise(resolve => server.close(resolve));
  receipt.summary = {reader_cases: receipt.cases.length, search_cases: receipt.search.length,
    failures: receipt.failures.length, blocked_engines: receipt.engines.filter(item => item.blocked).map(item => item.engine)};
  await fs.writeFile(path.join(output, 'receipt.json'), JSON.stringify(receipt, null, 2) + '\n');
  console.log(JSON.stringify(receipt.summary));
}
