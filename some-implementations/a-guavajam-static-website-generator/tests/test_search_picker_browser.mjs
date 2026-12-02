import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {chromium, firefox, webkit} from 'playwright';
import axe from 'axe-core';
import {clickDisclosureArrow, fixedPageHorizontalScroll, filterControlParity} from './interaction_contract.mjs';

const [descriptor, output] = process.argv.slice(2);
const fixture = JSON.parse(await fs.readFile(descriptor, 'utf8')), root = path.resolve(fixture.root);
await fs.mkdir(output, {recursive: true});
const server = http.createServer(async (request, response) => {
  try {
    const url = new URL(request.url, 'http://localhost');
    const filename = path.resolve(root, '.' + decodeURIComponent(url.pathname) + (url.pathname.endsWith('/') ? 'index.html' : ''));
    assert(filename.startsWith(root + path.sep));
    const body = await fs.readFile(filename);
    const types = {'.html':'text/html; charset=utf-8','.js':'text/javascript','.mjs':'text/javascript','.wasm':'application/wasm','.json':'application/json','.gz':'application/gzip'};
    response.writeHead(200, {'Content-Type':types[path.extname(filename)] || 'application/octet-stream','Content-Length':body.length,'Cache-Control':'no-cache'});
    response.end(body);
  } catch { response.writeHead(404); response.end(); }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = 'http://127.0.0.1:' + server.address().port + '/', reports = [];
const engines = {chromium, firefox, webkit};
const selectedEngines = (process.env.GUAVAJAM_BROWSER_ENGINES || 'chromium,firefox,webkit').split(',');
const heavy = url => /(?:\.wasm|sqlite3\.mjs|search-worker\.js)(?:\?|$)/.test(url);
async function openFilters(page) {
  if (!await page.locator('#guavajam-query').isVisible()) await page.locator('#guavajam-search-toggle').click();
  await clickDisclosureArrow(page);
}
async function ready(picker, count) {
  await picker.locator('.sp-status').filter({hasText:count ? new RegExp('^' + count + ' choice') : 'No matching choices.'}).waitFor();
}
async function selectField(page, name) {
  const field = page.locator('.guavajam-metadata-pickers .sp-root').first();
  await field.locator('.sp-trigger').waitFor();
  assert.equal(await field.locator('.sp-trigger > .guavajam-choice-chevron svg.guavajam-icon-chevron-right').count(),1,
    'the labelled metadata field uses the same disclosure artwork as other choices');
  assert.equal(await field.locator('.sp-trigger > svg').count(),0);
  await field.locator('.sp-trigger').click();
  await field.locator('.sp-search').fill(name);
  await field.locator('.sp-option').filter({has:page.locator('.sp-name').filter({hasText:new RegExp('^' + name + '$')})}).click();
  return page.locator('.guavajam-metadata-pickers .sp-root').nth(1);
}
try {
  for (const name of selectedEngines) {
    const browser = await engines[name].launch(), errors = [], requests = [];
    try {
      const context = await browser.newContext({viewport:{width:1100,height:844},reducedMotion:'reduce'});
      context.on('request', request => requests.push(request.url()));
      const page = await context.newPage(); page.setDefaultTimeout(15000); page.on('pageerror', error => errors.push(error.message));
      let releaseFacets;
      const blockedFacets=new Promise(resolve=>{releaseFacets=resolve;});
      const facetRequest=page.waitForRequest(request=>new URL(request.url()).pathname.endsWith('/search-facets.js'));
      await page.route('**/search-facets.js',async route=>{await blockedFacets;await route.continue();});
      await page.goto(base); await openFilters(page); await facetRequest;
      const nativeState=page.locator('select[name=keyword],select[name=subject]');
      assert.equal(await nativeState.count(),2);
      for (const select of await nativeState.all()) assert(await select.isHidden(),'Internal state selectors never flash before the pickers');
      const slot=page.locator('.guavajam-collection-pickers'), dates=page.locator('.guavajam-date-range');
      const loadingGeometry=async()=>{
        const boxes=[];
        for(const width of [320,390,1100]) {
          await page.setViewportSize({width,height:844});
          for(const size of ['100%','200%']) {
            await page.evaluate(size=>{document.documentElement.style.fontSize=size;},size);
            boxes.push({width,size,row:await slot.boundingBox(),dates:await dates.boundingBox()});
          }
        }
        await page.evaluate(()=>{document.documentElement.style.fontSize='';});
        return boxes;
      };
      const beforeLoad=await loadingGeometry();
      assert.equal(await slot.locator('.sp-root').count(),0);
      for (let n=0;n<2;n++) await clickDisclosureArrow(page);
      releaseFacets();
      await slot.locator('.sp-trigger').last().waitFor();
      const afterLoad=await loadingGeometry();
      assert.deepEqual(afterLoad,beforeLoad,'The picker slot and following dates keep their geometry at ordinary and enlarged text, including reflow');
      assert.equal(await slot.locator('.sp-root').count(),2,'Closing during import cannot mount duplicate controls');
      await page.unroute('**/search-facets.js');
      await filterControlParity(page);
      await page.evaluate(()=>{window.originalFacetTriggers=[...document.querySelectorAll('.guavajam-collection-pickers .sp-trigger')];});
      const tag = page.locator('.guavajam-picker-fields .sp-root').first();
      await tag.locator('.sp-trigger').click(); await ready(tag,1);
      assert(await page.locator('.guavajam-filter-fields').evaluate(node=>!!node.firstElementChild.querySelector('select[name=sort]')),'Sort remains first after picker discovery');
      assert.equal(await tag.locator('.sp-panel').getAttribute('data-mode'),'popover');
      assert.equal(requests.filter(heavy).length,0,'Opening and browsing choices never initializes SQLite');
      await tag.locator('.sp-search').press('ArrowDown'); await page.keyboard.press('Enter');
      assert.equal(await tag.locator('.sp-panel').isVisible(),false);
      assert(await tag.locator('.sp-trigger').evaluate(node => node === document.activeElement));
      assert.equal(await page.locator('select[name=keyword]').inputValue(),'Currenttag');
      await page.waitForFunction(()=>!document.querySelector('#guavajam-search-results').hidden&&!document.querySelector('#guavajam-search-results').hasAttribute('aria-busy'));
      assert(requests.some(heavy),'Choosing a filter initializes and applies search immediately');
      for (let n=0;n<4;n++) await clickDisclosureArrow(page);
      await page.locator('#guavajam-search-toggle').click();await page.locator('#guavajam-search-toggle').click();
      assert(await page.evaluate(()=>[...document.querySelectorAll('.guavajam-collection-pickers .sp-trigger')].every((node,index)=>node===window.originalFacetTriggers[index])),
        'Reopening either reveal retains the mounted picker controls');
      assert.equal(await page.locator('select[name=keyword]').inputValue(),'Currenttag');
      assert.equal(await tag.locator('.sp-trigger-label').textContent(),'Tag: Currenttag');
      await filterControlParity(page);
      assert(await tag.locator('.sp-trigger > .guavajam-choice-chevron').isVisible());
      await tag.locator('.sp-clear').click();
      await tag.locator('.sp-trigger').click();
      await tag.locator('.sp-search').fill('absent-choice'); await ready(tag,0).catch(async () => {
        await tag.locator('.sp-status').filter({hasText:'No matching choices.'}).waitFor();
      });
      await page.keyboard.press('Escape');
      assert(await tag.locator('.sp-trigger').evaluate(node => node === document.activeElement));
      for (const width of [320,390]) {
        await page.setViewportSize({width,height:844});
        const groups=page.locator('.guavajam-picker-fields .sp-trigger-group');
        const before=await groups.evaluateAll(nodes=>nodes.map(n=>{const b=n.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height,background:getComputedStyle(n).backgroundColor};}));
        assert(Math.abs(before[0].width-before[1].width)<1);
        assert.equal(before[0].y,before[1].y);
        await tag.locator('.sp-trigger').click();await ready(tag,1);
        assert((await tag.locator('.sp-panel').boundingBox()).height<300,'Short option lists fit their content');
        await tag.locator('.sp-option').click();
        const after=await groups.evaluateAll(nodes=>nodes.map(n=>{const b=n.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height,background:getComputedStyle(n).backgroundColor};}));
        assert.deepEqual(after,before,'Selecting a choice preserves both columns and neutral presentation');
        const dates=await page.locator('.guavajam-date-range input').evaluateAll(nodes=>nodes.map(n=>{const b=n.getBoundingClientRect();return {left:b.left,right:b.right,top:b.top};}));
        assert.equal(dates[0].top,dates[1].top);assert(dates[1].left-dates[0].right>=10);
        assert(dates[1].right<=width);
        await tag.locator('.sp-clear').click();
      }

      // A modal prevents background scrolling even when its option list is short.
      await page.evaluate(()=>{const spacer=document.createElement('div');spacer.id='scroll-probe';spacer.style.height='1200px';document.body.append(spacer);scrollTo(0,100);});
      const savedScroll=await page.evaluate(()=>scrollY);
      await tag.locator('.sp-trigger').click();await ready(tag,1);
      const locked=await page.locator('main').boundingBox();
      await page.mouse.move(180,150);await page.mouse.wheel(0,600);
      await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      assert.equal((await page.locator('main').boundingBox()).y,locked.y,'A short picker never scrolls the page behind it');
      const touchCanceled=await tag.locator('.sp-list').evaluate(node=>{
        const start=new Event('touchstart',{bubbles:true});Object.defineProperty(start,'touches',{value:[{clientX:40,clientY:180}]});node.dispatchEvent(start);
        const move=new Event('touchmove',{bubbles:true,cancelable:true});Object.defineProperty(move,'touches',{value:[{clientX:40,clientY:100}]});return !node.dispatchEvent(move);
      });assert(touchCanceled,'A touch pan with no internal overflow cannot chain to the page');
      await tag.locator('.sp-close').click();
      assert.equal(await page.evaluate(()=>scrollY),savedScroll,'Closing restores the original page scroll');
      assert.notEqual(await page.locator('body').evaluate(node=>getComputedStyle(node).position),'fixed');
      await page.locator('#scroll-probe').evaluate(node=>node.remove());

      const documents = base + fixture.work + 'editions/' + fixture.latest + '/read/documents.html';
      requests.length = 0;
      await page.goto(documents); await openFilters(page);
      await page.setViewportSize({width:390,height:844});
      let values = await selectField(page,'Versions');
      await values.locator('.sp-trigger').click(); await ready(values,80);
      assert.equal(await values.locator('.sp-panel').getAttribute('data-mode'),'modal');
      assert(await values.locator('.sp-panel').evaluate(node => node.matches(':modal')));
      assert.equal(await values.locator('.sp-option').count(),32);
      await page.screenshot({path:path.join(output,name+'-initial-mobile.png'),fullPage:true});
      const first = await values.locator('.sp-name').allTextContents();
      assert.equal(requests.filter(heavy).length,0,'Metadata discovery does not initialize SQLite');
      await values.locator('.sp-option').first().locator('input').check();
      await values.locator('.sp-next').click();
      await page.waitForFunction(() => !document.querySelector('.guavajam-metadata-pickers .sp-root:nth-child(2) .sp-list').hasAttribute('aria-busy'));
      assert.equal(await values.locator('.sp-option').count(),32,'Paging replaces rather than accumulates option rows');
      assert.notDeepEqual(await values.locator('.sp-name').allTextContents(),first);
      await values.locator('.sp-prev').click();
      await page.waitForFunction(() => document.querySelector('.guavajam-metadata-pickers .sp-root:nth-child(2) .sp-prev').disabled);
      assert.deepEqual(await values.locator('.sp-name').allTextContents(),first);
      assert(await values.locator('.sp-option').first().locator('input').isChecked(),'Exact selection survives option pages');
      await page.mouse.move(0,0);await values.locator('.sp-search').focus();
      const selectedPaint=await values.locator('.sp-option[data-selected]').evaluate(node=>getComputedStyle(node).backgroundColor);
      assert(['transparent','rgba(0, 0, 0, 0)'].includes(selectedPaint),'A small checked control indicates selection without a row fill');
      await filterControlParity(page);
      for (const control of await values.locator('.sp-view,.sp-done').all()) {
        assert(['transparent','rgba(0, 0, 0, 0)'].includes(await control.evaluate(node=>getComputedStyle(node).backgroundColor)));
      }
      assert(await values.locator('.sp-all .sp-check').isVisible());
      await values.locator('.sp-search').fill('1.7'); await ready(values,11);
      assert.equal(await values.locator('.sp-option').count(),11);
      await values.locator('.sp-search').fill(''); await ready(values,80);
      await values.locator('.sp-selected').click();
      assert.equal(await values.locator('.sp-option').count(),1);
      await values.locator('.sp-option input').focus(); await page.keyboard.press('Space');
      assert.equal(await values.locator('.sp-option').count(),0);
      assert(await values.locator('.sp-search').evaluate(node => node === document.activeElement));
      await values.locator('.sp-all').click(); await ready(values,80);
      for (const width of [320,390]) {
        await page.setViewportSize({width,height:844});
        // Resize and VisualViewport events schedule geometry on the next animation frame.
        await page.waitForFunction(() => {
          const panel = document.querySelector('.guavajam-metadata-pickers .sp-root:nth-child(2) .sp-panel');
          const box = panel.getBoundingClientRect();
          return box.x >= -1 && box.right <= innerWidth + 1 && box.y >= -1 && box.bottom <= innerHeight + 1;
        });
        const columns=await page.locator('.guavajam-metadata-pickers .sp-trigger-group').evaluateAll(nodes=>nodes.map(n=>{const b=n.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width};}));
        assert.equal(columns.length,2);
        assert(Math.abs(columns[0].width-columns[1].width)<1,'Field and Value have equal widths');
        const row=await page.locator('.guavajam-metadata-pickers').boundingBox();
        const minimum=await page.evaluate(()=>8*parseFloat(getComputedStyle(document.documentElement).fontSize));
        const gap=await page.locator('.guavajam-metadata-pickers').evaluate(n=>parseFloat(getComputedStyle(n).columnGap));
        if(row.width+.5>=2*minimum+gap) {
          assert.equal(columns[0].y,columns[1].y,'Paired metadata controls share their row when they fit');
          assert(Math.abs(columns[0].x-row.x)<1&&Math.abs(columns[1].x+columns[1].width-row.x-row.width)<1,'Metadata controls span their row');
        } else {
          assert(columns[1].y>columns[0].y,'Narrow metadata controls reflow instead of overlapping');
          assert(columns.every(box=>Math.abs(box.x-row.x)<1&&Math.abs(box.width-row.width)<1),'Reflowed metadata controls each span their row');
        }
        const box = await values.locator('.sp-panel').boundingBox();
        assert(box.x >= -1 && box.x + box.width <= width + 1 && box.y >= -1 && box.y + box.height <= 845,
          JSON.stringify({width, box}));
        assert(Number(await values.locator('.sp-search').evaluate(node => parseFloat(getComputedStyle(node).fontSize))) >= 16);
        await fixedPageHorizontalScroll(page, {field: values.locator('.sp-search')});
      }
      // Model keyboard shrink, then its dismissal with a stale iOS offset.
      // Native browser runs cannot themselves display the iPhone keyboard.
      await page.evaluate(()=>{
        const vp=visualViewport;window.pickerViewport={height:300,top:130};
        Object.defineProperties(vp,{
          height:{configurable:true,get:()=>window.pickerViewport.height},
          offsetTop:{configurable:true,get:()=>window.pickerViewport.top}
        });vp.dispatchEvent(new Event('resize'));
      });
      await page.waitForFunction(()=>{
        const b=document.querySelector('[data-picker="metadata-value"] .sp-panel').getBoundingClientRect();
        return b.top>=142-1&&b.bottom<=418+1;
      });
      await page.evaluate(()=>{window.pickerViewport.height=innerHeight;visualViewport.dispatchEvent(new Event('resize'));});
      await page.waitForFunction(()=>{
        const b=document.querySelector('[data-picker="metadata-value"] .sp-panel').getBoundingClientRect();
        return Math.abs(b.top-12)<1&&b.bottom<=innerHeight-12+1&&b.height>300;
      });
      await page.evaluate(()=>{delete visualViewport.height;delete visualViewport.offsetTop;delete window.pickerViewport;visualViewport.dispatchEvent(new Event('resize'));});
      await page.setViewportSize({width:390,height:300});
      await page.waitForFunction(() => {
        const panel = document.querySelector('.guavajam-metadata-pickers .sp-root:nth-child(2) .sp-panel');
        return panel.getBoundingClientRect().bottom <= innerHeight + 1;
      });
      assert(await values.locator('.sp-search').isVisible());
      await values.locator('.sp-search').focus();
      assert(await values.locator('.sp-search').evaluate(node => node.getBoundingClientRect().bottom <= innerHeight + 1));
      await page.setViewportSize({width:390,height:844});
      await page.waitForFunction(() => {
        const box = document.querySelector('.guavajam-metadata-pickers .sp-root:nth-child(2) .sp-panel').getBoundingClientRect();
        return box.bottom <= innerHeight - 11 && Math.abs(box.top-12)<1 && box.height > 300;
      });
      for (const colorScheme of ['light','dark']) {
        await page.emulateMedia({colorScheme});
        await page.screenshot({path:path.join(output,name+'-metadata-'+colorScheme+'.png'),fullPage:true});
      }
      await page.evaluate(axe.source);
      const audit = await page.evaluate(async () => (await axe.run(document)).violations.filter(item => ['serious','critical'].includes(item.impact)).map(item => ({id:item.id,targets:item.nodes.map(node=>node.target)})));
      assert.deepEqual(audit,[]);
      await values.locator('.sp-done').click();
      assert(requests.some(heavy),'A selected metadata value applies the filter without a separate search');
      await values.locator('.sp-trigger').evaluate(node=>{window.originalValueTrigger=node;});
      for (let n=0;n<2;n++) await clickDisclosureArrow(page);
      assert(await values.locator('.sp-trigger').evaluate(node=>node===window.originalValueTrigger),'Metadata field/value controls persist across reveal toggles too');
      values = await selectField(page,'Applies to'); await values.locator('.sp-trigger').click(); await ready(values,4);
      const empty = values.locator('.sp-option').filter({hasText:'(empty string)'});
      await empty.locator('input').check(); await values.locator('.sp-done').click();
      await page.locator('button[type=submit]').click();
      await page.waitForFunction(() => !document.querySelector('#guavajam-search-results').hidden && !document.querySelector('#guavajam-search-results').hasAttribute('aria-busy'));
      const filter = JSON.parse(new URL(page.url()).searchParams.get('metadata'));
      assert.deepEqual(filter,[{key:'Applies to',values:['']}]);
      assert.equal(await page.locator('#guavajam-search-status').textContent(),'1 total');
      assert.equal(await page.locator('#guavajam-search-results button[data-field="Applies to"][data-value=""]').getAttribute('aria-pressed'),'true');
      const remove = page.getByRole('button',{name:'Remove Applies to: (empty string)',exact:true});
      assert.equal(await remove.locator('svg.guavajam-icon-x').count(),1);
      assert.equal(await remove.textContent(),'Close','Only the remove icon is the clickable zone');
      assert.equal(await remove.locator('..').locator('span').last().textContent(),'Applies to: (empty string)');
      for (const colorScheme of ['light','dark']) {
        await page.emulateMedia({colorScheme});
        assert(await remove.evaluate(node=>{
          const css=getComputedStyle(node), label=node.nextElementSibling;
          return css.borderStyle==='none' && ['transparent','rgba(0, 0, 0, 0)'].includes(css.backgroundColor) &&
            getComputedStyle(label).color===getComputedStyle(document.body).color;
        }),'Active filter labels use foreground text with an unboxed icon');
      }
      await page.locator('#guavajam-search-results button[data-field="Applies to"][data-value=""]').click();
      await page.waitForFunction(() => !new URL(location.href).searchParams.has('metadata'));
      const parityPage=await context.newPage();parityPage.setDefaultTimeout(15000);
      const workURL=base+fixture.work, readURL=workURL+'editions/'+fixture.latest+'/read/';
      // Test every scope, including the hidden Supporting documents peer in
      // Versions and the paired row when searching complete history.
      for (const [url,picker] of [[base,'.guavajam-collection-pickers'],[workURL,null],
        [workURL+'?scope=history','.guavajam-metadata-pickers'],
        [readURL+'documents.html','.guavajam-metadata-pickers'],
        [readURL+'search.html','.guavajam-metadata-pickers']]) {
        await parityPage.setViewportSize({width:1100,height:844});
        await parityPage.goto(url);
        await openFilters(parityPage);
        if(picker) await parityPage.locator(picker+' .sp-trigger').first().waitFor();
        for (const width of [320,390,768,1100]) {
          await parityPage.setViewportSize({width,height:844});
          for (const colorScheme of ['light','dark']) {
            await parityPage.emulateMedia({colorScheme});
            for (const size of ['100%','200%']) {
              await parityPage.evaluate(size=>{document.documentElement.style.fontSize=size;},size);
              await filterControlParity(parityPage);
            }
          }
        }
        await parityPage.emulateMedia({colorScheme:'light',forcedColors:'active'});
        await parityPage.evaluate(()=>{document.documentElement.style.fontSize='100%';});
        await filterControlParity(parityPage);
        await parityPage.emulateMedia({forcedColors:'none'});
      }
      await parityPage.close();
      const touchContext=await browser.newContext({viewport:{width:390,height:844},hasTouch:true,isMobile:name!=='firefox'});
      const touchPage=await touchContext.newPage();touchPage.setDefaultTimeout(15000);
      touchPage.on('pageerror',error=>errors.push(error.message));
      await touchPage.goto(base);await touchPage.locator('#guavajam-search-toggle').tap();
      const summary=touchPage.locator('.guavajam-disclosure-summary'),caption=summary.locator('.guavajam-disclosure-label');
      const arrow=summary.locator('.guavajam-disclosure-arrow');
      for (const colorScheme of ['light','dark']) {
        await touchPage.emulateMedia({colorScheme});
        assert(await summary.evaluate(node=>[node,...node.children].every(item=>{
          const color=getComputedStyle(item).getPropertyValue('-webkit-tap-highlight-color');
          return !color || color==='transparent' || color==='rgba(0, 0, 0, 0)';
        })),'Native touch feedback cannot paint over the disclosure caption');
        const before={box:await caption.boundingBox(),pixels:await caption.screenshot()};
        for (let n=0;n<2;n++) {
          await clickDisclosureArrow(touchPage, {summary, touch: true});
          assert.equal(await summary.locator('..').evaluate(node=>node.open),n===0);
          assert.deepEqual(await caption.boundingBox(),before.box);
          assert.deepEqual(await caption.screenshot(),before.pixels,'Opening and closing retain the caption pixels');
        }
        await touchPage.keyboard.press('Tab');await summary.focus();
        assert(await summary.evaluate(node=>node.matches(':focus-visible')&&getComputedStyle(node).outlineStyle==='solid'&&parseFloat(getComputedStyle(node).outlineWidth)>=3),
          'Keyboard users retain the visible native disclosure focus ring');
        await touchPage.keyboard.press('Space');assert(await summary.locator('..').evaluate(node=>node.open));
        await touchPage.keyboard.press('Enter');assert(!await summary.locator('..').evaluate(node=>node.open));
      }
      await touchContext.close();
      assert.deepEqual(errors,[]);
      reports.push({engine:name,passed:true,native_overlay:true,exact_literal_selection:true,bounded_option_pages:true,shared_row_filters:true,mobile_and_keyboard:true,accessibility:true});
      await context.close();
    } catch (error) {
      await fs.writeFile(path.join(output,'failure.json'),JSON.stringify({engine:name,errors,message:error.message,paths:requests.slice(-12).map(value=>new URL(value).pathname)},null,2));
      throw error;
    } finally { await browser.close(); }
  }
  await fs.writeFile(path.join(output,'report.json'),JSON.stringify({passed:true,reports},null,2));
} finally { await new Promise(resolve => server.close(resolve)); }
