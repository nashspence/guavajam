// Real SQLite WASM, real signed inputs, and ordinary static HTTP without COOP/COEP.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {chromium, firefox, webkit} from 'playwright';
import axe from 'axe-core';
import {facetOptions, selectFacet, clearFacet} from './picker_contract.mjs';
import {clickDisclosureArrow, keyboardControls, hoverControls, instrumentSearch, openSearchFilters, searchFeedbackGeometry, searchEvidence, recordLinkAlignment, listControlLayout, listHeadingOverflow, fixedPageHorizontalScroll, searchHighlightContrast, linkPalette, recordTitleTypography} from './interaction_contract.mjs';

const [fixturePath, output] = process.argv.slice(2);
assert(fixturePath && output, 'Use some-implementations/a-guavajam-static-website-generator/tests/run_search_browser.py');
const fixture = JSON.parse(await fs.readFile(fixturePath, 'utf8'));
await fs.mkdir(output, {recursive: true});
const root = path.resolve(fixture.root);
const requests = [];
const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost');
    assert(url.pathname.startsWith('/collection/'));
    const relative = decodeURIComponent(url.pathname.slice('/collection/'.length));
    const filename = path.resolve(root, relative.endsWith('/') || !relative ? relative + 'index.html' : relative);
    assert(filename.startsWith(root + path.sep));
    const content = await fs.readFile(filename);
    requests.push(relative);
    const types = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript',
      '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.sqlite': 'application/vnd.sqlite3', '.gz': 'application/gzip'};
    res.writeHead(200, {'Content-Type': types[path.extname(filename)] ?? 'application/octet-stream',
      'X-Content-Type-Options': 'nosniff', 'Content-Length': content.length});
    res.end(content);
  } catch { res.writeHead(404); res.end('Not found'); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = `http://127.0.0.1:${server.address().port}/collection/`;
const report = [];
const engines = {chromium, firefox, webkit};
const selected = (process.env.GUAVAJAM_BROWSER_ENGINES || 'chromium,firefox,webkit').split(',');
assert(selected.length && selected.every(name => Object.hasOwn(engines, name)), 'Unknown browser engine');
try {
  for (const name of selected) {
    const engine = engines[name];
    const executablePath = name === 'chromium' ? process.env.GUAVAJAM_CHROMIUM_EXECUTABLE : undefined;
    const browser = await engine.launch(executablePath ? {executablePath} : {});
    try {
      const context = await browser.newContext({viewport: {width: 360, height: 900}});
      const page = await context.newPage();
      await instrumentSearch(page);
      page.setDefaultTimeout(15000);
      const errors = [], external = [], loaded = [];
      page.on('pageerror', error => errors.push(error.message));
      context.on('request', request => {
        loaded.push(request.url());
        if (/^https?:/.test(request.url()) && new URL(request.url()).origin !== new URL(base).origin) external.push(request.url());
      });
      const waitTotal = async total => {
        try {
          await page.waitForFunction(total => !document.querySelector('#guavajam-search-results').hidden && !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy') &&
            document.querySelector('#guavajam-search-status').textContent === `${total} total`, total);
        } catch (error) {
          throw new Error(`${name}: expected ${total} matches; status=${await page.locator('#guavajam-search-status').textContent()}; browser errors=${errors.join('; ')}`, {cause: error});
        }
      };
      const datesContext=await browser.newContext({viewport:{width:390,height:844}});
      const datesPage=await datesContext.newPage();
      datesPage.on('pageerror',error=>errors.push(error.message));
      const dateTotal=total=>datesPage.waitForFunction(total=>!document.querySelector('#guavajam-search-results').hidden&&!document.querySelector('#guavajam-search-results').hasAttribute('aria-busy')&&document.querySelector('#guavajam-search-status').textContent===total+' total',total);
      await datesPage.goto(base);
      await datesPage.locator('#guavajam-search-toggle').click();
      await clickDisclosureArrow(datesPage);
      const from=datesPage.locator('input[name=from]'),to=datesPage.locator('input[name=to]');
      assert.equal(await from.inputValue(),'2026-11-01');
      assert.equal(await to.inputValue(),'2026-11-22');
      for (const field of [from,to]) {
        assert.equal(await field.getAttribute('min'),'2026-11-01');
        assert.equal(await field.getAttribute('max'),'2026-11-22');
      }
      await datesPage.locator('button[type=submit]').click();await dateTotal(22);
      assert(!new URL(datesPage.url()).searchParams.has('from')&&!new URL(datesPage.url()).searchParams.has('to'));
      await from.fill('2026-11-12');await from.dispatchEvent('change');await dateTotal(11);
      await to.fill('2026-11-18');await to.dispatchEvent('change');await dateTotal(7);
      await from.fill('');await from.dispatchEvent('change');await dateTotal(18);
      assert.equal(await from.inputValue(),'2026-11-01');
      await from.fill('1900-01-01');await dateTotal(18);
      assert.equal(await from.inputValue(),'2026-11-01');
      assert(await datesPage.locator('#guavajam-date-status').isVisible());
      await to.fill('2099-01-01');await dateTotal(22);
      assert.equal(await to.inputValue(),'2026-11-22');
      await datesPage.goto(base+'?q=&from=1900-01-01&to=2099-01-01');await dateTotal(22);
      assert.equal(await from.inputValue(),'2026-11-01');assert.equal(await to.inputValue(),'2026-11-22');
      await datesContext.close();
      // Touching a row facet should keep that row in place, whether the
      // source was static HTML or an earlier query. No reveal opens above it.
      {
        const options={viewport:{width:390,height:844},hasTouch:true,isMobile:name!=='firefox'};
        const touchContext=await browser.newContext(options),touch=await touchContext.newPage();
        touch.setDefaultTimeout(15000);touch.on('pageerror',error=>errors.push(error.message));
        const complete=(page,total)=>page.waitForFunction(total=>!document.querySelector('#guavajam-search-results').hidden&&!document.querySelector('#guavajam-search-results').hasAttribute('aria-busy')&&document.querySelector('#guavajam-search-status').textContent===total+' total',total);
        const facet=(page,list,title,kind='tag')=>page.locator(list+' > li').filter({has:page.locator('h3 .guavajam-link-label').filter({hasText:new RegExp('^'+title+'$')})}).locator('.guavajam-'+kind+' > button').first();
        const frame=page=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
        await touch.goto(base);
        assert(await touch.locator('#guavajam-index-search').evaluate(n=>n.hidden));
        let target=facet(touch,'#guavajam-static-list','Work 15');
        await target.scrollIntoViewIfNeeded();const originalTop=(await target.boundingBox()).y;
        await target.tap();await complete(touch,21);await frame(touch);
        target=facet(touch,'#guavajam-search-results','Work 15');
        assert(Math.abs((await target.boundingBox()).y-originalTop)<2,'A static row facet remains at its tapped vertical position');
        assert(!await touch.locator('.guavajam-search-filters').evaluate(node=>node.open));
        assert(await touch.locator('#guavajam-index-search').evaluate(n=>n.hidden),'A direct tag tap keeps Search closed');
        await target.tap();await complete(touch,22);await frame(touch);
        target=facet(touch,'#guavajam-search-results','Work 15');
        assert(Math.abs((await target.boundingBox()).y-originalTop)<2,'Removing the same filter keeps the searched row in place');
        await touch.locator('#guavajam-search-toggle').tap();
        await clickDisclosureArrow(touch, {touch: true});
        await target.scrollIntoViewIfNeeded();const openTop=(await target.boundingBox()).y;
        await target.tap();await complete(touch,21);await frame(touch);
        assert(await touch.locator('.guavajam-search-filters').evaluate(node=>node.open));
        assert(Math.abs((await facet(touch,'#guavajam-search-results','Work 15').boundingBox()).y-openTop)<2,'An already-open reveal also keeps the tapped row stable');

        await touch.locator('#guavajam-search-toggle').tap();
        await facet(touch,'#guavajam-search-results','Work 15').tap();await complete(touch,22);
        assert(await touch.locator('#guavajam-index-search').evaluate(n=>n.hidden),'Closing Search leaves row filtering available');
        await touch.goto(base+'page/2.html');
        await facet(touch,'#guavajam-static-list','Work 02','subject').tap();await complete(touch,1);
        assert(new URL(touch.url()).searchParams.get('subject'));
        assert(await touch.locator('#guavajam-index-search').evaluate(n=>n.hidden),'A direct subject tap keeps Search closed');

        // A one-result page can be shorter than the viewport. Respect its
        // physical scroll bounds rather than adding blank layout space.
        await touch.goto(base+'?q=&sort=oldest');await complete(touch,22);
        target=facet(touch,'#guavajam-search-results','Work 02','subject');
        await target.scrollIntoViewIfNeeded();const shortTop=(await target.boundingBox()).y;
        await target.tap();await complete(touch,1);await frame(touch);
        const bounded=await facet(touch,'#guavajam-search-results','Work 02','subject').evaluate((node,top)=>{
          const docTop=node.getBoundingClientRect().top+scrollY;
          const max=Math.max(0,document.documentElement.scrollHeight-innerHeight);
          return Math.abs(scrollY-Math.max(0,Math.min(max,docTop-top)))<2;
        },shortTop);
        assert(bounded,'Short results use the closest position allowed by the document scroll range');
        await touchContext.close();

        // A later scroll wins while the search database is still loading.
        // Playwright cannot send mouse wheels to mobile WebKit. Keep touch
        // taps above mobile; use a touch-capable desktop context for this wheel.
        const delayedContext=await browser.newContext({...options,isMobile:false}),delayed=await delayedContext.newPage();
        delayed.setDefaultTimeout(15000);delayed.on('pageerror',error=>errors.push(error.message));
        let release;const gate=new Promise(resolve=>{release=resolve;});
        await delayedContext.route('**/*.sqlite.gz',async route=>{await gate;await route.continue();});
        await delayed.goto(base);
        const download=delayed.waitForRequest(request=>/\.sqlite\.gz$/.test(new URL(request.url()).pathname));
        target=facet(delayed,'#guavajam-static-list','Work 15');await target.scrollIntoViewIfNeeded();
        await target.tap();await download;
        const beforeScroll=await delayed.evaluate(()=>scrollY);
        await delayed.mouse.wheel(0,240);await delayed.waitForTimeout(250);
        const moved=await delayed.evaluate(()=>scrollY);assert(moved>beforeScroll+100);
        release();await complete(delayed,21);await frame(delayed);
        assert(Math.abs(await delayed.evaluate(()=>scrollY)-moved)<2,'An asynchronous result never pulls the reader back after a later scroll');
        await delayedContext.close();
      }

      // Keyboard activation uses the same cold-start path and preserves URL
      // history without requiring the query panel to open first.
      {
        const keyboardContext=await browser.newContext(),keys=await keyboardContext.newPage(),downloads=[];
        keys.on('pageerror',error=>errors.push(error.message));
        keys.on('request',request=>downloads.push(request.url()));
        await keys.goto(base);
        const first=keys.locator('#guavajam-static-list .guavajam-tag button').first();await first.waitFor();
        assert(!downloads.some(url=>/(?:\.wasm|sqlite3\.mjs|search-worker\.js)(?:\?|$)/.test(url)));
        const value=await first.getAttribute('data-value');await first.focus();await keys.keyboard.press('Enter');
        await keys.waitForFunction(()=>!document.querySelector('#guavajam-search-results').hidden&&!document.querySelector('#guavajam-search-results').hasAttribute('aria-busy'));
        assert.equal(new URL(keys.url()).searchParams.get('keyword'),value);
        assert(await keys.locator('#guavajam-index-search').evaluate(n=>n.hidden));
        assert.notEqual(await keys.locator(':focus').evaluate(n=>n.tagName),'BODY');
        await keys.goBack();await keys.locator('#guavajam-static-list').waitFor({state:'visible'});
        assert(!new URL(keys.url()).searchParams.has('keyword'));
        assert(await keys.locator('#guavajam-static-list .guavajam-tag button').count()>0);
        await keys.goForward();await keys.waitForFunction(()=>!document.querySelector('#guavajam-search-results').hidden&&!document.querySelector('#guavajam-search-results').hasAttribute('aria-busy'));
        assert.equal(new URL(keys.url()).searchParams.get('keyword'),value);
        await keyboardContext.close();
      }

      // All four directories use the same closed search panel. Inspect
      // its heading toggle at phone widths without activating SQLite, plus
      // form typography for the controls available once it opens.
      const parityContext = await browser.newContext();
      const parityPage = await parityContext.newPage();
      const parityDownloads = [];
      parityContext.on('request', request => {
        if (/(?:\.wasm|sqlite3\.mjs|search-worker\.js)(?:\?|$)/.test(request.url()))
          parityDownloads.push(request.url());
      });
      await parityPage.goto(base + 'sources/work-02/index.html');
      const latest = new URL(await parityPage.locator('#guavajam-static-section .guavajam-editions h3 a').first().getAttribute('href'), parityPage.url()).href;
      const surfaces = [base + 'sources/work-02/index.html',
        latest.replace('index.html', 'documents.html'), latest.replace('index.html', 'search.html')];
      const controls = async () => {
        await parityPage.evaluate(async () => {
          await document.fonts.ready;
          await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        });
        return parityPage.evaluate(() => {
          const section = document.querySelector('.guavajam-list-header').getBoundingClientRect();
          const toggle = document.querySelector('#guavajam-search-toggle').getBoundingClientRect();
          const crumb = document.querySelector('.guavajam-navigation').getBoundingClientRect();
          const geometry = {sectionWidth: section.width, toggleHeight: toggle.height,
            toggleOffset: toggle.top - section.top, headingGap: section.top - crumb.bottom};
          const style = getComputedStyle(document.querySelector('#guavajam-search-toggle'));
          const typography = Object.fromEntries(['fontSize', 'fontFamily', 'fontWeight', 'lineHeight'].map(property => [property, style[property]]));
          return {geometry, typography, collapsed: document.querySelector('#guavajam-index-search').hidden};
        });
      };
      for (const width of [320, 390, 500, 760]) {
        await parityPage.setViewportSize({width, height: 900});
        await parityPage.goto(base);
        const reference = await controls();
        assert.equal(reference.collapsed, true);
        for (const url of surfaces) {
          await parityPage.goto(url);
          const actual = await controls();
          assert.deepEqual(actual.typography, reference.typography, `${name}: ${width}px control text at ${url}`);
          for (const [property, expected] of Object.entries(reference.geometry)) {
            assert(Math.abs(actual.geometry[property] - expected) < .5,
              `${name}: ${width}px ${property} at ${url}: ${actual.geometry[property]} versus ${expected}`);
          }
          assert.equal(await parityPage.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), false);
        }
      }
      assert.deepEqual(parityDownloads, [], 'layout parity must not activate SQLite');
      // Preserve the established Works row contract across every static and
      // enhanced directory, including deliberately long content at phone widths.
      const rowStyle = async row => row.evaluate(node => {
        const box = node.getBoundingClientRect(), article = node.querySelector('article').getBoundingClientRect();
        const title = node.querySelector('h3'), metaNode = node.querySelector('.guavajam-byline, .guavajam-meta');
        const heading = getComputedStyle(title), text = getComputedStyle(title.querySelector('a')), meta = metaNode ? getComputedStyle(metaNode) : null;
        const border = parseFloat(getComputedStyle(node).borderBottomWidth);
        return {meta: meta ? {...Object.fromEntries(['fontSize','fontFamily','lineHeight','color','whiteSpace','overflowX'].map(k => [k, meta[k]])),
            gap: metaNode.getBoundingClientRect().top-title.getBoundingClientRect().bottom} : null,
          row: {paddingTop: article.top-box.top, paddingBottom: box.bottom-article.bottom-border, borderBottomWidth:border},
          title: {...Object.fromEntries(['fontFamily','fontSize','fontWeight','lineHeight'].map(k => [k, text[k]])),
            whiteSpace:heading.whiteSpace, overflowX:heading.overflowX}};
      });
      const assertRowStyle = (actual, expected, message) => {
        // Engines preserve fractional layout positions with different floating
        // precision. Numeric geometry must agree within half a CSS pixel;
        // typography and overflow contracts still match exactly.
        for (const [group, values] of Object.entries(expected)) for (const [property, value] of Object.entries(values)) {
          if (actual[group] === null) continue; // Documents and Passages intentionally omit redundant metadata rows.
          if (typeof value === 'number') assert(Math.abs(actual[group][property]-value)<.5,
            `${message}: ${group}.${property}: ${actual[group][property]} versus ${value}`);
          else assert.equal(actual[group][property],value,`${message}: ${group}.${property}`);
        }
      };
      const contain = async () => {
        const rows = parityPage.locator('.guavajam-record-list:visible');
        assert(await rows.count() > 0);
        const heading = rows.first().locator('h3').first();
        await heading.locator('.guavajam-link-label').first().evaluate(a => { a.textContent = 'Extremelylongunbrokentitle'.repeat(35); });
        const source = rows.first().locator('.guavajam-byline, .guavajam-meta').first();
        if (await source.count()) await source.evaluate(n => {
          n.append(document.createTextNode(' Verylongsourcepath'.repeat(60)));
        });
        for (const width of [320,390,760]) {
          await parityPage.setViewportSize({width, height:900});
          for (const scale of ['', '34px']) {
            await parityPage.evaluate(font => { document.documentElement.style.fontSize = font; }, scale);
            const bad = await parityPage.evaluate(() => {
              const main = document.querySelector('main').getBoundingClientRect();
              return [...document.querySelectorAll('.guavajam-record-list, .guavajam-record-list > li, .guavajam-record-list > li > article, .guavajam-record-list h3, .guavajam-record-list .guavajam-scrollline')]
                .filter(n => n.getClientRects().length).filter(n => {
                  const b = n.getBoundingClientRect(); return b.left < main.left - (n.matches("h3, .guavajam-scrollline") ? 7 : 1) || b.right > main.right + (n.matches("h3, .guavajam-scrollline") ? 7 : 1);
                }).map(n => n.className || n.tagName);
            });
            assert.deepEqual(bad, [], `${name}: contained record boxes at ${width}px/${scale}`);
            assert(await parityPage.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
          }
        }
        await parityPage.evaluate(() => { document.documentElement.style.fontSize = ''; });
        await parityPage.setViewportSize({width:390,height:900});
        const titleLink = heading;
        await titleLink.focus();
        assert(await titleLink.evaluate(n => n.scrollWidth <= n.clientWidth + 1 &&
          getComputedStyle(n).overflowX==='visible' &&
          n.getBoundingClientRect().height > 2*parseFloat(getComputedStyle(n).lineHeight)),
          'long titles reflow without a hidden desktop scroll lane');
        await keyboardControls(parityPage);
        await parityPage.emulateMedia({media:'print'});
        assert.equal(await heading.evaluate(n => getComputedStyle(n).whiteSpace), 'normal');
        assert(await parityPage.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
        await parityPage.emulateMedia({media:'screen'});
      };
      await parityPage.setViewportSize({width:390,height:900});
      await parityPage.goto(base);
      const referenceRow = await rowStyle(parityPage.locator('#guavajam-static-list > li').first());
      const referenceLast = await rowStyle(parityPage.locator('#guavajam-static-list > li').last());
      const expectedRow = async row => await row.evaluate(n => n.matches(':last-child')) ?
        {...referenceRow, row: {...referenceRow.row, paddingBottom:referenceLast.row.paddingBottom, borderBottomWidth:referenceLast.row.borderBottomWidth}} : referenceRow;
      for (const url of [base, ...surfaces]) {
        await parityPage.goto(url);
        const dedicated=new URL(url).pathname.endsWith('/search.html');
        const staticRow = parityPage.locator('.guavajam-record-list:visible > li').first();
        if(!dedicated) {
        assertRowStyle(await rowStyle(staticRow), await expectedRow(staticRow), `${name}: static Works row parity at ${url}`);
        await listHeadingOverflow(parityPage);
        await contain();
        }
        if(await parityPage.locator('#guavajam-index-search').evaluate(n=>n.hidden))await parityPage.locator('#guavajam-search-toggle').click();
        await parityPage.locator('#guavajam-search button[type=submit]').click();
        await parityPage.waitForFunction(() => !document.querySelector('#guavajam-search-results').hidden &&
          !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy'));
        assertRowStyle(await rowStyle(parityPage.locator('#guavajam-search-results > li').first()), await expectedRow(parityPage.locator('#guavajam-search-results > li').first()),
          `${name}: SQLite Works row parity at ${url}`);
        for (const width of [320,390,760,1280]) {
          await parityPage.setViewportSize({width, height:900});
          await listControlLayout(parityPage);
          if (width===390) await listHeadingOverflow(parityPage);
        }
        await parityPage.setViewportSize({width:390,height:900});
        await contain();
      }
      await parityContext.close();
      if (name === 'webkit') {
        const phone = await browser.newContext({viewport: {width: 390, height: 844},
          isMobile: true, hasTouch: true, deviceScaleFactor: 3});
        const mobile = await phone.newPage();
        for (const url of [base, ...surfaces]) {
          await mobile.goto(url);
          await recordTitleTypography(mobile, {stress: true});
          if(await mobile.locator('#guavajam-index-search').evaluate(n=>n.hidden))await mobile.locator('#guavajam-search-toggle').tap();
          await mobile.locator('#guavajam-search button[type=submit]').tap();
          await mobile.waitForFunction(() => !document.querySelector('#guavajam-search-results').hidden &&
            !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy'));
          await recordTitleTypography(mobile, {stress: true});
          const compact=await mobile.evaluate(()=>matchMedia('(any-pointer: coarse) and (any-hover: none) and (not (any-pointer: fine)) and (width > 320px)').matches);
          assert(await mobile.locator('#guavajam-search-results h3').evaluateAll((nodes, compact) =>
            nodes.every(n=>getComputedStyle(n).overflowX===(compact?'auto':'visible') &&
              getComputedStyle(n).whiteSpace===(compact?'nowrap':'normal')),compact));
          await listHeadingOverflow(mobile);
          await fixedPageHorizontalScroll(mobile, {touch: true});
        }
        await phone.close();
      }
      const query = async (term, total) => {
        await page.locator('input[name=q]').fill(term);
        await page.locator('#guavajam-search button[type=submit]').click();
        if (total === undefined) await page.waitForFunction(() =>
          !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy'));
        else await waitTotal(total);
        if (/[\p{L}\p{N}]/u.test(term)) await searchEvidence(page);
        await recordLinkAlignment(page);
      };
      await page.goto(base);
      await fixedPageHorizontalScroll(page);
      await recordLinkAlignment(page);
      assert.equal(await page.locator('#guavajam-static-list > li').count(), 20);
      assert.equal(await page.locator('#guavajam-static-list').isVisible(), true);
      assert.equal(await page.locator('#guavajam-search-status').textContent(), `${fixture.works} total`);
      assert.equal(await page.locator('#guavajam-works-heading').textContent(), 'Works');
      assert.equal(await page.locator('#guavajam-search-spinner').isVisible(), false);
      assert.equal(await page.locator('#guavajam-static-list .guavajam-facet').count() > 0, true);
      assert(await page.locator('#guavajam-static-list button.guavajam-facet-type').count()>0,
        'row filters are available without loading SQLite or opening Search');
      assert.equal(await page.locator('#guavajam-static-list').evaluate(node =>
        node.textContent.includes('Committed by')), false);
      assert.equal(loaded.some(url => /(?:\.wasm|sqlite3\.mjs|search-worker\.js)(?:\?|$)/.test(url)), false,
        'the collection does not initialize SQLite before a deliberate search');
      // Page two has real static links and can activate the same SQLite
      // worker, including relative URLs rooted one directory higher.
      await page.locator('.guavajam-static-pages a[rel=next]').click();
      assert(page.url().endsWith('/page/2.html'));
      assert.equal(await page.locator('#guavajam-static-list > li').count(), fixture.works - 20);
      assert.equal(await page.locator('form#guavajam-search').getAttribute('data-root'), '../');
      assert.equal(loaded.some(url => /(?:\.wasm|sqlite3\.mjs|search-worker\.js)(?:\?|$)/.test(url)), false);
      await page.locator('#guavajam-search-toggle').click();
        await page.locator('#guavajam-search button[type=submit]').click();
      await waitTotal(fixture.works);
      assert.equal(await page.locator('#guavajam-search-spinner').isVisible(), false);
      assert.equal(await page.locator('#guavajam-works-heading').textContent(), 'Works');
      assert.equal(await page.locator('#guavajam-search-results .guavajam-facet').count() > 0, true);
      const pagedResult = await page.locator('#guavajam-search-results h3 a').first().getAttribute('href');
      assert(pagedResult.startsWith('../sources/'));
      await query('Bibliographyselector', 1);
      const pagedHit = await page.locator('.guavajam-excerpt-label a').getAttribute('href');
      assert(pagedHit.startsWith('../sources/'));
      assert((await page.request.get(new URL(pagedHit, page.url()).href)).ok());
      await page.goto(base);
      await page.locator('#guavajam-search-toggle').focus();
      await page.locator('#guavajam-search-toggle').press('Enter');
      await page.locator('#guavajam-search button[type=submit]').focus();
      await page.locator('#guavajam-search button[type=submit]').press('Enter');
      await waitTotal(fixture.works);
      assert.equal(await page.locator('#guavajam-search button[type=submit]').evaluate(node => node === document.activeElement), true,
        'the explicit Search button retains keyboard focus after loading');
      assert.equal(await page.evaluate(() => crossOriginIsolated), false);
      assert.equal(await page.locator('#guavajam-static-list').isVisible(), false);
      assert.equal(await page.locator('#guavajam-search-results > li').count(), 20);
      assert.equal(await page.locator('#guavajam-search-results h3 .guavajam-link-label').first().textContent(), 'Work 22');
      await page.locator('#guavajam-search-next').focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => document.querySelector('#guavajam-search-page').textContent === 'Page 2 of 2');
      assert.equal(await page.locator('#guavajam-search-results > li').count(), 2);
      assert.equal(await page.locator('#guavajam-search-next').isDisabled(), true);
      assert.equal(await page.locator(':focus').getAttribute('id'), 'guavajam-search-results',
        'paging hands keyboard focus to the new results before disabling the last-page control');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator('#guavajam-search-results h3').first().evaluate(n=>n===document.activeElement),true);
      await page.keyboard.press('Tab');
      assert.equal(await page.locator('#guavajam-search-results h3 a').first().evaluate(n => n === document.activeElement), true,
        'Tab continues into the new page of results');
      await openSearchFilters(page);
      await page.locator('select[name=sort]').focus();
      await page.locator('select[name=sort]').selectOption('title');
      await page.waitForFunction(() => document.querySelector('#guavajam-search-results h3 .guavajam-link-label').textContent === 'Work 01');
      assert.equal(await page.locator('select[name=sort]').evaluate(n => n === document.activeElement), true,
        'changing a filter keeps focus on that filter');
      assert.equal(await page.locator('#guavajam-search-page').textContent(), 'Page 1 of 2');
      for (const term of ['Palaeoriver','Glaciolacustrine','Freeprosebodyevidence','Old geography','Historical observation'])
        await query(term, 0);
      await query('Bibliographyselector', 1);
      assert.equal(await page.locator('.guavajam-excerpt-label .guavajam-link-label').textContent(), 'Description match');
      assert.equal(await page.locator('.guavajam-passage-excerpt mark').textContent(), 'Bibliographyselector');
      await fixedPageHorizontalScroll(page); await searchHighlightContrast(page); await linkPalette(page);
      const bibliographyTarget = await page.locator('.guavajam-excerpt-label a').getAttribute('href');
      assert(bibliographyTarget.startsWith('sources/work-02/editions/'));
      assert(bibliographyTarget.endsWith('/read/index.html'));
      assert((await page.request.get(new URL(bibliographyTarget,page.url()).href)).ok());
      const destination = await context.newPage();
      await destination.goto(new URL(bibliographyTarget,page.url()).href);
      assert((await destination.locator('.guavajam-reader-metadata').textContent()).includes('Bibliographyselector'));
      assert.equal(new URL(destination.url()).hash,'');
      await destination.close();
      await query('cafe collection', 1); // eligible latest bibliography fields combine in one work record
      assert.equal(await page.locator('#guavajam-search-results .guavajam-tag mark').textContent(), 'Café');
      // Only the latest bibliographic title supplies this title hit.
      await query('Work 01');
      const titleHit = page.locator('#guavajam-search-results > li').filter({
        has: page.getByRole('link', {name: 'Work 01', exact: true})});
      assert.equal(await titleHit.count(), 1);
      assert.equal((await titleHit.locator('h3 mark').allTextContents()).join(' '), 'Work 01');
      assert.equal(await titleHit.locator('h3 .guavajam-link-label').textContent(), 'Work 01');
      await query("zznonexistent' OR 1=1 --", 0); // never SQL or an FTS expression
      await query('!!!', fixture.works);
      await query('', fixture.works);
      if (!await page.locator('.guavajam-search-filters').evaluate(node => node.open))
        await clickDisclosureArrow(page);
      const options = await facetOptions(page,'subject');
      assert(options.filter(item => item.label.includes('Java · ')).length >= 2,
        'same-name subjects keep their distinct authority metadata');
      assert.equal(options.length, 2);
      assert.equal(new Set(options.map(o => o.key)).size, 2);
      assert(options.every(o => o.label.includes('Java')));
      for (const option of options) {
        await selectFacet(page,'subject',option.label);
        await waitTotal(1);
        assert(['Work 01', 'Work 02'].includes(await page.locator('#guavajam-search-results h3 .guavajam-link-label').textContent()));
      }
      await clearFacet(page,'subject');
      await selectFacet(page,'keyword','Café studies');
      await waitTotal(1);
      assert.equal(await page.locator('#guavajam-search-results h3 .guavajam-link-label').textContent(), 'Work 01');
      assert.equal(await page.locator('select[name=keyword] option').filter({hasText: 'Retired topic'}).count(), 0);
      await clearFacet(page,'keyword');
      await waitTotal(fixture.works);
      await page.locator('select[name=sort]').selectOption('recent');
      await page.waitForFunction(() => !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy') &&
        document.querySelector('#guavajam-search-results h3 .guavajam-link-label').textContent === 'Work 22');
      // Facet controls are native buttons only once SQLite is enabled.
      const fieldTag = page.locator('#guavajam-search-results .guavajam-tag > button.guavajam-facet-type').first();
      assert.equal(await fieldTag.getAttribute('data-value'), 'Field observations');
      await fieldTag.focus(); await page.keyboard.press('Enter');
      await waitTotal(fixture.works - 1);
      assert.equal(await page.locator('select[name=keyword]').inputValue(), 'Field observations');
      assert.equal(await page.locator('#guavajam-search-results > li').count(), 20);
      assert.equal(await page.locator(':focus').getAttribute('id'), 'guavajam-search-results',
        'replacing an activated facet never drops focus to the document body');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator('#guavajam-search-results h3').first().evaluate(n=>n===document.activeElement),true);
      await page.keyboard.press('Tab');
      assert.equal(await page.locator('#guavajam-search-results h3 a').first().evaluate(n => n === document.activeElement), true);
      await page.locator('#guavajam-search-results .guavajam-tag > button.guavajam-facet-type').first().click();
      await waitTotal(fixture.works);
      assert.equal(await page.locator('select[name=keyword]').inputValue(), '');
      // A distinct subject authority filters by its exact SHA-derived key.
      await page.locator('#guavajam-search-next').click();
      await page.waitForFunction(() => document.querySelector('#guavajam-search-page').textContent === 'Page 2 of 2');
      const subjectButton = page.locator('#guavajam-search-results .guavajam-subject > button.guavajam-facet-type').first();
      const subjectKey = await subjectButton.getAttribute('data-value');
      await subjectButton.click();
      await waitTotal(1);
      assert.equal(await page.locator('select[name=subject]').inputValue(), subjectKey);
      assert.equal(await page.locator('#guavajam-search-results > li').count(), 1);
      const firstFacet = page.locator('#guavajam-search-results .guavajam-facets').first().locator(':scope > .guavajam-facet').first();
      assert.equal(await firstFacet.getAttribute('data-facet'), 'subject', 'A selected subject moves before the unselected tags');
      assert.equal(await firstFacet.locator('button').getAttribute('aria-pressed'), 'true');
      assert(await page.locator('#guavajam-static-list .guavajam-subject button[aria-pressed="true"]').evaluateAll(nodes => nodes.every(node => node.closest('.guavajam-facet') === node.closest('.guavajam-facets').firstElementChild)),
        'Promoted static facets use the same selected-first order');
      await clearFacet(page,'subject');
      await waitTotal(fixture.works);
      // A permitted authority URI can be a long unbroken select option label.
      await page.locator('select[name=subject]').evaluate(select => {
        const option = document.createElement('option');
        option.id = 'layout-stress-subject';
        option.textContent = option.dataset.label = 'Subject — https://example.org/' + 'a'.repeat(200);
        option.value = 'layout-stress';
        select.append(option);
        select.value = option.value;
        select.form.dispatchEvent(new Event('guavajam-facets-change'));
      });
      // Stress long titles, bylines and facets; desktop rows reflow without
      // acquiring horizontal page overflow.
      await page.locator('#guavajam-search-results h3 .guavajam-link-label').first().evaluate(a => {
        a.textContent = 'Very long work title '.repeat(35);
      });
      await page.locator('#guavajam-search-results .guavajam-byline').first().evaluate(p => {
        p.append(document.createTextNode('An exceptionally long bibliographic byline '.repeat(25)));
      });
      for (const width of [320, 390, 1280]) {
        await page.setViewportSize({width, height: 900});
        const layout = await page.evaluate(() => {
          const title = document.querySelector('#guavajam-search-results h3');
          const byline = document.querySelector('#guavajam-search-results .guavajam-byline');
          const facets = document.querySelector('#guavajam-search-results .guavajam-facets');
          return {overflow: document.documentElement.scrollWidth > innerWidth + 1,
            titleScrollable: title.scrollWidth > title.clientWidth,
            bylineScrollable: byline.scrollWidth > byline.clientWidth,
            titleWrap: getComputedStyle(title).whiteSpace,
            bylineWrap: getComputedStyle(byline).whiteSpace,
            facetWrap: getComputedStyle(facets).whiteSpace};
        });
        assert.equal(layout.overflow, false, `${name}: ${width}px whole-page overflow`);
        assert.equal(layout.titleScrollable, false);
        assert.equal(layout.bylineScrollable, false);
        assert.deepEqual([layout.titleWrap, layout.bylineWrap, layout.facetWrap], ['normal', 'normal', 'normal']);
      }
      // Printed collection rows expose all metadata rather than clipping a
      // screen-only scroller or letting a nonshrinking flex item escape paper.
      const longPrintedFacet=page.locator('#guavajam-search-results .guavajam-facet-value').first();
      await longPrintedFacet.evaluate(node => node.append(document.createTextNode(' A long subject label '.repeat(25))));
      await page.emulateMedia({media: 'print'});
      const printed = await page.evaluate(() => ({
        overflow: document.documentElement.scrollWidth > innerWidth + 1,
        rows: [...document.querySelectorAll('#guavajam-search-results h3, #guavajam-search-results .guavajam-scrollline')]
          .map(node => ({wrap: getComputedStyle(node).whiteSpace, overflow: getComputedStyle(node).overflowX}))
      }));
      assert.equal(printed.overflow, false, `${name}: printed collection metadata leaves the page`);
      assert(printed.rows.every(row => row.wrap === 'normal' && row.overflow === 'visible'));
      await page.emulateMedia({media: 'screen'});
      await longPrintedFacet.evaluate(node => node.lastChild.remove());
      await page.locator('#layout-stress-subject').evaluate(option => option.remove());
      await keyboardControls(page);
      await hoverControls(page);
      await page.evaluate(axe.source);
      const audit = await page.evaluate(() => axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}}));
      assert.deepEqual(audit.violations.map(v => ({id: v.id, targets: v.nodes.map(n => n.target)})), [], `${name}: search accessibility`);
      assert.deepEqual(errors, [], `${name}: browser errors`);
      assert.deepEqual(external, [], `${name}: unexpected external requests`);
      for (const width of [390, 1100]) {
        await page.setViewportSize({width, height: 900});
        await page.screenshot({path: path.join(output, `${name}-search-${width}.png`), fullPage: true});
      }
      await context.close();

      const delayed = await browser.newContext();
      // Delay genuine SQLite replies at the worker boundary. This lets the
      // reader move focus while a request is in flight, without fake results.
      await delayed.addInitScript(() => {
        const NativeWorker = window.Worker;
        window.guavajamSearchTest = {hold: false, replies: [], requests: 0};
        window.Worker = class extends NativeWorker {
          postMessage(...args) {
            if (args[0]?.action === 'search') window.guavajamSearchTest.requests++;
            return super.postMessage(...args);
          }
          set onmessage(listener) {
            super.onmessage = event => {
              const deliver = () => listener.call(this, event);
              if (window.guavajamSearchTest.hold && event.data.rows) window.guavajamSearchTest.replies.push(deliver);
              else deliver();
            };
          }
        };
      });
      let releaseDatabase, signalDownload;
      const gate = new Promise(resolve => { releaseDatabase = resolve; });
      const signalled = new Promise(resolve => { signalDownload = resolve; });
      await delayed.route(/\/index\.[a-f0-9]{64}\.sqlite\.gz$/, async route => {
        signalDownload();
        await gate;
        await route.continue();
      });
      const waiting = await delayed.newPage();
      try {
        await waiting.goto(base);
        const beforeDownload = await searchFeedbackGeometry(waiting, true);
        await waiting.locator('#guavajam-search-toggle').click();
        await waiting.locator('#guavajam-search button[type=submit]').click();
        await Promise.race([signalled, new Promise((_, reject) =>
          setTimeout(() => reject(new Error('Expected a deferred SQLite download')), 15000))]);
        assert.equal(await waiting.locator('#guavajam-search-spinner').isVisible(), true);
        assert.deepEqual(await searchFeedbackGeometry(waiting, true), beforeDownload,
          'the download spinner occupies the reserved heading slot');
        assert.equal(await waiting.locator('#guavajam-search-status').textContent(), `${fixture.works} total`);
        assert.equal(await waiting.locator('#guavajam-search-progress-status').textContent(), 'Loading local search…');
        await waiting.locator('#guavajam-static-list h3 a').first().focus();
      } finally {
        releaseDatabase();
      }
      await waiting.waitForFunction(total => !document.querySelector('#guavajam-search-results').hidden && !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy') && document.querySelector('#guavajam-search-status').textContent ===
        `${total} total`, fixture.works);
      assert.equal(await waiting.locator('#guavajam-search-spinner').isVisible(), false);
      assert.equal(await waiting.locator(':focus').getAttribute('id'), 'guavajam-search-results',
        'hiding the static list hands its focused link to the new results after the search controls');
      await waiting.evaluate(() => { window.guavajamSearchTest.hold = true; });
      await waiting.locator('#guavajam-search-next').focus();
      const beforeQuery = await searchFeedbackGeometry(waiting);
      const beforeRows = await waiting.locator('#guavajam-search-results').innerHTML();
      await waiting.keyboard.press('Enter');
      await waiting.waitForFunction(() => window.guavajamSearchTest.replies.length === 1);
      assert.equal(await waiting.locator(':focus').getAttribute('id'), 'guavajam-search-next',
        'a pending page change keeps its initiating button focused');
      assert.equal(await waiting.locator('#guavajam-search-next').getAttribute('aria-disabled'), 'true');
      assert.equal(await waiting.locator('#guavajam-search-spinner').isVisible(), true);
      assert.deepEqual(await searchFeedbackGeometry(waiting), beforeQuery,
        'query progress occupies the same reserved heading slot');
      assert.equal(await waiting.locator('#guavajam-search-results').innerHTML(), beforeRows,
        'pending work retains the visible result rows');
      const pendingRequests = await waiting.evaluate(() => window.guavajamSearchTest.requests);
      await waiting.keyboard.press('Enter');
      assert.equal(await waiting.evaluate(() => window.guavajamSearchTest.requests), pendingRequests,
        'a busy pager cannot submit another page change');
      await waiting.locator('#guavajam-search-toggle').focus();
      await waiting.keyboard.press('Tab');
      assert.equal(await waiting.locator('#guavajam-search-cancel').evaluate(n => n === document.activeElement), true,
        'the visible heading cancel control remains keyboard accessible while busy');
      await waiting.keyboard.press('Tab');
      assert.equal(await waiting.locator('.guavajam-list-count').evaluate(n => n === document.activeElement), true,
        'the count is keyboard-pannable without moving the busy controls');
      await waiting.keyboard.press('Tab');
      assert.equal(await waiting.locator('.guavajam-feed-link').evaluate(n => n === document.activeElement), true,
        'the collection feed remains keyboard accessible between its count and search fields');
      await waiting.keyboard.press('Tab');
      assert.equal(await waiting.locator('input[name=q]').evaluate(n => n === document.activeElement), true);
      await waiting.evaluate(() => {
        window.guavajamSearchTest.focus = document.activeElement;
        window.guavajamSearchTest.hold = false;
        window.guavajamSearchTest.replies.shift()();
      });
      await waiting.waitForFunction(() => document.querySelector('#guavajam-search-page').textContent === 'Page 2 of 2');
      assert.equal(await waiting.evaluate(() => document.activeElement === window.guavajamSearchTest.focus), true,
        'a delayed reply never steals focus after the reader tabs back into the query');
      await waiting.locator('input[name=q]').fill('Bibliographyselector');
      await waiting.waitForFunction(() => document.querySelector('#guavajam-search-status').textContent === '1 total');
      assert.equal(await waiting.locator('input[name=q]').evaluate(n => n === document.activeElement), true,
        'live search does not move focus while the reader is typing');
      await delayed.close();

      const disabled = await browser.newContext({javaScriptEnabled: false, viewport:{width:390,height:844}});
      const plain = await disabled.newPage();
      await plain.goto(base);
      await listHeadingOverflow(plain);
      assert.equal(await plain.locator('#guavajam-static-list > li').count(), 20);
      assert.equal(await plain.locator('#guavajam-static-list button.guavajam-facet-type').count(), 0);
      assert.equal(await plain.locator('#guavajam-static-list .guavajam-scrollline').count() > 0, true);
      await plain.locator('.guavajam-static-pages a[rel=next]').click();
      assert(plain.url().endsWith('/page/2.html'));
      assert.equal(await plain.locator('#guavajam-static-list > li').count(), fixture.works - 20);
      await plain.locator('.guavajam-static-pages a[rel=prev]').click();
      assert(plain.url().endsWith('/index.html'));
      assert.equal(await plain.locator('#guavajam-static-list > li').count(), 20);
      assert.equal(await plain.locator('#guavajam-static-list').isVisible(), true);
      await plain.locator('#guavajam-static-list h3 a').first().click();
      assert(plain.url().startsWith(base + 'sources/'));
      assert.equal(await plain.locator('h1').count(), 1);
      assert.equal(await plain.locator('article > .guavajam-reader-metadata').count(), 1);
      assert.equal(await plain.locator('.guavajam-reader-metadata h1').count(), 1);
      assert.equal(await plain.locator('article > .guavajam-citation').count(), 0);
      assert.equal(await plain.locator('.guavajam-reader-metadata a[href="../CITATION.json"][download]').count(), 1);
      await disabled.close();

      for (const broken of ['sqlite3.wasm', 'database', 'decompression']) {
        const failure = await browser.newContext();
        if (broken === 'decompression') {
          await failure.route('**/search-download.js', async route => {
            const response = await route.fetch();
            await route.fulfill({response, body: 'globalThis.DecompressionStream = undefined;\n' + await response.text()});
          });
        } else {
          await failure.route(broken === 'database' ? /\/index\.[a-f0-9]{64}\.sqlite\.gz$/ : '**/' + broken,
            route => route.abort());
        }
        const fallback = await failure.newPage();
        await fallback.goto(base);
        await fallback.locator('#guavajam-static-list .guavajam-tag button').first().click();
        await fallback.waitForFunction(() => document.querySelector('#guavajam-search-message').textContent.includes('incomplete'));
        assert.equal(await fallback.locator('#guavajam-static-list').isVisible(), true);
        assert.equal(await fallback.locator('#guavajam-static-list > li').count(), 20);
        assert(await fallback.getByRole('button',{name:'Retry search',exact:true}).isVisible(),'A failed direct filter reveals recovery controls');
        assert(await fallback.locator('#guavajam-static-list .guavajam-tag button').count()>0);
        await fallback.locator('#guavajam-search-toggle').click();
        assert(await fallback.locator('#guavajam-static-list .guavajam-tag button').count()>0,'Labels remain available after closing failed search');
        await failure.close();
      }
      // An open page may outlive an atomic deployment which removes its old
      // hashed artifact. Retrying that URL cannot help; reload gets fresh HTML.
      const recovery = await browser.newContext();
      const stale = await recovery.newPage();
      await stale.goto(base);
      const currentDatabase = await stale.locator('#guavajam-search').getAttribute('data-database');
      await stale.locator('#guavajam-search').evaluate(form => {
        form.dataset.database = './index.' + '0'.repeat(64) + '.sqlite.gz';
      });
      await stale.locator('#guavajam-search-toggle').click();
        await stale.locator('#guavajam-search button[type=submit]').click();
      await stale.waitForFunction(() => document.querySelector('#guavajam-search-message').textContent.includes('incomplete'));
      assert.equal(await stale.locator('#guavajam-static-list').isVisible(), true);
      await Promise.all([stale.waitForNavigation(), stale.locator('#guavajam-search-reload').click()]);
      assert.equal(await stale.locator('#guavajam-search').getAttribute('data-database'), currentDatabase);
      if (!await stale.locator('#guavajam-index-search').evaluate(n => !n.hidden))
        await stale.locator('#guavajam-search-toggle').click();
        await stale.locator('#guavajam-search button[type=submit]').click();
      await stale.waitForFunction(total => !document.querySelector('#guavajam-search-results').hidden && !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy') && document.querySelector('#guavajam-search-status').textContent === `${total} total`, fixture.works);
      assert.equal(await stale.locator('#guavajam-search-reload').isVisible(), false);
      await recovery.close();
      report.push({engine: name, version: browser.version(), executablePath: executablePath ?? 'Playwright pinned',
        works: fixture.works, pagination: true, bodyAndHistoryExcluded: true,
        bibliographyRouting: true, metadataSearch: true, facets: true, deferredRuntime: true,
        staticFallback: true, stalePageRecovery: true, accessibility: true});
      console.log(`${name}: aggregate SQLite WASM search, routing, facets, pagination and fallbacks passed`);
    } finally { await browser.close(); }
  }
} finally { await new Promise(resolve => server.close(resolve)); }
assert(requests.includes('sqlite3.wasm'));
assert(requests.some(request => /^index\.[a-f0-9]{64}\.sqlite\.gz$/.test(request)));
assert(!requests.includes('index.sqlite'), 'the canonical raw artifact is not downloaded by enhanced search');
assert(!requests.some(request => request.includes('opfs')));
await fs.writeFile(path.join(output, 'search-browser-report.json'), JSON.stringify({checks: report}, null, 2) + '\n');
