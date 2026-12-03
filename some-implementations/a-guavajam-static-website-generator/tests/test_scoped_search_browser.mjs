// Native browser/network witnesses for scope, activation and recovery.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {chromium, firefox, webkit} from 'playwright';
import axe from 'axe-core';
import {picker, openPicker, metadataField, metadataValue, facetOptions} from './picker_contract.mjs';
import {clickDisclosureArrow, fixedPageHorizontalScroll, searchEvidence, recordTitleTypography, publicationMetadataDisclosure, publicationMetadataPrint} from './interaction_contract.mjs';

const [fixturePath, output] = process.argv.slice(2);
const fixture = JSON.parse(await fs.readFile(fixturePath, 'utf8'));
await fs.mkdir(output, {recursive: true});
const root = path.resolve(fixture.root), served = [];
let fault = null, noStoreOrdinary = false;
const server = http.createServer(async (request, response) => {
  try {
    const url = new URL(request.url, 'http://localhost');
    const filename = path.resolve(root, '.' + decodeURIComponent(url.pathname) + (url.pathname.endsWith('/') ? 'index.html' : ''));
    assert(filename.startsWith(root + path.sep));
    let body = await fs.readFile(filename);
    served.push(url.pathname);
    if (fault === 'wrong-generation' && url.pathname.endsWith('/SEARCH.json')) {
      const routing = JSON.parse(body.toString());
      if (routing.history) {
        routing.history.generation = '0'.repeat(64);
        body = Buffer.from(JSON.stringify(routing)); fault = null;
      }
    }
    if (fault && url.pathname.includes('/history.') && url.pathname.endsWith('.sqlite.gz')) {
      const active = fault; fault = null;
      if (active === 'delay') await new Promise(resolve => setTimeout(resolve, 1200));
      if (active === 'truncate') body = body.subarray(0, body.length - 9);
      if (active === 'digest') { body = Buffer.from(body); body[4] ^= 1; }
    }
    const types = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript',
      '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.gz': 'application/gzip', '.json': 'application/json'};
    response.writeHead(200, {'Content-Type': types[path.extname(filename)] || 'application/octet-stream',
      'Cache-Control': filename.endsWith('.sqlite.gz') ?
        (noStoreOrdinary && !url.pathname.includes('/history.') ? 'no-store' : 'public,max-age=31536000,immutable') : 'no-cache',
      'Content-Length': body.length, 'X-Content-Type-Options': 'nosniff'});
    response.end(body);
  } catch { response.writeHead(404); response.end(); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = 'http://127.0.0.1:' + server.address().port + '/';
const work = base + fixture.work;
const engines = {chromium, firefox, webkit};
const selected = (process.env.GUAVAJAM_BROWSER_ENGINES || 'chromium,firefox,webkit').split(',');
assert(selected.length && selected.every(name => Object.hasOwn(engines, name)));
const reports = [];
const runtimeRequest = url => /(?:\.wasm|sqlite3\.mjs|search-worker\.js)(?:\?|$)/.test(url);
const indexRequest = url => /(?:\.wasm|sqlite3\.mjs|search-worker\.js|\.sqlite(?:\.gz)?)(?:\?|$)/.test(url);
async function complete(page, total, history = false) {
  try {
    await page.waitForFunction(expected => {
      const results = document.querySelector('#guavajam-search-results');
      return !results.hidden && !results.hasAttribute('aria-busy') &&
        document.querySelector('#guavajam-search-status').textContent === expected;
    }, String(total) + (history ? (total === 1 ? ' passage' : ' passages') : ' total'));
  } catch (error) {
    const state = await page.evaluate(() => ({url: location.href,
      status: document.querySelector('#guavajam-search-status').textContent,
      message: document.querySelector('#guavajam-search-message')?.textContent,
      scope: document.querySelector('form').dataset.scope,
      errors: window.scopeErrors || []}));
    throw new Error('Search did not complete: ' + JSON.stringify(state), {cause: error});
  }
}
async function submit(page, term, total, history = false) {
  await page.locator('input[name=q]').fill(term);
  await page.locator('#guavajam-search button[type=submit]').click();
  await complete(page, total, history);
}
async function open(page) {
  if(await page.locator('#guavajam-index-search').evaluate(n=>n.hidden))await page.locator('#guavajam-search-toggle').click();
}
async function literalMetadataLabels(page, selector) {
  const labels = await page.locator(selector + ' .guavajam-facet-type').evaluateAll(nodes => nodes.map(node => ({
    literal: node.textContent, visible: node.innerText, transform: getComputedStyle(node).textTransform,
    metadata: node.parentElement.classList.contains('guavajam-metadata')
  })));
  assert(labels.some(label => label.literal === 'Empty'), 'Include the empty-list metadata label');
  assert(labels.some(label => label.literal === 'Applies to'), 'Include a mixed-case metadata label');
  for (const label of labels) {
    assert(label.metadata, 'Every literal metadata badge shares its presentation, including empty lists');
    assert.equal(label.transform, 'none', 'Display the declared field spelling without visual case conversion');
    assert.equal(label.visible, label.literal);
  }
}
try {
  for (const name of selected) {
    const executablePath = name === 'chromium' ? process.env.GUAVAJAM_CHROMIUM_EXECUTABLE : undefined;
    const browser = await engines[name].launch(executablePath ? {executablePath} : {});
    const errors = [];
    try {
      const context = await browser.newContext({viewport: {width: 390, height: 844}});
      await context.addInitScript(() => {
        window.scopeErrors = []; window.scopeWorkerStarts = 0; window.scopeQueries = [];
        // Observe the consumer's actual end-of-stream, rather than an
        // unbounded protocol response-finished notification from Playwright.
        window.scopePreparedDownloads = 0;
        const originalFetch = window.fetch;
        window.fetch = async (...args) => {
          const response = await originalFetch(...args);
          if (response.url.endsWith('.sqlite.gz') && response.body) {
            const getReader = response.body.getReader.bind(response.body);
            response.body.getReader = (...options) => {
              const reader = getReader(...options), read = reader.read.bind(reader);
              reader.read = async (...options) => {
                const chunk = await read(...options);
                if (chunk.done) window.scopePreparedDownloads++;
                return chunk;
              };
              return reader;
            };
          }
          return response;
        };
        const OriginalWorker = window.Worker;
        window.Worker = class extends OriginalWorker {
          constructor(...args) {
            super(...args); window.scopeWorkerStarts++;
            this.addEventListener('message', event => {
              if (event.data?.ok === false) window.scopeErrors.push(event.data);
            });
          }
          postMessage(data, ...args) {
            if (data.action === 'search') window.scopeQueries.push(data.term);
            return super.postMessage(data, ...args);
          }
        };
      });
      const page = await context.newPage();
      page.setDefaultTimeout(15000);
      page.on('pageerror', error => errors.push(error.message));
      const requests = [];
      context.on('request', request => requests.push(request.url()));
      noStoreOrdinary = true;
      for (const [url, scope, term] of [
        [base, 'index', 'Currenttitle'],
        [work, 'versions', 'Currentmessageselector'],
        [work + 'editions/' + fixture.latest + '/read/documents.html', 'documents', 'Directoryabstractselector'],
        [work + 'editions/' + fixture.latest + '/read/search.html', 'passages', 'Currentbodyselector']
      ]) {
        requests.length = 0;
        const firstRequest = served.length;
        const preparing = page.waitForResponse(response =>
          path.basename(new URL(response.url()).pathname).startsWith(scope + '.') &&
          response.url().endsWith('.sqlite.gz'));
        await page.goto(url);
        const prepared = await preparing;
        assert.equal(prepared.status(), 200);
        await page.waitForFunction(() => window.scopePreparedDownloads === 1);
        assert.equal(await page.evaluate(() => window.scopeWorkerStarts), 0, scope + ': preparation starts no worker');
        assert.equal(requests.filter(runtimeRequest).length, 0, scope + ': no WASM on page load');
        assert(await page.locator('#guavajam-search-spinner').isHidden());
        assert(await page.locator('#guavajam-search-cancel').isHidden());
        assert(await page.locator('#guavajam-search-results').isHidden());
        assert.equal(page.url(), url);
        await open(page);
        await page.locator('input[name=q]').fill(' … ');
        await clickDisclosureArrow(page);
        assert(await page.locator('.guavajam-filter-fields').evaluate(node=>!!node.firstElementChild.querySelector('select[name=sort]')),'Every scope starts with Sort');
        await page.locator('select[name=sort]').selectOption('relevance');
        await page.waitForTimeout(300);
        assert.equal(requests.filter(runtimeRequest).length, 0, scope + ': reveal, punctuation and filters do not initialize');
        assert(Number(await page.locator('input[name=q]').evaluate(node => parseFloat(getComputedStyle(node).fontSize))) >= 16);
        const staticTotal = Number((await page.locator('#guavajam-search-status').textContent()).match(/[0-9]+/)[0]);
        if (scope === 'documents') {
          // Uncommitted IME text must not activate even a prepared corpus.
          await page.evaluate(() => {
            const input = document.querySelector('input[name=q]');
            input.focus(); input.dispatchEvent(new CompositionEvent('compositionstart', {bubbles: true}));
            input.value = '仮';
            input.dispatchEvent(new InputEvent('input', {bubbles: true, isComposing: true}));
          });
          await page.waitForTimeout(300);
          assert.equal(await page.evaluate(() => window.scopeWorkerStarts), 0);
        }
        const activation = await page.evaluate(({term, scope}) => {
          const input = document.querySelector('input[name=q]');
          input.focus();
          if (scope === 'documents') {
            input.value = term;
            input.dispatchEvent(new CompositionEvent('compositionend', {bubbles: true, data: term}));
          } else {
            input.value = term.slice(0, 1);
            input.dispatchEvent(new InputEvent('input', {bubbles: true}));
          }
          const starts = window.scopeWorkerStarts;
          input.value = term;
          input.dispatchEvent(new InputEvent('input', {bubbles: true}));
          return {starts, workers: window.scopeWorkerStarts, queries: [...window.scopeQueries]};
        }, {term, scope});
        assert.deepEqual(activation, {starts: 1, workers: 1, queries: []},
          'first meaningful input initializes immediately without executing an intermediate query');
        await complete(page, 1);
        assert.deepEqual(await page.evaluate(() => window.scopeQueries), [term]);
        assert.equal(new URL(page.url()).searchParams.get('q'), term);
        assert(await page.locator('input[name=q]').evaluate(node => node === document.activeElement));
        // Submit bypasses the warm debounce, including an intentionally empty search.
        await page.evaluate(() => {
          const input = document.querySelector('input[name=q]');
          input.value = ''; input.dispatchEvent(new InputEvent('input', {bubbles: true}));
          document.querySelector('#guavajam-search').requestSubmit();
        });
        assert.deepEqual(await page.evaluate(() => window.scopeQueries), [term, '']);
        await complete(page, staticTotal);
        await recordTitleTypography(page, {stress: true});
        await page.locator('input[name=q]').fill(term);
        await complete(page, 1);
        await searchEvidence(page);
        const artifacts = requests.filter(value => /\.sqlite\.gz(?:\?|$)/.test(value));
        assert.equal(artifacts.length, 1);
        assert.equal(served.slice(firstRequest).filter(value => value.endsWith('.sqlite.gz')).length, 1,
          'one server GET even when HTTP caching is disabled');
        assert(path.basename(new URL(artifacts[0]).pathname).startsWith(scope + '.'));
        assert(!artifacts.some(value => value.includes('/history.')));
        assert(!requests.some(value => /(?:fflate\.mjs|search-chunks\.js)$/.test(new URL(value).pathname)), 'Small scopes avoid loading the chunk implementation');
        if (scope === 'documents' || scope === 'passages')
          assert(artifacts[0].includes('/editions/' + fixture.latest + '/'));
        await fixedPageHorizontalScroll(page);
        if (scope === 'index' || scope === 'versions') {
          const before = requests.filter(indexRequest).length;
          await page.locator('input[name=q]').fill('Historicalbodyselector');
          await complete(page, 0);
          assert.equal(requests.filter(indexRequest).length, before, 'Loaded ordinary refinements reuse the corpus');
        }
        if (scope === 'versions') {
          const versions = page.locator('input[name=search-scope][value=versions]');
          const history = page.locator('input[name=search-scope][value=history]');
          await versions.focus(); await versions.press('ArrowRight');
          assert(await history.isChecked());
          assert(await history.evaluate(node => node === document.activeElement));
          await history.press('ArrowLeft');
          assert(await versions.isChecked());
          assert(await versions.evaluate(node => node === document.activeElement));
        }
      }
      noStoreOrdinary = false;

      await page.goto(work + 'editions/' + fixture.latest + '/read/search.html');
      await open(page);
      for (const term of ['Windowstartselector Windowendselector', 'Oversizedprefixselector']) {
        await submit(page, term, 1);
        await searchEvidence(page);
        assert((await page.locator('#guavajam-search-results .guavajam-search-excerpt').textContent()).length < 2400);
        await fixedPageHorizontalScroll(page);
      }

      // Busy/cancel feedback owns permanent heading slots. Editing during the
      // first ordinary download must refine its eventual query, not cancel it.
      for (const url of [base, work]) {
        requests.length = 0;
        let releaseDatabase;
        const gate = new Promise(resolve => { releaseDatabase = resolve; });
        await page.route('**/*.sqlite.gz', async route => { await gate; await route.continue(); });
        let heading, before;
        try {
          const preparing = page.waitForRequest(request => request.url().endsWith('.sqlite.gz'));
          await page.goto(url); await open(page); await preparing;
          heading = page.locator('.guavajam-list-header');
          before = await heading.boundingBox();
          assert(await page.locator('#guavajam-search-spinner').isHidden(), 'speculation has no busy UI');
          assert.equal(await page.evaluate(() => window.scopeWorkerStarts), 0);
          await page.locator('input[name=q]').fill('C');
          await page.getByRole('button', {name: 'Cancel search', exact: true}).waitFor();
          assert.equal(await page.evaluate(() => window.scopeWorkerStarts), 1);
          assert.deepEqual(await page.evaluate(() => window.scopeQueries), []);
          const during = await heading.boundingBox();
          assert.equal(during.height, before.height);
          const cancel = page.getByRole('button', {name: 'Cancel search', exact: true});
          assert.equal(await cancel.locator('svg.guavajam-icon-x').count(), 1);
          assert(!await cancel.evaluate(node => !!node.closest('[aria-hidden="true"]')));
          await page.locator('input[name=q]').fill(url === base ? 'Currenttitle' : 'Currentmessageselector');
        } finally { releaseDatabase(); }
        await complete(page, 1);
        assert.equal(requests.filter(value => value.endsWith('.sqlite.gz')).length, 1, 'overlap adopts the in-flight preparation');
        assert.deepEqual(await page.evaluate(() => window.scopeQueries),
          [url === base ? 'Currenttitle' : 'Currentmessageselector'], 'only the latest text is queried after initialization');
        await page.locator('input[name=q]').fill('');
        await complete(page, url === base ? 1 : fixture.editions);
        assert.equal((await heading.boundingBox()).height, before.height);
        await page.unroute('**/*.sqlite.gz');
      }

      // Cancel while first-input initialization/debounce is outstanding.
      await page.goto(base); await open(page);
      await page.evaluate(() => {
        const input = document.querySelector('input[name=q]');
        input.value = 'Currenttitle'; input.dispatchEvent(new InputEvent('input', {bubbles: true}));
        document.querySelector('#guavajam-search-cancel').click();
      });
      await page.waitForTimeout(300);
      assert.deepEqual(await page.evaluate(() => window.scopeQueries), []);
      assert(await page.locator('#guavajam-search-results').isHidden());
      await page.getByRole('button', {name: 'Retry search', exact: true}).click();
      await complete(page, 1);

      // Generic options are independent of the main search database, and
      // selected values retain exact literal identity in queries and URLs.
      requests.length = 0;
      const documentsURL = work + 'editions/' + fixture.latest + '/read/documents.html';
      await page.goto(documentsURL);
      await literalMetadataLabels(page, '#guavajam-static-section .guavajam-facets');
      await open(page);
      await clickDisclosureArrow(page);
      await metadataField(page,'Literal');
      assert.equal(requests.filter(runtimeRequest).length,0,'Field discovery does not initialize the search index');
      await metadataValue(page,'001');await complete(page,1);
      assert(requests.some(runtimeRequest),'Selecting a literal applies its filter');
      await metadataField(page,'Applies to');
      for (const value of ['01', 'A', '']) await metadataValue(page,value);
      await complete(page,1);
      await page.locator('#guavajam-search button[type=submit]').click();
      await complete(page, 1);
      const filters = JSON.parse(new URL(page.url()).searchParams.get('metadata'));
      assert.deepEqual(filters, [{key: 'Literal', values: ['001']}, {key: 'Applies to', values: ['01','A','']}]);
      const facets=page.locator('#guavajam-search-results .guavajam-facets').first();
      await literalMetadataLabels(page, '#guavajam-search-results .guavajam-facets');
      const order=await facets.locator(':scope > .guavajam-facet').evaluateAll(nodes=>nodes.map(node=>({field:node.dataset.field,value:node.dataset.value,selected:node.querySelector('button')?.getAttribute('aria-pressed')==='true'})));
      assert.deepEqual(order.filter(item=>item.selected).map(item=>[item.field,item.value]),[['Applies to','01'],['Applies to','A'],['Applies to',''],['Literal','001']]);
      assert(order.slice(0,4).every(item=>item.selected)&&order.slice(4).every(item=>!item.selected),'All selected metadata values precede every unselected value');
      const lane=page.locator('.guavajam-selected-filters');
      for (const width of [320,390]) {
        await page.setViewportSize({width,height:844});
        const layout=await lane.evaluate(node=>{
          const row=node.previousElementSibling.getBoundingClientRect(), box=node.getBoundingClientRect();
          const children=[...node.children].map(item=>item.getBoundingClientRect());
          return {below:box.top>=row.bottom,scrollable:node.scrollWidth>node.clientWidth,
            oneLine:children.every(item=>Math.abs(item.top-children[0].top)<1),
            overflow:getComputedStyle(node).overflowX,bar:getComputedStyle(node).scrollbarWidth,
            pageOverflow:document.documentElement.scrollWidth>innerWidth+1};
        });
        assert.equal(layout.below,true);
        assert.equal(layout.scrollable,false);
        assert.equal(layout.overflow,'visible');
        assert.equal(layout.pageOverflow,false);
        assert(await lane.locator('li').evaluateAll(nodes => nodes.every(n=>{
          const b=n.getBoundingClientRect(), p=n.parentElement.getBoundingClientRect();
          const button=n.querySelector('button').getBoundingClientRect();
          return b.right<=p.right+1 && button.width>0 && button.right<=b.right+1;
        })), 'active filters wrap as complete units with reachable removal controls');
      }
      await page.screenshot({path:path.join(output,name+'-metadata-active-filters.png'),fullPage:true});
      // Actual signed fixture: 80 ordinary versions and one 28,000-character
      // value. No visual cap on the collection; preserve literal filter data.
      for (const width of [320,390,768,1200]) {
        await page.setViewportSize({width,height:844});
        const geometry=await facets.evaluate(n=>{
          const rows=[...n.children], bounds=n.getBoundingClientRect();
          const long=rows.find(row=>row.dataset.value?.length===28000);
          const label=long?.querySelector('.guavajam-facet-type');
          const value=long?.querySelector('.guavajam-facet-value');
          return {versions:rows.filter(row=>row.dataset.field==='Versions').length,
            longLength:value?.textContent.length, exact:long?.dataset.value===value?.textContent,
            labelReadable:label?.scrollWidth<=label?.clientWidth+1,
            clipped:value?.scrollWidth>value?.clientWidth+1, ellipsis:value&&getComputedStyle(value).textOverflow,
            contained:rows.every(row=>row.getBoundingClientRect().right<=bounds.right+1),
            wrap:getComputedStyle(n).flexWrap, pageOverflow:document.documentElement.scrollWidth>innerWidth+1};
        });
        assert.deepEqual(geometry,{versions:80,longLength:28000,exact:true,labelReadable:true,
          clipped:true,ellipsis:'ellipsis',contained:true,wrap:'wrap',pageOverflow:false});
      }
      await page.setViewportSize({width:390,height:844});
      await page.goto(documentsURL + '?q=&metadata=' + encodeURIComponent(JSON.stringify([
        {key: 'Literal', values: ['001']}, {key: 'Applies to', values: ['a']}]))); 
      await complete(page, 0);
      requests.length = 0;
      await page.goto(documentsURL);
      await open(page);
      await clickDisclosureArrow(page);
      await metadataField(page,'Longliteral'); await metadataValue(page,'İ'.repeat(28000));
      assert(requests.some(runtimeRequest),'Long literal filters apply immediately');
      await page.locator('#guavajam-search button[type=submit]').click();
      await complete(page,1);
      const largeStateURL = page.url();
      assert(new URL(largeStateURL).hash.startsWith('#guavajam-metadata='));
      assert(!new URL(largeStateURL).searchParams.has('metadata'));
      await fixedPageHorizontalScroll(page);
      await page.goto(largeStateURL);
      await complete(page,1);
      if (!await page.locator('details.guavajam-search-filters').evaluate(node => node.open))
        await clickDisclosureArrow(page);
      const selectedLarge = page.getByRole('button',{name:/^Remove Longliteral:/});
      await selectedLarge.waitFor();
      assert.equal(await selectedLarge.getAttribute('aria-label'), 'Remove Longliteral: ' + 'İ'.repeat(28000));
      await page.locator('input[name=q]').fill('Directoryabstractselector');
      await page.locator('#guavajam-search button[type=submit]').click();
      await complete(page,1);
      await selectedLarge.click();
      await complete(page,1);
      assert.equal(new URL(page.url()).hash,'');
      await page.goBack();
      await complete(page,1);
      assert(new URL(page.url()).hash.startsWith('#guavajam-metadata='));
      assert(requests.every(value => new URL(value).pathname.length + new URL(value).search.length < 4096));

      // Field and value discovery share native pickers, exact prefix totals,
      // icon-only paging and literal selection with visible document facets.
      await page.goto(documentsURL);
      const literalFacet = page.locator('#guavajam-static-section .guavajam-facet[data-field="Software version"]');
      await literalFacet.locator('button').waitFor();
      assert(await page.locator('#guavajam-index-search').evaluate(n=>n.hidden));
      const beforeDirect=await page.evaluate(()=>window.scopeWorkerStarts);
      assert.equal(beforeDirect,0,'Document labels do not initialize a search worker before activation');
      await literalFacet.locator('button').click();
      await complete(page, 1);
      assert(await page.locator('#guavajam-index-search').evaluate(n=>n.hidden),'Document metadata filters without opening Search');
      assert((await page.evaluate(()=>window.scopeWorkerStarts))>beforeDirect,'Direct metadata activation deliberately initializes its corpus');
      const selectedVersion = page.locator('#guavajam-search-results button[data-field="Software version"]');
      assert.equal(await selectedVersion.getAttribute('aria-pressed'), 'true');
      const selectedStyle = await selectedVersion.evaluate(node => getComputedStyle(node).backgroundColor);
      assert(!['transparent', 'rgba(0, 0, 0, 0)'].includes(selectedStyle));
      await selectedVersion.click(); await complete(page, 1);
      assert.equal(await selectedVersion.getAttribute('aria-pressed'), 'false');
      assert(!await page.locator('details.guavajam-search-filters').evaluate(node=>node.open),'Inline metadata activation preserves a closed filter reveal');
      await open(page);
      await clickDisclosureArrow(page);
      await metadataField(page,'Versions');
      const valuesPicker = await openPicker(page,'metadata-value');
      await valuesPicker.locator('.sp-status').filter({hasText:/^80 choices/}).waitFor();
      assert.equal(await valuesPicker.locator('.sp-option').count(),32);
      await valuesPicker.locator('.sp-search').fill('1.7');
      await valuesPicker.locator('.sp-status').filter({hasText:/^11 choices/}).waitFor();
      for (const width of [320,390,768]) {
        await page.setViewportSize({width,height:844}); await fixedPageHorizontalScroll(page, {field: valuesPicker.locator('.sp-search')});
        const box = await valuesPicker.locator('.sp-panel').boundingBox();
        assert(box.x >= -1 && box.x + box.width <= width + 1);
      }
      await page.setViewportSize({width:390,height:844});
      await page.waitForFunction(() => {
        const box = document.querySelector('[data-picker="metadata-value"] .sp-panel').getBoundingClientRect();
        return box.right <= innerWidth + 1 && box.bottom <= innerHeight + 1;
      });
      for (const colorScheme of ['light','dark']) {
        await page.emulateMedia({colorScheme});
        await page.screenshot({path:path.join(output,name+'-metadata-'+colorScheme+'.png'),fullPage:true});
      }
      await valuesPicker.locator('.sp-done').click();

      await page.goto(base);
      await open(page);
      await clickDisclosureArrow(page);
      assert.deepEqual((await facetOptions(page,'keyword')).map(item=>item.key),['Currenttag']);
      const subjects = await facetOptions(page,'subject');
      assert.equal(subjects.length,2);
      assert(subjects.some(item=>item.label.includes('Authority A')) && subjects.some(item=>item.label.includes('Authority B')));
      for (const width of [320, 390]) {
        await page.setViewportSize({width, height: 844});
        const from = page.locator('input[name=from]'), to = page.locator('input[name=to]');
        const a = await from.boundingBox(), b = await to.boundingBox();
        assert.equal(a.y, b.y); assert(a.x + a.width < b.x); assert(b.x + b.width <= width);
        assert.equal(await page.locator('.guavajam-date-range .guavajam-icon-calendar-days').count(), 0,
          'native date controls do not repeat the calendar affordance in their labels');
        await fixedPageHorizontalScroll(page);
      }
      await page.setViewportSize({width: 390, height: 844});
      const tag = page.locator('#guavajam-static-section button[data-facet=keyword]').first();
      await tag.click(); await complete(page, 1);
      assert.equal(await page.locator('#guavajam-search-results button[data-facet=keyword]').first().getAttribute('aria-pressed'), 'true');
      await page.locator('#guavajam-search-results button[data-facet=keyword]').first().click();
      await complete(page, 1);
      await page.screenshot({path: path.join(output, name + '-work-filters.png'), fullPage: true});
      for (const name of ['from','to']) {
        const field = page.locator('input[name=' + name + ']');
        assert.equal(await field.inputValue(),'2025-11-01');
        assert.equal(await field.getAttribute('min'),'2025-11-01');
        assert.equal(await field.getAttribute('max'),'2025-11-01');
      }
      await page.locator('input[name=from]').fill('');
      await page.locator('input[name=from]').dispatchEvent('change');
      assert.equal(await page.locator('input[name=from]').inputValue(),'2025-11-01');
      await complete(page,1);

      requests.length = 0;
      await page.goto(work + '?scope=history');
      await page.waitForTimeout(300);
      assert.equal(requests.filter(indexRequest).length, 0, 'A mode-only URL is passive');
      assert(await page.locator('input[name=search-scope][value=history]').isChecked());
      await page.locator('input[name=q]').fill('Historicalbodyselector');
      await page.waitForTimeout(300);
      assert.equal(requests.filter(indexRequest).length, 0, 'Selecting and editing history never downloads it');
      assert(await page.locator('#guavajam-search-results').isHidden());
      await page.locator('#guavajam-search button[type=submit]').click();
      await complete(page, 1, true);
      await searchEvidence(page);
      const historicalTarget = await page.locator('#guavajam-search-results h3 a').first().getAttribute('href');
      assert(historicalTarget.includes(fixture.older));
      assert(historicalTarget.startsWith(work), 'History targets stay in this work');
      assert.equal((await page.request.get(historicalTarget)).status(), 200, 'Historical source target is reachable');
      assert.equal(await page.locator('#guavajam-search-results .guavajam-citation').count(), 0);
      assert((await page.locator('#guavajam-search-results h3 a').getAttribute('href')).includes(fixture.older));
      const historyCount = requests.filter(value => /\/history\..*\.sqlite\.gz$/.test(value)).length;
      assert.equal(historyCount, 1);
      await page.screenshot({path: path.join(output, name + '-history-mobile.png'), fullPage: true});
      await page.locator('input[name=q]').fill('Missingtoken');
      await page.waitForTimeout(300);
      assert(await page.locator('#guavajam-search-results').isHidden(), 'History edits require deliberate execution');
      assert.equal(requests.filter(value => /\/history\..*\.sqlite\.gz$/.test(value)).length, historyCount);
      await page.locator('#guavajam-search button[type=submit]').click();
      await complete(page, 0, true);

      await page.goto(work + '?scope=history&q=Historicalbodyselector');
      await complete(page, 1, true);
      await page.locator('input[name=search-scope][value=versions]').check();
      assert(await page.locator('#guavajam-search-results').isHidden());
      await submit(page, 'Currentmessageselector', 1);
      await page.goBack();
      assert(await page.locator('input[name=search-scope][value=versions]').isChecked());
      assert(await page.locator('#guavajam-search-results').isHidden());
      await page.goBack();
      await complete(page, 1, true);
      assert(await page.locator('input[name=search-scope][value=history]').isChecked());

      await page.evaluate(axe.source);
      const accessibility = await page.evaluate(async () => {
        const results = await axe.run(document, {rules: {'color-contrast': {enabled: true}}});
        return results.violations.filter(item => ['serious', 'critical'].includes(item.impact)).map(item => item.id);
      });
      assert.deepEqual(accessibility, []);
      await context.close();

      for (const scenario of ['cancel', 'retry', 'switch', 'digest', 'generation']) {
        const recoveryContext = await browser.newContext({viewport: {width: 390, height: 844}});
        const recovery = await recoveryContext.newPage();
        recovery.setDefaultTimeout(15000);
        recovery.on('pageerror', error => errors.push(error.message));
        await recovery.goto(work + '?scope=history');
        await recovery.locator('input[name=q]').fill('Historicalbodyselector');
        fault = scenario === 'retry' ? 'truncate' : scenario === 'digest' ? 'digest' :
          scenario === 'generation' ? 'wrong-generation' : 'delay';
        const fetching = recovery.waitForRequest(request => /\/history\..*\.sqlite\.gz$/.test(request.url()));
        await recovery.locator('#guavajam-search button[type=submit]').click();
        await fetching;
        if (['retry', 'digest', 'generation'].includes(scenario)) {
          await recovery.getByRole('button', {name: 'Retry search', exact: true}).waitFor();
          assert(await recovery.locator('#guavajam-search-results').isHidden());
          assert.equal(await recovery.locator('#guavajam-search-status').textContent(), '3 total');
          await recovery.getByRole('button', {name: 'Retry search', exact: true}).click();
          await complete(recovery, 1, true);
        } else if (scenario === 'cancel') {
          await recovery.getByRole('button', {name: 'Cancel search', exact: true}).click();
          await recovery.waitForTimeout(1400);
          assert(await recovery.locator('#guavajam-search-results').isHidden());
          assert.equal(await recovery.locator('#guavajam-search-status').textContent(), '3 total');
        } else {
          await recovery.locator('input[name=search-scope][value=versions]').check();
          await submit(recovery, 'Currentmessageselector', 1);
          await recovery.waitForTimeout(1400);
          assert.equal(await recovery.locator('#guavajam-search-status').textContent(), '1 total');
          assert((await recovery.locator('#guavajam-search-results').textContent()).includes('Currentmessageselector'));
        }
        await recoveryContext.close();
      }

      // A module import cannot be aborted. Changing scope while it loads must
      // fence its later continuation so old controls cannot reappear.
      const delayedContext=await browser.newContext({viewport:{width:390,height:844}});
      const delayed=await delayedContext.newPage();delayed.setDefaultTimeout(15000);
      delayed.on('pageerror',error=>errors.push(error.message));
      let releaseFacets;
      const blockedFacets=new Promise(resolve=>{releaseFacets=resolve;});
      const facetRequest=delayed.waitForRequest(request=>new URL(request.url()).pathname.endsWith('/search-facets.js'));
      await delayed.route('**/search-facets.js',async route=>{await blockedFacets;await route.continue();});
      await delayed.goto(work);await open(delayed);
      await clickDisclosureArrow(delayed);
      await delayed.locator('input[name=search-scope][value=history]').check();await facetRequest;
      await delayed.locator('input[name=search-scope][value=versions]').check();releaseFacets();
      await delayed.evaluate(async()=>{
        await import(new URL('search-facets.js',new URL(document.querySelector('form').dataset.worker,document.baseURI)));
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
      });
      assert.equal(await delayed.locator('.guavajam-metadata-filters').count(),0,'A stale history picker import cannot mount in versions scope');
      await delayedContext.close();

      const staticContext = await browser.newContext({javaScriptEnabled: false});
      const staticPage = await staticContext.newPage();
      await staticPage.goto(work);
      assert.equal(await staticPage.locator('#guavajam-static-section li').count(), 3);
      assert(await staticPage.locator('#guavajam-index-search').isHidden());
      assert.equal(await staticPage.locator('a[rel=alternate]').count(), 0);
      await staticPage.goto(documentsURL);
      await literalMetadataLabels(staticPage, '#guavajam-static-section .guavajam-facets');
      // The signed fixture already has 80 version literals and a very long
      // scalar. Exercise the actual reader, independent of the search runtime.
      const noteURL = work + 'editions/' + fixture.latest + '/read/supporting/note.html';
      for (const width of [320, 390, 768, 1200]) {
        await staticPage.setViewportSize({width, height: 900});
        await staticPage.goto(noteURL);
        const group = staticPage.locator('.guavajam-declared-metadata');
        assert.equal(await group.getAttribute('id'), 'metadata');
        assert.equal(await group.locator('h2').count(), 0);
        assert.equal(await group.locator('a[href="#metadata"]').count(), 1);
        const cite = group.locator('a.guavajam-passage-cite[download]');
        assert.equal(await cite.getAttribute('href'), 'note.cite/passage/metadata.json');
        if (width === 390) {
          const destination = new URL(await cite.getAttribute('href'), staticPage.url());
          const response = await staticPage.request.get(destination.href);
          assert.equal(response.status(), 200);
          const before = staticPage.url(), downloading = staticPage.waitForEvent('download');
          await cite.click();
          const download = await downloading;
          assert.equal(await download.failure(), null);
          const bytes = await fs.readFile(await download.path());
          assert.deepEqual(bytes, await response.body());
          const citation = JSON.parse(bytes);
          assert.equal(citation.anchor, 'metadata');
          assert.equal(citation.document, 'content/supporting/note.md');
          assert.equal(citation.revision, fixture.latest);
          assert.equal(staticPage.url(), before);
        }
        const versionRow = group.locator('.guavajam-metadata-field').filter({has: staticPage.locator('dt', {hasText: /^Versions$/})});
        const items = versionRow.locator('ul.guavajam-metadata-values > li');
        assert.deepEqual(await items.allTextContents(), Array.from({length:80}, (_, n) => '1.' + n + '.0'));
        assert(await items.evaluateAll(nodes => {
          const list = nodes[0].parentElement, box = list.getBoundingClientRect();
          const rows = new Set(nodes.map(n => Math.round(n.getBoundingClientRect().top)));
          return rows.size < nodes.length && nodes.every(n => n.getBoundingClientRect().right <= box.right + 1);
        }), 'version values pack into wrapping native list rows');
        const literal = group.locator('.guavajam-metadata-field').filter({has: staticPage.locator('dt', {hasText: /^Literal$/})});
        assert.equal(await literal.locator('dd').textContent(), '001');
        const empty = group.locator('.guavajam-metadata-field').filter({has: staticPage.locator('dt', {hasText: /^Empty$/})});
        assert.equal(await empty.locator('.guavajam-metadata-empty').textContent(), '(empty list)');
        await group.locator('a[href="#metadata"]').focus();
        await staticPage.keyboard.press('Tab');
        assert(await cite.evaluate(n => n === document.activeElement));
        await staticPage.keyboard.press('Tab');
        assert(await staticPage.locator('.guavajam-metadata-disclosure > summary').evaluate(n => n === document.activeElement));
        const geometry = () => group.evaluate(n => {
          const r = n.getBoundingClientRect(); return [r.left, r.top + scrollY, r.width, r.height];
        });
        const before = await geometry();
        await group.locator('a[href="#metadata"]').click();
        assert.equal(new URL(staticPage.url()).hash, '#metadata');
        const after = await geometry();
        assert(after.every((value, index) => Math.abs(value - before[index]) < .01),
          name + ' native fragment cue preserves declared geometry within .01 CSS px: ' +
          JSON.stringify({before, after}));
        assert(await group.evaluate(n => n.matches(':target') &&
          getComputedStyle(n, '::before').borderInlineStartWidth !== '0px' &&
          getComputedStyle(n.previousElementSibling).backgroundColor === 'rgba(0, 0, 0, 0)'));
        assert(await group.evaluate(n => {
          const cue=getComputedStyle(n,'::before'), box=n.getBoundingClientRect();
          const font=parseFloat(getComputedStyle(document.documentElement).fontSize);
          return parseFloat(cue.width)>=box.width+font && parseFloat(cue.height)>=box.height+.6*font &&
            parseFloat(cue.insetInlineEnd)<=-.5*font && parseFloat(cue.insetBlockStart)<=-.3*font &&
            getComputedStyle(n).backgroundColor==='rgba(0, 0, 0, 0)';
        }), 'target wash leaves clear inline and block gutters around declared facts');
        await publicationMetadataDisclosure(staticPage);
        assert(await staticPage.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        await staticPage.emulateMedia({media: 'print'});
        await publicationMetadataPrint(staticPage);
        assert(await group.locator('.guavajam-metadata-passage-controls').isHidden());
        assert(await items.evaluateAll(nodes => nodes.every(n => n.getBoundingClientRect().height > 0)));
        await staticPage.emulateMedia({media: 'screen'});
      }
      await staticContext.close();
      assert.deepEqual(errors, []);
      reports.push({engine: name, passed: true, prepared_surfaces: 4, first_input_activation: true, scoped_artifacts: true,
        explicit_history: true, deep_links_and_navigation: true, real_cancel_retry_switch: true,
        metadata_highlights: true, mobile_width: true, accessibility: true, static_fallback: true});
    } finally { await browser.close(); }
  }
} finally { await new Promise(resolve => server.close(resolve)); }
await fs.writeFile(path.join(output, 'report.json'), JSON.stringify({passed: true, reports}, null, 2));
