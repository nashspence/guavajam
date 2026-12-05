// Script-free edition citation and reading journeys in all three pinned engines.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {chromium, firefox, webkit} from 'playwright';
import axe from 'axe-core';
import {keyboardControls, hoverControls, sqliteDownload, iconTextAlignment, publicationMetadataDisclosure, publicationMetadataPrint, skipLinkBypass} from './interaction_contract.mjs';

const [fixturePath, output] = process.argv.slice(2);
assert(fixturePath && output, 'Use tests/run_catalog_browser.py or make test-browser');
const fixture = JSON.parse(await fs.readFile(fixturePath, 'utf8'));
await fs.mkdir(output, {recursive: true});
const root = path.resolve(fixture.root);
const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost');
    assert(url.pathname.startsWith('/collection/'));
    const relative = decodeURIComponent(url.pathname.slice('/collection/'.length));
    const filename = path.resolve(root, relative.endsWith('/') || !relative ? relative + 'index.html' : relative);
    assert(filename.startsWith(root + path.sep));
    const content = await fs.readFile(filename);
    const types = {'.html': 'text/html; charset=utf-8', '.json': 'application/json',
      '.gfm': 'text/plain; charset=utf-8', '.xml': 'application/xml', '.sqlite': 'application/vnd.sqlite3'};
    res.writeHead(200, {'Content-Type': types[path.extname(filename)] ?? 'application/octet-stream',
      'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-cache', 'Content-Length': content.length});
    res.end(content);
  } catch { res.writeHead(404); res.end('Not found'); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = `http://127.0.0.1:${server.address().port}/collection/`;
const revision = fixture.revisions[1];
const edition = `editions/${revision}/`;
const first = `editions/${fixture.revisions[0]}/`;
const pages = ['index.html', edition + 'read/index.html',
  edition + 'read/contents.html', edition + 'read/documents.html',
  edition + 'read/supporting/note.html', edition + 'read/supporting/note.contents.html',
  edition + 'read/search.html', first + 'read/index.html'];
const engines = {chromium, firefox, webkit};
const selected = (process.env.GUAVAJAM_BROWSER_ENGINES || 'chromium,firefox,webkit').split(',');
assert(selected.length && selected.every(name => Object.hasOwn(engines, name)), 'Unknown browser engine');
const results = [];

// Page callbacks do not execute with reader JavaScript disabled. Poll only
// from the Node test runner, with a deadline and two stable observations.
async function waitForNativeScroll(page, expected) {
  const deadline = Date.now() + 5000;
  let actual, stable = 0;
  do {
    actual = await page.evaluate(() => scrollY);
    stable = Math.abs(actual - expected) <= 4 ? stable + 1 : 0;
    if (stable === 2) return;
    await new Promise(resolve => setTimeout(resolve, 50));
  } while (Date.now() < deadline);
  assert.fail('Native history did not restore its scroll position: ' + JSON.stringify({expected, actual}));
}

// Exercise real generated links, not a synthetic pushState/scroll-restoration
// shim. Start well down each reader, away from any initial fragment. Use the
// browser's own history traversal, and observe the saved viewport before
// focusing or scrolling anything on return.
async function readerHistory(page, source, label, expected, {touch = false} = {}) {
  await page.goto(source);
  const link = page.getByRole('link', {name: label, exact: true});
  assert.equal(await link.count(), 1);
  assert.equal(await link.evaluate(n => n.href), expected);
  assert(await page.evaluate(() => !document.scripts.length && history.scrollRestoration === 'auto'),
    'reader history remains native and script-free');
  await link.scrollIntoViewIfNeeded();
  const before = await link.evaluate(n => ({y: scrollY, top: n.getBoundingClientRect().top}));
  assert(before.y > 500 && before.top >= 0 && before.top < await page.evaluate(() => innerHeight),
    'the departure link is visible well into the reader: ' + JSON.stringify(before));
  if (touch) await link.tap(); else await link.click();
  await page.waitForURL(expected);
  const fragment = new URL(expected).hash.slice(1);
  assert(await page.evaluate(id => {
    const target = document.getElementById(id);
    if (!target) return false;
    const box = target.getBoundingClientRect();
    return box.top < innerHeight && box.bottom >= 0;
  }, fragment), 'the ordinary link reaches its source fragment');
  const destinationY = await page.evaluate(() => scrollY);
  await page.goBack();
  await page.waitForURL(source);
  await waitForNativeScroll(page, before.y);
  const returned = await link.evaluate(n => ({y: scrollY, top: n.getBoundingClientRect().top}));
  assert(Math.abs(returned.y-before.y) <= 4 && Math.abs(returned.top-before.top) <= 4,
    'Back preserves the reading position and departure link: ' + JSON.stringify({source, before, returned}));
  await page.goForward();
  await page.waitForURL(expected);
  await waitForNativeScroll(page, destinationY);
  assert.equal(await page.locator('main[tabindex]').count(), 0);
}

async function readerHistoryJourneys(browser, engine) {
  const manuscript = base + edition + 'read/index.html';
  const note = base + edition + 'read/supporting/note.html';
  const crossDocument = [
    [manuscript, 'later supporting evidence', note + '#supplement-30', '#opening'],
    [note, 'later evidence in the manuscript', manuscript + '#evidence-35', '#claim'],
  ];
  const inDocument = [
    [manuscript, 'later manuscript evidence', manuscript + '#evidence-35'],
    [note, 'later observation in this document', note + '#supporting-tail'],
  ];
  // Desktop history traversal plus a touch/mobile-sized browser context.
  // Desktop WebKit emulation is not a substitute for an actual iOS device.
  for (const touch of [false, true]) {
    const context = await browser.newContext({javaScriptEnabled: false,
      viewport: touch ? {width:390, height:844} : {width:1100, height:900},
      reducedMotion:'reduce', hasTouch:touch, isMobile:touch && engine!=='firefox'});
    try {
      for (const [source,label,target,initial] of crossDocument) {
        for (const hash of ['', initial]) {
          const page = await context.newPage();
          try { await readerHistory(page, source+hash, label, target, {touch}); }
          finally { await page.close(); }
        }
      }
      for (const [source,label,target] of inDocument) {
        const page = await context.newPage();
        try { await readerHistory(page, source, label, target, {touch}); }
        finally { await page.close(); }
      }
    } finally { await context.close(); }
  }
}

try {
  for (const name of selected) {
    const executablePath = name === 'chromium' ? process.env.GUAVAJAM_CHROMIUM_EXECUTABLE : undefined;
    const browser = await engines[name].launch(executablePath ? {executablePath} : {});
    try {
      await readerHistoryJourneys(browser, name);
      const context = await browser.newContext({javaScriptEnabled: false, acceptDownloads: true,
        viewport: {width: 360, height: 900}, reducedMotion: 'reduce'});
      const unexpected = [];
      context.on('request', request => {
        if (/^https?:/.test(request.url()) && new URL(request.url()).origin !== new URL(base).origin)
          unexpected.push(request.url());
      });
      const page = await context.newPage();
      page.setDefaultTimeout(15000);
      await page.goto(base);
      assert.equal(await page.locator('.guavajam-navigation h1').textContent(), 'Field Notes, Revised');
      assert.equal(await page.getByRole('heading', {name: 'Versions', exact: true}).count(), 1);
      assert.deepEqual(await page.locator('.guavajam-editions h3 .guavajam-link-label').allTextContents(), ['v2', 'v1']);
      await skipLinkBypass(page);
      await page.getByRole('link', {name: 'v2', exact: true}).click();
      assert(page.url().endsWith('/read/index.html'));
      assert.equal(await page.locator('.guavajam-version-menu').count(), 1);
      assert(await page.locator('.guavajam-version-menu').evaluate(node =>
        Boolean(node.compareDocumentPosition(document.querySelector('main .guavajam-reader-metadata')) & Node.DOCUMENT_POSITION_FOLLOWING)));
      assert.deepEqual((await page.locator('.guavajam-version-menu .guavajam-link-label').allTextContents()).map(s => s.trim()),
        ['Contents', 'Documents', 'Search']);
      for (const width of [320, 360, 390, 430, 500]) {
        await page.setViewportSize({width, height: 900});
        await page.goto(base + edition + 'read/index.html');
        const menu = page.getByRole('navigation', {name: 'Version links', exact: true});
        // Three retained actions may fit at normal size. Enlarged text
        // exercises reflow at the narrowest desktop viewport.
        if (width === 320) await page.evaluate(() => { document.documentElement.style.fontSize = '200%'; });
        const pannable = await menu.evaluate(n => n.scrollWidth > n.clientWidth);
        assert(!pannable, 'desktop version links reflow within the reading measure');
        const rows = await menu.locator('a').evaluateAll(ns => ns.map(n => n.getBoundingClientRect().top+scrollY));
        if (width === 320) assert(rows.some(top => top > rows[0]+1), 'enlarged version links wrap at narrow widths');
        await menu.focus();
        const beforePan = await menu.evaluate(n => n.scrollLeft);
        await page.keyboard.press('ArrowRight');
        await page.waitForTimeout(250); // Native scroll animation; this context has scripts disabled.
        if (pannable) assert(await menu.evaluate(n => n.scrollLeft) > beforePan, 'arrow keys pan an overflowing version menu');
        else assert.equal(await menu.evaluate(n => n.scrollLeft), beforePan, 'fitting links need no pan');
        for (const link of await menu.locator('a').all()) {
          await page.keyboard.press('Tab');
          await page.waitForTimeout(250);
          assert(await link.evaluate(n => n === document.activeElement), 'Tab visits every version link in order');
          assert.deepEqual(await menu.locator('a').evaluateAll(ns => ns.map(n=>n.getBoundingClientRect().top+scrollY)),
            rows, 'focus retains the reflow layout');
          assert(await link.evaluate(n => {
            const box=n.getBoundingClientRect(), lane=n.closest('nav').getBoundingClientRect();
            return box.left >= lane.left - 1 && box.right <= lane.right + 1;
          }), 'keyboard focus exposes the complete link and its focus gutter');
        }
        // Switching from the final keyboard-focused control to an earlier
        // pointer target must not trap scrolling at the focused item.
        await page.getByRole('link', {name: 'Contents', exact: true}).click();
        await page.waitForURL('**/read/contents.html');
        assert(page.url().endsWith('/read/contents.html'));
      }
      await page.setViewportSize({width: 360, height: 900});
      await page.goto(base + edition + 'read/index.html');
      assert(await page.locator('.guavajam-permalink').count()>0);
      for(const control of await page.locator('.guavajam-permalink').all()){
        assert.equal(await control.locator('svg.guavajam-icon-hash[aria-hidden=true]').count(),1);
        if(await control.getAttribute('data-guavajam-media-target')){
          assert.match((await control.textContent()).trim(), /^(Video|Audio|Transcript|Image|Description) permalink$/);
          assert.equal(await control.getAttribute('aria-label'),(await control.textContent()).trim());
          continue;
        }
        assert.equal((await control.textContent()).trim(),'Permalink');
        assert.equal(await control.locator('.guavajam-icon-fallback').count(), 1);
        assert(await control.locator('.guavajam-icon-fallback').evaluate(n =>
          getComputedStyle(n).position === 'absolute' && n.getBoundingClientRect().width <= 1));
        assert.match(await control.getAttribute('aria-label'),/^Permalink to /);
      }
      const textLinks = await page.evaluate(() => {
        const links = [...document.querySelectorAll('a > .guavajam-icon-fallback')].map(n => n.parentElement);
        const sheets = [...document.styleSheets].map(sheet => [sheet, sheet.disabled]);
        const targets = links.map(n => [n.getAttribute('href'), n.getAttribute('aria-label'), n.textContent.trim()]);
        sheets.forEach(([sheet]) => {sheet.disabled = true;});
        const readable = links.every(n => {
          const label=n.querySelector('.guavajam-icon-fallback'), b=label.getBoundingClientRect();
          return label.textContent.trim() && getComputedStyle(label).position==='static' && b.width>1;
        });
        const unchanged = JSON.stringify(targets) === JSON.stringify(links.map(n =>
          [n.getAttribute('href'), n.getAttribute('aria-label'), n.textContent.trim()]));
        sheets.forEach(([sheet,disabled]) => {sheet.disabled=disabled;});
        return {readable,unchanged};
      });
      assert.deepEqual(textLinks,{readable:true,unchanged:true},'CSS-free readers retain meaningful link text and exact targets');
      assert.equal(await page.locator('nav.guavajam-contents').count(), 0,
        'Contents has moved off the manuscript without changing the standalone renderer');
      await publicationMetadataDisclosure(page, {leaveOpen: true});
      const provenanceLinks = page.locator('.guavajam-metadata-links');
      assert.equal(await provenanceLinks.count(), 1);
      assert.deepEqual(await provenanceLinks.locator('a').allTextContents(),
        ['Source document','Canonical citation','Verification record','Source repository']);
      assert(await provenanceLinks.evaluate(n=>{
        const row=n.closest('.guavajam-metadata-field');
        return row.querySelector('dt').textContent==='Links' && row===row.parentElement.lastElementChild &&
          getComputedStyle(n).flexWrap==='wrap' && getComputedStyle(n).overflowX==='visible' &&
          n.scrollWidth<=n.clientWidth+1;
      }), 'issued provenance links stay in one wrapping final field');
      const downloadedSource = page.waitForEvent('download');
      await page.locator('.guavajam-reader-metadata a[href="source.gfm"][download]').click();
      const source = await downloadedSource;
      assert.equal(source.suggestedFilename(), 'source.gfm');
      assert.deepEqual(await fs.readFile(await source.path()), await fs.readFile(path.join(root, edition, 'read/source.gfm')));
      assert.equal(await page.locator('.guavajam-reader-metadata h1').count(), 1);
      assert((await page.locator('main').textContent()).includes('CC-BY-4.0'));
      for (const branch of ['Language', 'Provenance', 'Rights', 'Locators']) {
        assert.equal(await page.getByRole('heading', {name: branch, exact: true}).count(), 1);
      }
      const metadataURL = page.url();
      for (const filename of ['SOURCE.json', 'CITATION.json']) {
        const link = page.locator('.guavajam-reader-metadata a[href="../' + filename + '"]');
        assert.equal(await link.locator('svg.guavajam-icon-file-json[aria-hidden=true]').count(),1);
        assert.equal(await link.getAttribute('type'),'application/json');
        assert.equal(await link.getAttribute('download'),'');
        assert.equal(await link.locator('.guavajam-link-mime').count(),0);
        assert.equal(await link.textContent(),filename==='SOURCE.json'?'Verification record':'Canonical citation');
        assert((await link.getAttribute('title')).includes('application/json'));
        const downloading=page.waitForEvent('download');await link.click();const saved=await downloading;
        assert.equal(saved.suggestedFilename(),filename);
        assert.deepEqual(await fs.readFile(await saved.path()),await fs.readFile(path.join(root,edition,filename)));
        assert.equal(page.url(),metadataURL,'Metadata stays in place when downloading verification/citation JSON');
      }

      await page.getByRole('link', {name: 'Contents', exact: true}).click();
      assert(page.url().endsWith('/read/contents.html'));
      assert.equal(await page.locator('.guavajam-contents-list a[href="index.html#opening"]').count(), 1);
      assert.equal(await page.getByRole('heading', {name:'Table of Contents', exact:true}).count(),1);
      for (const entry of await page.locator('.guavajam-contents-entry').all()) {
        assert(await entry.evaluate(n => {
          const row=n.getBoundingClientRect(), link=n.querySelector('a').getBoundingClientRect();
          return Math.abs(link.left-row.left)<1;
        }), 'the Contents link starts at its row edge instead of consuming an automatic margin');
        assert.equal(await entry.locator('a > svg.guavajam-icon-link').count(),1);
        assert.equal(await entry.locator('a').textContent(),'Go to section');
        assert(await entry.evaluate(n => {
          const css=getComputedStyle(n), link=n.querySelector('a');
          return css.whiteSpace==='normal' && css.overflowX==='visible' &&
            link===n.firstElementChild && Number(getComputedStyle(n).fontWeight)===400;
        }));
      }

      assert(await page.locator('.guavajam-contents-list').evaluate(n=>{
        const rows=[...n.querySelectorAll('.guavajam-contents-entry')];
        return rows.slice(1).every((row,i)=>{
          const baseline=row.getBoundingClientRect().top-rows[i].getBoundingClientRect().top;
          return baseline>=parseFloat(getComputedStyle(row).fontSize) &&
            baseline<=parseFloat(getComputedStyle(row).lineHeight)*1.2;
        });
      }),'contents rows use compact paragraph leading, including nested sections');
      const entry = page.locator('.guavajam-contents-entry').first();
      await entry.locator('.guavajam-link-label').evaluate(n => n.append(' A deliberately long contents entry for native wrapping.'.repeat(12)));
      assert(await entry.evaluate(n => n.scrollWidth <= n.clientWidth + 1 &&
        n.getBoundingClientRect().height > 2*parseFloat(getComputedStyle(n).lineHeight)));
      await entry.focus(); await page.keyboard.press('Tab');
      assert(await entry.evaluate(n => n.querySelector('a')===document.activeElement &&
        getComputedStyle(n).whiteSpace === 'normal' && getComputedStyle(n).overflowX === 'visible'),
        'focused Contents entries retain their natural wrapping');
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
      await page.reload();
      await page.locator('.guavajam-contents-list a[href="index.html#opening"]').click();
      assert(page.url().endsWith('/read/index.html#opening'));
      await page.getByRole('link', {name: 'Search', exact: true}).click();
      assert(page.url().endsWith('/read/search.html'));
      assert.equal(await page.locator('#guavajam-static-section').count(),0);
      assert.equal(await page.getByRole('heading',{name:'Passages',exact:true}).count(),1);
      await sqliteDownload(page,'passages');
      // Each source-link journey has its own reading tab, independent of
      // download requests made by the other source-link journeys.
      for (const anchor of fixture.citationAnchors) {
        const sourcePage=await context.newPage();sourcePage.setDefaultTimeout(15000);
        try {
          await sourcePage.goto(base + edition + 'read/index.html#' + anchor);
          const citeLink=sourcePage.getByRole('link',{name:'Download passage citation (JSON): '+anchor,exact:true});
          assert.equal(await citeLink.locator('svg.guavajam-icon-file-json').count(),1);
          const href=new URL(await citeLink.getAttribute('href'),sourcePage.url()).href;
          const response=await sourcePage.request.get(href);assert.equal(response.status(),200,'Citation target '+anchor);
          assert.match(response.headers()['content-type'],/^application\/json(?:;|$)/);
          const url=sourcePage.url(),waiting=sourcePage.waitForEvent('download');
          await citeLink.focus();await citeLink.press('Enter');const file=await waiting;
          assert.equal(await file.failure(),null);assert.equal(sourcePage.url(),url);
          const bytes=await fs.readFile(await file.path());assert.deepEqual(bytes,await response.body());
          const canonical=JSON.parse(bytes);assert.equal(canonical.revision,revision);
          assert.equal(canonical.anchor,anchor);assert(!Object.hasOwn(canonical,'url'));
          assert.equal(canonical.recommended_string.split('\n').length,2);
          assert(canonical.recommended_string.endsWith('content/manuscript.md · #'+anchor));
        } finally {await sourcePage.close();}
      }
      await page.goto(base + edition + 'read/supporting/note.html');
      assert.equal(await page.locator('h1').count(), 1);
      assert.equal(await page.locator('.guavajam-reader-metadata h1:not([id])').count(), 1);
      assert.equal(await page.locator('.guavajam-reader-metadata a[download][type="application/json"]').count(), 2);
      await publicationMetadataDisclosure(page, {leaveOpen: true});
      const supportingLinks=page.locator('.guavajam-metadata-links');
      assert.deepEqual(await supportingLinks.locator('a').allTextContents(),
        ['Source document','Canonical citation','Verification record','Source repository','Manuscript']);
      const manuscriptLink=supportingLinks.getByRole('link',{name:'Manuscript',exact:true});
      assert.equal(await manuscriptLink.getAttribute('href'),'../index.html');
      assert.equal(await manuscriptLink.getAttribute('download'),null);
      assert.equal(await manuscriptLink.locator('svg.guavajam-icon-link').count(),1);
      assert.equal(await page.locator('.guavajam-reader-metadata .guavajam-metadata-field').filter({has:page.locator('dt', {hasText:/^Abstract$/})}).locator('dd').textContent(), 'Independently reviewed evidence for the manuscript.');
      assert.equal(await page.locator('.guavajam-reader-metadata h1').textContent(), 'Supporting note');
      assert.equal(await page.locator('.guavajam-navigation [aria-current=page]').textContent(), 'Supporting note');
      assert.equal(await page.getByRole('link', {name: 'Cite this document'}).count(), 0);
      const tools = page.getByRole('navigation', {name: 'Document links', exact: true});
      assert.deepEqual(await tools.locator('a').evaluateAll(ns => ns.map(n => n.getAttribute('href'))),
                       ['note.contents.html']);
      await tools.getByRole('link', {name: 'Contents', exact: true}).click();
      assert(page.url().endsWith('/read/supporting/note.contents.html'));
      assert.equal(await page.getByRole('heading', {name: 'Table of Contents', exact: true}).count(), 1);
      await page.getByRole('link', {name: 'Supporting note', exact: true}).click();
      assert.equal(await page.locator('.guavajam-metadata-field .guavajam-text-link').count(), 0);
      assert.equal(await page.locator('.guavajam-metadata-field a[href="note.gfm"][download]').count(), 1);
      const supportDownload=page.getByRole('link',{name:'Download passage citation (JSON): supporting-tail',exact:true});
      const supportBefore=page.url(),supportEvent=page.waitForEvent('download');await supportDownload.click();
      const supportFile=await supportEvent,canonicalSupport=JSON.parse(await fs.readFile(await supportFile.path(),'utf8'));
      assert.equal(page.url(),supportBefore);assert.equal(canonicalSupport.document,'content/supporting/note.md');
      assert.equal(canonicalSupport.anchor,'supporting-tail');
      assert(canonicalSupport.recommended_string.endsWith('content/supporting/note.md · #supporting-tail'));
      await page.goto(base + edition + 'read/index.html');
      assert.equal(await page.locator('.guavajam-metadata-field .guavajam-text-link').count(), 0);
      await publicationMetadataDisclosure(page, {leaveOpen: true});
      const repositoryDownload = page.locator('.guavajam-metadata-field a[href="../source.bundle"][download]');
      const repositoryEvent = page.waitForEvent('download');
      await repositoryDownload.focus(); await repositoryDownload.press('Enter');
      const bundle = await repositoryEvent;
      assert((await fs.readFile(await bundle.path(), 'utf8')).startsWith('# v2 git bundle\n'));
      assert.equal(await page.locator('.guavajam-metadata-locators > li').count() > 0, true);
      assert.equal(await page.locator('.guavajam-static-pages').count(), 0);
      assert.equal(await page.locator('.guavajam-metadata-locators > li').count(), 23);
      assert((await page.locator('.guavajam-metadata-leaf').first().textContent()).includes('Example authority'));
      assert.equal(await page.locator('script').count(), 0);
      for (const old of ['locators.html', 'verify.html', 'license.html']) {
        assert.equal((await page.request.get(base + edition + old)).status(), 404);
      }
      for (const filename of pages) {
        for (const [width, scheme, enlarge] of [[320, 'light', false], [1280, 'dark', false], [360, 'light', true]]) {
          await page.setViewportSize({width, height: 900});
          await page.emulateMedia({media: 'screen', colorScheme: scheme});
          await page.goto(base + filename);
          if (enlarge) await page.evaluate(() => {
            document.documentElement.style.fontSize = '34px';
            document.documentElement.style.lineHeight = '1.8';
          });
          await iconTextAlignment(page);
          const indentationErrors=await page.evaluate(()=>{
            const rem=parseFloat(getComputedStyle(document.documentElement).fontSize);
            const step=matchMedia('screen and (max-width: 36rem)').matches
              ?Math.min(rem,Math.max(rem/2,innerWidth*.025)):rem;
            const checks=[['.guavajam-document-list ul','paddingInlineStart',step],
              ['.guavajam-contents-list ol ol','marginInlineStart',1.35*step]];
            return checks.flatMap(([selector,property,expected])=>[...document.querySelectorAll(selector)]
              .filter(n=>Math.abs(parseFloat(getComputedStyle(n)[property])-expected)>=1)
              .map(n=>({selector,expected,actual:getComputedStyle(n)[property]})));
          });
          assert.deepEqual(indentationErrors,[],name+' shared directory indentation');
          const shape = await page.evaluate(() => ({scripts: document.scripts.length,
            main: document.querySelectorAll('main').length,
            csp: document.querySelector('meta[http-equiv="Content-Security-Policy"]').content,
            width: document.documentElement.scrollWidth, viewport: innerWidth,
            ids: [...document.querySelectorAll('[id]')].map(n => n.id)}));
          assert.equal(shape.scripts, 0); assert.equal(shape.main, 1);
          assert(shape.csp.includes("script-src 'none'"));
          assert(shape.width <= shape.viewport + 1, `${name} ${filename} ${width} overflow`);
          assert.equal(shape.ids.length, new Set(shape.ids).size, `duplicated HTML IDs ${filename}`);
          results.push({engine: name, filename, width, scheme, enlarge, overflow: false});
        }
      }
      await page.goto(base + first + 'read/index.html');
      assert((await page.locator('main').textContent()).includes('The first observation.'));
      await page.emulateMedia({media: 'print', colorScheme: 'light'});
      await publicationMetadataPrint(page);
      assert.equal(await page.locator('main').isVisible(), true);
      assert.deepEqual(unexpected, []);
      await context.close();
      const auditContext = await browser.newContext({bypassCSP: false, viewport: {width: 360, height: 900}});
      const review = await auditContext.newPage();
      for (const filename of pages) {
        await review.goto(base + filename);
        try { await keyboardControls(review); } catch (error) { error.message = `${name} ${filename}: ${error.message}`; throw error; }
        await hoverControls(review);
        if (await review.locator('.guavajam-metadata-disclosure').count()) {
          await publicationMetadataDisclosure(review, {leaveOpen: true});
          await keyboardControls(review);
          await hoverControls(review);
        }
        await review.evaluate(axe.source);
        const audit = await review.evaluate(() => axe.run(document, {
          runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}
        }));
        assert.deepEqual(audit.violations.map(v => ({id: v.id, targets: v.nodes.map(n => n.target)})), [],
          `${name}: accessibility ${filename}`);
      }
      await review.emulateMedia({forcedColors: 'active'});
      await keyboardControls(review); await hoverControls(review);
      await review.emulateMedia({forcedColors: 'none'});
      await review.screenshot({path: path.join(output, name + '-catalog.png'), fullPage: true});
      await auditContext.close();
      console.log(name + ': combined static passage pages, exact citations, contents, locators and accessibility passed');
    } finally { await browser.close(); }
  }
} finally { await new Promise(resolve => server.close(resolve)); }
await fs.writeFile(path.join(output, 'catalog-browser-report.json'), JSON.stringify({checks: results}, null, 2) + '\n');
console.log(`${results.length} script-disabled presentation checks passed.`);
