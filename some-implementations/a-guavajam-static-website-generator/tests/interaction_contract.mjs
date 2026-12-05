// Exercise actual Tab order and hit targets, rather than CSS selector presence.
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import {DatabaseSync} from 'node:sqlite';

export async function iconLinkFallbacks(page) {
  const result = await page.evaluate(() => {
    const labels = [...document.querySelectorAll('a > .guavajam-icon-fallback')]
      .filter(n => n.parentElement.getClientRects().length);
    const geometry = () => labels.map(n => n.parentElement)
      .map(n => { const b = n.getBoundingClientRect(); return [b.x,b.y,b.width,b.height]; });
    const before = geometry();
    const pageWidth = document.documentElement.scrollWidth;
    const failures = [];
    for (const label of labels) {
      const css = getComputedStyle(label), b = label.getBoundingClientRect();
      if (!label.textContent.trim() || css.position !== 'absolute' ||
          css.clipPath === 'none' || b.width > 1 || b.height > 1)
        failures.push(label.textContent);
    }
    const parents = labels.map(label => [label, label.parentElement, label.nextSibling]);
    labels.forEach(n => n.remove());
    // Keep stable references: removing labels intentionally changes the selector.
    const without = parents.map(([,parent]) => {const b=parent.getBoundingClientRect();return [b.x,b.y,b.width,b.height];});
    const withoutWidth = document.documentElement.scrollWidth;
    parents.forEach(([label,parent,next]) => parent.insertBefore(label,next));
    return {failures, before, without,
      pageWidth, withoutWidth, restoredWidth: document.documentElement.scrollWidth, labels: labels.length};
  });
  assert.deepEqual(result.failures, [], 'Every icon-only link has a clipped, meaningful HTML fallback');
  assert.deepEqual(result.without, result.before, 'Fallbacks preserve link position and hit-target dimensions');
  assert.equal(result.withoutWidth, result.pageWidth, 'Fallbacks preserve page containment');
  assert.equal(result.restoredWidth, result.pageWidth, 'Restoring fallback text preserves page containment');
  return result.labels;
}

export async function textLinkCues(page) {
  for (const wrapper of await page.locator('.guavajam-text-link:visible').all()) {
    assert(await wrapper.evaluate(n=>{
      const a=n.querySelector('a'),caption=n.querySelector('.guavajam-link-label'),s=getComputedStyle(n);
      const probe=document.createElement('span');probe.style.color='var(--guavajam-prose-rule)';n.append(probe);
      const muted=getComputedStyle(probe).color;probe.remove();
      return !a.contains(caption) && a.getAttribute('aria-label') && a.textContent.trim()==='Link' &&
        getComputedStyle(caption).color===s.color && s.borderBottomStyle==='dotted' &&
        parseFloat(s.borderBottomWidth)===1 && s.borderBottomColor===muted &&
        [...a.querySelectorAll('svg')].every(svg=>Math.abs(svg.getBoundingClientRect().width-parseFloat(getComputedStyle(a).fontSize)*.9)<.2);
    }),'prose links activate through an emphasized icon; a subtle dotted rule groups icon and plain caption');
  }
}


// The SVG viewport is a stable geometry proxy, not the ink bounds of
// individual glyphs. Leading controls belong to the first text line;
// trailing controls belong to the last line when they share that line.
export async function iconTextAlignment(page) {
  const failures = await page.evaluate(() => {
    const failures = [];
    const visible = node => node && node.getClientRects().length &&
      node.getBoundingClientRect().height > 0;
    const center = rect => rect.top + rect.height / 2;
    const textRects = (root, before = null) => {
      const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
      const rects = [];
      for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (before && !(node.compareDocumentPosition(before) & Node.DOCUMENT_POSITION_FOLLOWING)) break;
        if (!node.textContent.trim() || node.parentElement.closest('.guavajam-icon-fallback, svg, [hidden]')) continue;
        const range = document.createRange();
        range.selectNodeContents(node);
        rects.push(...[...range.getClientRects()].filter(r => r.width > 0 && r.height > 0));
      }
      return rects;
    };
    const check = (name, icon, line, fontSize, extra = 0, inline = false) => {
      if (!visible(icon) || !line) return;
      const rect = icon.getBoundingClientRect();
      // At enlarged sizes adjacent lines' glyph/viewport boxes can overlap.
      // An icon whose center is outside the last text line wrapped separately.
      if (inline && (center(rect) <= line.top || center(rect) >= line.bottom)) return;
      const delta = Math.abs(center(rect) - center(line));
      // Font metrics and text rectangles vary across browser engines.
      const limit = Math.max(1.5, fontSize * .10) + extra;
      if (delta > limit) failures.push({name, delta, limit, icon: icon.parentElement.outerHTML.slice(0, 240), lineTop: line.top, lineBottom: line.bottom, iconTop: rect.top, iconBottom: rect.bottom});
    };
    for (const pair of document.querySelectorAll('.guavajam-icon-label')) {
      if (!visible(pair) || getComputedStyle(pair).display !== 'inline-flex') continue;
      const control = pair.querySelector(':scope > .guavajam-icon-control');
      const label = pair.querySelector(':scope > .guavajam-link-label');
      if (!visible(control) || !visible(label)) continue;
      const style = getComputedStyle(label), rects = textRects(label);
      if (getComputedStyle(pair).alignItems !== 'center' || getComputedStyle(control).alignSelf !== 'flex-start')
        failures.push({name: 'first-line icon-label alignment'});
      const lineHeight = parseFloat(style.lineHeight);
      const wrapped = rects.length > 1 && rects.at(-1).top > rects[0].top + 1;
      // Preserve the existing minimum target even for short text lines.
      const extra = wrapped && Number.isFinite(lineHeight) ?
        Math.max(0, (control.getBoundingClientRect().height - lineHeight) / 2) : 0;
      check('leading caption', control.querySelector('svg'), rects[0], parseFloat(style.fontSize), extra);
    }
    for (const heading of document.querySelectorAll('.guavajam-edition :is(h2,h3,h4,h5,h6)')) {
      const controls = [...heading.querySelectorAll(':scope > :is(.guavajam-permalink,.guavajam-passage-cite)')];
      if (!controls.length || !visible(heading)) continue;
      const font = getComputedStyle(heading).fontSize;
      const line = textRects(heading, controls[0]).at(-1);
      for (const control of controls.filter(visible)) {
        if (getComputedStyle(control).fontSize !== font)
          failures.push({name: 'inline control uses surrounding font metrics'});
        check('trailing heading control', control.querySelector('svg'), line, parseFloat(font), 0, true);
      }
    }
    if (!matchMedia('print').matches) for (const header of document.querySelectorAll('.guavajam-list-header')) {
      if (!visible(header)) continue;
      const heading = header.querySelector('h2');
      if (!visible(heading)) continue;
      if (getComputedStyle(header).alignItems !== 'center') failures.push({name: 'shared heading center'});
      const y = center(heading.getBoundingClientRect());
      for (const child of header.querySelectorAll('.guavajam-search-toggle-slot svg, .guavajam-search-spinner, .guavajam-search-cancel-slot svg, .guavajam-feed-link svg, #guavajam-search-status')) {
        if (!visible(child)) continue;
        const box = child.getBoundingClientRect(), headingBox = heading.getBoundingClientRect();
        const group = child.closest('.guavajam-list-status');
        const centerY = group && getComputedStyle(group).display !== 'contents' ?
          center(group.getBoundingClientRect()) : y;
        const delta = Math.abs(center(box) - centerY);
        // The count/feed group may occupy its own row; at extreme zoom
        // even the leading controls may require more than one flex line.
        if (delta > 1 && (group || (box.top < headingBox.bottom && box.bottom > headingBox.top)))
          failures.push({name: 'shared heading feedback/control axis', delta});
      }
    }
    return failures;
  });
  assert.deepEqual(failures, [], 'icons align to their own text line and shared heading axis');
}

export async function readerDetailLayout(page) {
  const report=await page.evaluate(()=>{
    const failures=[];
    // Measure artwork-to-caption distance, including any accidental HTML spaces.
    for (const n of document.querySelectorAll('.guavajam-icon-label,.guavajam-text-link,.guavajam-contents-entry,.guavajam-disclosure-summary')) {
      if (!n.getClientRects().length) continue;
      const a=n.querySelector('.guavajam-icon-control,.guavajam-contents-link,.guavajam-disclosure-arrow');
      if (!a) continue;
      const svg=[...a.querySelectorAll('svg')].at(-1), caption=n.querySelector('.guavajam-link-label,.guavajam-disclosure-label');
      const range=document.createRange();
      if(caption) range.selectNodeContents(caption);
      else {range.setStartAfter(a);range.setEnd(n,n.childNodes.length);}
      const b=range.getClientRects()[0],s=svg.getBoundingClientRect();
      if(!b || b.left<s.right || b.top>=s.bottom || b.bottom<=s.top) continue; // Prose may wrap.
      const expected=parseFloat(getComputedStyle(a).fontSize)*(n.matches('.guavajam-text-link') ? .2 : .3);
      if(Math.abs(b.left-s.right-expected)>.8) failures.push({kind:n.className,gap:b.left-s.right,expected});
    }
    const field=document.querySelector('#guavajam-search input[name=q]');
    if(field?.getClientRects().length) {
      const x=field.getBoundingClientRect().left;
      for(const a of document.querySelectorAll('.guavajam-disclosure-summary > .guavajam-disclosure-arrow')) {
        if(a.getClientRects().length && Math.abs(a.querySelector('svg').getBoundingClientRect().left-x)>.8)
          failures.push({kind:'disclosure alignment'});
      }
    }
    const search=document.querySelector('.guavajam-index-search');
    const header=document.querySelector('.guavajam-list-header');
    if(header) {
      const rule=header.parentElement.querySelector('.guavajam-list-divider');
      if(!rule || (!rule.hidden && rule.getBoundingClientRect().top<header.getBoundingClientRect().bottom))
        failures.push({kind:'rule below heading and controls'});
      if(search) {
        const toggle=header.querySelector('#guavajam-search-toggle'), spinner=header.querySelector('.guavajam-search-progress');
        const heading=header.querySelector('h2'), total=header.querySelector('#guavajam-search-status');
        const lane=header.querySelector('.guavajam-list-count');
        const cancel=header.querySelector('.guavajam-search-cancel-slot');
        if(!toggle || !toggle.querySelector('svg.guavajam-icon-search') || !spinner ||
           spinner.previousElementSibling!==heading || !cancel || spinner.nextElementSibling!==cancel ||
           !lane || !total || cancel.parentElement!==header.querySelector('.guavajam-list-identity') ||
           lane.parentElement!==header.querySelector('.guavajam-list-status') || total.parentElement!==lane ||
           !cancel.querySelector('#guavajam-search-cancel.guavajam-page-control') ||
           !header.contains(toggle) || (!search.hidden &&
           (search.getBoundingClientRect().top<header.getBoundingClientRect().bottom ||
            (!rule.hidden && search.getBoundingClientRect().bottom>rule.getBoundingClientRect().top))))
          failures.push({kind:'heading search and stable shared spinner'});
        if(toggle && toggle.getAttribute('aria-expanded')!==String(!search.hidden))
          failures.push({kind:'search expanded state'});
        if(document.querySelectorAll('.guavajam-search-spinner').length!==1)
          failures.push({kind:'one shared search spinner'});
      }
    }
    for(const code of document.querySelectorAll('.guavajam-citation-source code')) {
      const color=getComputedStyle(code).backgroundColor;
      // Forced colors may substitute Canvas RGB while preserving zero opacity.
      if(color!=='transparent' && !/^rgba\([^)]*,\s*0\)$/.test(color))
        failures.push({kind:'citation code background'});
    }
    const rule=document.createElement('span');rule.style.color='var(--guavajam-rule)';document.body.append(rule);
    const color=getComputedStyle(rule).color;rule.remove();
    for(const n of document.querySelectorAll('hr,.guavajam-navigation,.guavajam-record-list > li,footer'))
      if(getComputedStyle(n).borderTopStyle==='solid' && getComputedStyle(n).borderTopColor!==color ||
         getComputedStyle(n).borderBottomStyle==='solid' && getComputedStyle(n).borderBottomColor!==color)
        failures.push({kind:'decorative rule color'});
    return failures;
  });
  assert.deepEqual(report,[],'reader icons share a compact gap; disclosure edges, rules, and citation identities stay consistent');
}

// Click the painted arrow area; its native hit target is the summary, not
// its decorative descendant. This also witnesses the arrow-only pointer policy.
export async function clickDisclosureArrow(page, {summary = page.locator('.guavajam-disclosure-summary'), touch = false} = {}) {
  await summary.scrollIntoViewIfNeeded();
  const arrow = summary.locator('.guavajam-disclosure-arrow'), box = await arrow.boundingBox();
  assert(box);
  const point = {x: box.x + box.width / 2, y: box.y + box.height / 2};
  assert(await summary.evaluate((node, p) => document.elementFromPoint(p.x, p.y) === node, point),
    'the native summary owns its arrow-sized pointer target');
  if (touch) await page.touchscreen.tap(point.x, point.y);
  else await page.mouse.click(point.x, point.y);
}

// Witness the native reader reveal in a fresh document. Leave it in the
// requested state so callers can still qualify all the original link contracts.
export async function publicationMetadataDisclosure(page, {leaveOpen = false} = {}) {
  const disclosure = page.locator('.guavajam-reader-metadata > details.guavajam-metadata-disclosure');
  assert.equal(await disclosure.count(), 1);
  const summary = disclosure.locator(':scope > summary');
  const arrow = summary.locator('.guavajam-disclosure-arrow');
  const label = summary.locator('.guavajam-disclosure-label');
  assert.equal(await label.textContent(), 'Publication metadata');
  assert.equal(await arrow.locator('svg.guavajam-icon-chevron-right[aria-hidden=true][focusable=false]').count(), 1);
  assert.equal(await disclosure.evaluate(n => n.open), false, 'publication context starts closed');
  assert.deepEqual(await disclosure.locator(':scope > section > h2').allTextContents(), ['Language', 'Provenance', 'Rights', 'Locators']);
  assert(await disclosure.evaluate(n => {
    const header = n.parentElement, declared = header.querySelector(':scope > .guavajam-declared-metadata');
    return n === header.lastElementChild && header.firstElementChild.matches('dl.guavajam-metadata-fields') &&
      (!declared || (declared.previousElementSibling === header.firstElementChild && declared.nextElementSibling === n)) &&
      !n.querySelector('.guavajam-declared-metadata') && document.scripts.length === 0;
  }), 'introductory and declared facts stay outside the publication reveal');
  await summary.scrollIntoViewIfNeeded();
  const bounds = await label.boundingBox();
  await page.mouse.click(bounds.x + bounds.width / 2, bounds.y + bounds.height / 2);
  assert.equal(await disclosure.evaluate(n => n.open), false, 'caption is not a pointer target');
  await clickDisclosureArrow(page, {summary});
  assert.equal(await disclosure.evaluate(n => n.open), true);
  await page.keyboard.press('Tab');
  assert(await disclosure.evaluate(n => n.contains(document.activeElement) && document.activeElement.matches('a[href]')),
    'Tab leaves a pointer-activated summary for its first resource link');
  for (const branch of ['Language', 'Provenance', 'Rights', 'Locators'])
    assert.equal(await disclosure.getByRole('heading', {name: branch, exact: true}).count(), 1);
  await readerMetadataRails(page);
  const introductoryLabels = await page.locator('.guavajam-reader-metadata > dl > .guavajam-metadata-field > dt').allTextContents();
  assert(!introductoryLabels.includes('Language'), 'publication language belongs inside the shared reveal');
  const groups = disclosure.locator('.guavajam-metadata-locator-group');
  const groupNames = await groups.locator(':scope > h3').allTextContents();
  assert.equal(new Set(groupNames).size, groupNames.length, 'each locator kind has one heading');
  for (const group of await groups.all()) {
    assert(['Tags', 'Subjects'].includes(await group.locator(':scope > h3').textContent()));
    assert.equal(await group.locator(':scope > ul[role=list]').count(), 1);
    assert.equal(await group.locator(':scope > ul > li').count(), await group.locator('.guavajam-metadata-value').count());
  }
  assert.equal(await disclosure.locator('.guavajam-metadata-locators :is(h1,h2,h3,h4,h5,h6)').count(),0);
  for (const value of await disclosure.locator('.guavajam-metadata-value').all()) {
    assert(await value.evaluate(n => {
      const css=getComputedStyle(n), ordinary=getComputedStyle(document.querySelector('.guavajam-metadata-field dd'));
      return Number(css.fontWeight)===400 && css.fontSize===ordinary.fontSize && css.lineHeight===ordinary.lineHeight;
    }), 'subject and tag values use ordinary metadata typography');
  }
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await summary.focus(); await page.keyboard.press('Enter');
  assert.equal(await disclosure.evaluate(n => n.open), false);
  await page.keyboard.press('Tab');
  assert(await disclosure.evaluate(n => !n.contains(document.activeElement)), 'closed publication links are skipped in the tab order');
  await summary.focus(); await page.keyboard.press('Space');
  assert.equal(await disclosure.evaluate(n => n.open), true);
  await page.keyboard.press('Tab');
  assert(await disclosure.evaluate(n => n.contains(document.activeElement) && document.activeElement.matches('a[href]')),
    'opened publication links retain their native tab order');
  if (!leaveOpen) {
    await summary.focus(); await page.keyboard.press('Space');
    assert.equal(await disclosure.evaluate(n => n.open), false);
  }
  // The tab-order witness must not pre-emphasize later hover checks.
  await page.mouse.move(0, 0);
  await summary.focus();
}

// Shared geometry, typography and affordances, not merely equal filter heights.
export async function filterControlParity(page) {
  const report=await page.locator('#guavajam-search').evaluate(form => {
    const visible=n=>n.getClientRects().length && getComputedStyle(n).visibility!=='hidden';
    const measure=n=>{
      const css=getComputedStyle(n), box=n.getBoundingClientRect();
      return {tag:n.tagName, name:n.getAttribute('name')||n.className||n.tagName, height:box.height,
        font:css.fontFamily, size:css.fontSize, line:css.lineHeight, weight:css.fontWeight,
        radius:css.borderTopLeftRadius, border:css.borderTopWidth, borderColor:css.borderTopColor,
        background:css.backgroundColor, inset:parseFloat(css.paddingInlineStart)};
    };
    const controls=[...form.querySelectorAll('.guavajam-query-field > input, .guavajam-search-submit > button, .guavajam-select-shell > select, .guavajam-date-range input[type="date"], .sp-trigger-group, .guavajam-picker-placeholder')].filter(visible);
    const frames=controls.map(measure);
    const forced=matchMedia('(forced-colors: active)').matches;
    const errors=[];
    for(const select of form.querySelectorAll('.guavajam-select-shell > select')) {
      if(!visible(select)) continue;
      const arrow=select.nextElementSibling;
      if(!arrow?.matches('.guavajam-choice-chevron[aria-hidden="true"]') ||
        !arrow.querySelector('.guavajam-icon-chevron-right') ||
        getComputedStyle(arrow).pointerEvents!=='none' ||
        (forced ? visible(arrow) || getComputedStyle(select).appearance!=='auto' :
          !visible(arrow) || getComputedStyle(select).appearance!=='none'))
        errors.push('native select disclosure: '+select.name);
    }
    for(const opener of form.querySelectorAll('.sp-trigger, .guavajam-picker-placeholder')) {
      if(!visible(opener)) continue;
      const arrow=opener.querySelector(':scope > .guavajam-choice-chevron');
      if(!arrow || !visible(arrow) || !arrow.querySelector('.guavajam-icon-chevron-right') ||
        opener.querySelector(':scope > svg')) errors.push('picker disclosure: '+opener.textContent);
    }
    const popups=[...form.querySelectorAll('.sp-search, .sp-view, .sp-done')].filter(visible).map(measure);
    const inset=.6*parseFloat(getComputedStyle(document.documentElement).fontSize);
    for(const node of controls) {
      const inner=node.matches('.sp-trigger-group') ? node.querySelector('.sp-trigger') : node;
      if(Math.abs(parseFloat(getComputedStyle(inner).paddingInlineStart)-inset)>.5)
        errors.push('shared text inset: '+inner.className);
    }
    for(const box of popups) if(Math.abs(box.inset-inset)>.5) errors.push('popup text inset: '+box.name);
    if(form.querySelector('.guavajam-date-range label svg')) errors.push('duplicate date label artwork');
    if(document.documentElement.scrollWidth>innerWidth+1) errors.push('document overflow');
    return {frames,popups,forced,errors};
  });
  assert(report.frames.length>=3, 'query, submit and select must be present: '+JSON.stringify(report));
  const reference=report.frames[0];
  assert(reference.height>=46 && parseFloat(reference.size)>=16);
  for(const box of [...report.frames,...report.popups]) {
    for(const key of ['font','size','line','weight','radius','border']) {
      // A restored native select may use its system line height in forced
      // colors. Keep that affordance rather than enforcing cosmetic parity.
      if(report.forced && box.tag==='SELECT' && key==='line') continue;
      assert.equal(box[key],reference[key], 'shared '+key+': '+JSON.stringify(box));
    }
    assert.equal(box.radius,'0px');
    assert.equal(box.border,'1px');
    assert(box.height>=reference.height-.5, 'shared minimum height: '+JSON.stringify(box));
  }
  for(const box of report.frames) {
    assert(Math.abs(box.height-reference.height)<1,
      'matching outer field heights: '+JSON.stringify(report.frames));
    if(!report.forced) {
      assert.equal(box.background,reference.background,'outer fields share reading paper');
      assert.equal(box.borderColor,reference.borderColor,'outer fields share the same border');
    }
  }
  assert.deepEqual(report.errors,[]);
}

// Rails are structural, not a general decoration for metadata.
export async function readerMetadataRails(page) {
  const report = await page.locator('.guavajam-reader-metadata').evaluate(header => {
    const left = header.getBoundingClientRect().left, failures = [];
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize);
    const step = matchMedia('screen and (max-width: 36rem)').matches
      ? Math.min(rem, Math.max(rem / 2, innerWidth * .025)) : rem;
    const flat = [...header.querySelectorAll('.guavajam-metadata-fields, .guavajam-metadata-leaf')];
    for (const node of flat) {
      const css = getComputedStyle(node);
      const nested = node.matches('.guavajam-metadata-leaf > .guavajam-metadata-fields');
      const list = node.closest('.guavajam-metadata-locators');
      const expectedLeft = list ? list.getBoundingClientRect().left + parseFloat(getComputedStyle(list).paddingInlineStart) : left;
      const expectedBorder = nested ? 2 : 0;
      const expectedPadding = nested ? step : 0;
      if (parseFloat(css.borderInlineStartWidth) !== expectedBorder ||
          Math.abs(parseFloat(css.paddingInlineStart) - expectedPadding) > .1 ||
          Math.abs(node.getBoundingClientRect().left - expectedLeft) > 1)
        failures.push({class: node.className, nested, border: css.borderInlineStartWidth,
          padding: css.paddingInlineStart, x: node.getBoundingClientRect().left, left: expectedLeft});
    }
    return failures;
  });
  assert.deepEqual(report, [], 'only nested subject details retain a rail and inset');
}

export async function publicationMetadataPrint(page) {
  const disclosure = page.locator('.guavajam-reader-metadata > details.guavajam-metadata-disclosure');
  if (!await disclosure.count()) return;
  const supports = await page.evaluate(() => CSS.supports('selector(::details-content)'));
  if (!supports) {
    // Legacy engines can print the native disclosure open.
    await disclosure.evaluate(n => { n.open = true; });
    return;
  }
  const geometry = () => disclosure.evaluate(n => {
    const r = n.getBoundingClientRect();
    return {height: r.height, summary: getComputedStyle(n.firstElementChild).display,
      content: getComputedStyle(n, '::details-content').contentVisibility,
      branches: [...n.querySelectorAll(':scope > section')].map(section => {
        const b = section.getBoundingClientRect(); return [b.top - r.top, b.height];
      })};
  });
  await disclosure.evaluate(n => { n.open = false; });
  const closed = await geometry();
  assert.equal(closed.summary, 'none'); assert.equal(closed.content, 'visible');
  assert(closed.branches.every(([top, height]) => height > 0 && top >= -1 && top + height <= closed.height + 1));
  await disclosure.evaluate(n => { n.open = true; });
  const open = await geometry();
  assert.deepEqual(closed, open, 'print layout is independent of the native reveal state');
  await disclosure.evaluate(n => { n.open = false; });
}

export async function navigationCues(page) {
  await readerDetailLayout(page);
  await textLinkCues(page);
  const menu = page.locator('.guavajam-version-menu');
  if (await menu.count()) {
    const supporting = await menu.getAttribute('aria-label') === 'Document links';
    assert.equal(await menu.getAttribute('aria-label'), supporting ? 'Document links' : 'Version links');
    const stem = await page.evaluate(() => location.pathname.split('/').at(-1).replace(/\.html$/, ''));
    const tools = supporting
      ? [[stem + '.contents.html','list-tree','Contents']]
      : [['contents.html','list-tree','Contents'],['documents.html','files','Documents'],
         ['search.html','search','Search']];
    // Each document has its own tools; source downloads belong to provenance.
    assert.equal(await menu.locator('a').count(), tools.length);
    assert.equal(await menu.locator('a[download]').count(), 0);
    for (const [href,name,label] of tools) {
      const link=menu.locator('a[href="'+href+'"]');
      assert.equal(await link.locator('svg.guavajam-icon-'+name+'[aria-hidden=true][focusable=false]').count(),1);
      assert.equal(await link.getAttribute('aria-label'),label);
      assert.equal((await link.textContent()).trim(),'Link');
    }
  }
  for (const summary of await page.locator('.guavajam-disclosure-summary:visible').all()) {
    assert.equal(await summary.locator('.guavajam-disclosure-arrow > svg.guavajam-icon-chevron-right[aria-hidden=true][focusable=false]').count(),1);
    const disclosure=summary.locator('..'), before=await disclosure.evaluate(n=>n.open);
    const caption=await summary.locator('.guavajam-disclosure-label').boundingBox();
    await page.mouse.click(caption.x+caption.width/2,caption.y+caption.height/2);
    assert.equal(await disclosure.evaluate(n=>n.open),before,'disclosure text never toggles the control');
  }
  for (const label of await page.locator('.guavajam-icon-label:visible').all()) {
    assert(await label.evaluate(n=>{
      const a=n.querySelector('a'), text=n.querySelector('.guavajam-link-label');
      const expected=n.closest('.guavajam-excerpt-label') || document.body;
      return !a.contains(text) && getComputedStyle(text).color===getComputedStyle(expected).color &&
        getComputedStyle(n).borderBottomStyle==='none';
    }),'only the leading icon links; adjacent text uses normal foreground');
  }
  for (const note of await page.locator('a.footnote-ref,a[role=doc-noteref]').all()) {
    assert.equal(await note.locator('svg').count(),0,'footnote superscripts retain their native appearance');
    assert.equal(await note.locator('sup').count(),1);
  }
  for (const back of await page.locator('a.footnote-back,a[role=doc-backlink]').all())
    assert.equal(await back.locator('svg').count(),0,'footnote return links retain their native glyph');
  for (const facet of await page.locator('.guavajam-facet:visible').all()) {
    assert(await facet.evaluate(n=>{
      const type=n.querySelector('.guavajam-facet-type'), button=n.querySelector('button'), value=n.querySelector('.guavajam-facet-value');
      const ink=getComputedStyle(document.body).color;
      const probe=document.createElement('span');probe.style.color='var(--guavajam-muted)';n.append(probe);
      const muted=getComputedStyle(probe).color;probe.remove();
      return getComputedStyle(value).color===ink && (button ?
        ['Tag','Subject'].includes(button.textContent.trim()) && !button.contains(value) :
        getComputedStyle(type).color===muted);
    }),'only active facet type words emphasize filtering; inactive TAG/SUBJECT use muted ink');
  }
  for (const quote of await page.locator('svg.guavajam-icon-quote:visible').all())
    assert(await quote.evaluate(n=>getComputedStyle(n).fill===getComputedStyle(n).color && getComputedStyle(n).stroke==='none'),
      'citation controls use the filled pinned quote silhouette');
  for (const heading of await page.locator('.guavajam-edition :is(h2,h3,h4,h5,h6)[id]').all()) {
    if (await heading.locator(':scope > .guavajam-permalink').count())
      assert(await heading.evaluate(n=>{
        const link=n.querySelector(':scope > .guavajam-permalink'),range=document.createRange();
        range.setStart(n,0);range.setEndBefore(link);
        return range.toString().trim().length>0 && n.lastElementChild.matches('.guavajam-permalink,.guavajam-passage-cite');
      }),'source heading text precedes its permalink and citation controls');
  }
  for (const control of await page.locator('#guavajam-search-prev:visible,#guavajam-search-next:visible').all()) {
    assert(await control.evaluate(n=>getComputedStyle(n).borderWidth==='0px'&&parseFloat(getComputedStyle(n).padding)===0),
      'search paging arrows have no button border or text-sized padding');
  }
}

export async function keyboardControls(page) {
  await iconLinkFallbacks(page);
  await navigationCues(page);
  await listControlLayout(page);
  const count = await page.evaluate(() => {
    const visible = [...document.querySelectorAll('a[href],button,input,select,textarea,summary,[tabindex]')]
      .filter(n => !n.disabled && n.getClientRects().length && getComputedStyle(n).visibility !== 'hidden')
      .filter(n => {
        for (let p = n.parentElement; p; p = p.parentElement) {
          if (p.matches('details:not([open])') && !p.querySelector(':scope > summary')?.contains(n)) return false;
        }
        return true;
      });
    for (const n of visible) {
      if (n.matches('a[href]:not([aria-hidden=true]),button,input,select,textarea,summary') && n.tabIndex < 0)
        throw Error('Interactive control missing from Tab order: ' + (n.getAttribute('aria-label') || n.textContent));
    }
    const controls = visible.filter(n => n.tabIndex >= 0).filter(n => {
      if (!n.matches('input[type=radio]') || !n.name) return true;
      // A native named radio group is one Tab stop. Arrow keys reach its
      // remaining choices; their semantics are checked by the scope journey.
      const group = visible.filter(other => other.matches('input[type=radio]') &&
        other.name === n.name && other.form === n.form);
      return n === (group.find(other => other.checked) || group[0]);
    });
    if (controls.some(n => n.tabIndex > 0)) throw Error('Positive tabindex changes the reading order');
    controls.forEach((n, index) => n.setAttribute('data-keyboard-test', index));
    // A caption click may leave body active with a later sequential starting
    // point. Force a focus transition before auditing from the document start.
    document.activeElement?.blur();
    document.body.tabIndex = -1; document.body.focus();
    return controls.length;
  });
  const seen = new Set();
  for (let step = 0, dateSegments = 0; step < count;) {
    await page.keyboard.press('Tab');
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const state = await page.evaluate(() => {
      const n = document.activeElement;
      const style = getComputedStyle(n), box = n.getBoundingClientRect();
      const ring = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
      const clipped = [];
      for (let p = n.parentElement; p && p !== document.body; p = p.parentElement) {
        const css = getComputedStyle(p), bounds = p.getBoundingClientRect();
        if (css.overflowX !== 'visible' && (box.left - ring < bounds.left - 1 || box.right + ring > bounds.right + 1)) clipped.push({class:p.className, box:[box.left,box.top,box.right,box.bottom], bounds:[bounds.left,bounds.top,bounds.right,bounds.bottom], overflow:[css.overflowX,css.overflowY], pannable:p.tabIndex>=0 && p.scrollWidth>p.clientWidth, axis:'x'});
        if (css.overflowY !== 'visible' && (box.top - ring < bounds.top - 1 || box.bottom + ring > bounds.bottom + 1)) clipped.push({class:p.className, box:[box.left,box.top,box.right,box.bottom], bounds:[bounds.left,bounds.top,bounds.right,bounds.bottom], overflow:[css.overflowX,css.overflowY], axis:'y'});
      }
      return {index: n.getAttribute('data-keyboard-test'), tag: n.tagName, type: n.type, name: n.name, id: n.id, label: n.getAttribute('aria-label') || n.textContent.slice(0, 60),
        visible: n.matches(':focus-visible') || n.matches('input[type=date]:focus-within'), width: parseFloat(style.outlineWidth), offset: parseFloat(style.outlineOffset),
        clipped, boxWidth: box.width, viewport: innerWidth};
    });
    // Native date controls expose several editable segments under the same
    // DOM input. Each segment must retain the full focus/containment checks;
    // subsequent DOM controls must still be reached in document order.
    const dateSegment = state.type === 'date' && state.index === String(step - 1);
    dateSegments = dateSegment ? dateSegments + 1 : 0;
    assert(dateSegments <= 3, 'Native date entry did not advance: ' + JSON.stringify(state));
    assert(state.index !== null && (!seen.has(state.index) || dateSegment), `Tab ${step + 1}/${count} failed to reach each control: ${JSON.stringify(state)}`);
    assert.equal(state.index, String(dateSegment ? step - 1 : step), `Tab order differs from document order: ${JSON.stringify(state)}`);
    assert(state.visible && state.width >= 2 && state.offset >= 3, `Focus needs breathing room: ${JSON.stringify(state)}`);
    // An unbroken title may exceed its scroll viewport. Its explicit tab stop
    // remains keyboard-pannable; every control that fits must show its full ring.
    const clipped = state.clipped.filter(c => !(c.axis === 'x' && c.pannable &&
      state.boxWidth + 12 > c.bounds[2] - c.bounds[0]));
    assert.deepEqual(clipped, [], `Clipped focus ring: ${JSON.stringify(state)}`);
    const overflow=await page.evaluate(()=>({
      width:document.documentElement.scrollWidth,viewport:innerWidth,
      focus:{tag:document.activeElement.tagName,classes:document.activeElement.className,id:document.activeElement.id},
      outside:[...document.querySelectorAll('body *')].filter(n=>n.getClientRects().length).map(n=>({n,b:n.getBoundingClientRect()}))
        .filter(({b})=>b.right>innerWidth+1).slice(0,8).map(({n,b})=>({tag:n.tagName,classes:n.className?.baseVal??n.className,right:b.right}))
    }));
    assert(overflow.width <= overflow.viewport + 1, 'Keyboard focus must keep the page horizontally contained: '+JSON.stringify(overflow));
    seen.add(state.index);
    if (!dateSegment) step++;
  }
  assert.equal(seen.size, count);
  return count;
}

export async function hoverControls(page) {
  for (const selector of ['.guavajam-passage-cite', '.guavajam-citation > a', '.guavajam-record-link',
    '#guavajam-search-toggle', '#guavajam-search-download', '.guavajam-disclosure-arrow', '.guavajam-message-detail > summary', '#guavajam-search button:not(:disabled)']) {
    const target = page.locator(selector).first();
    if (!await target.isVisible()) continue;
    await target.scrollIntoViewIfNeeded();
    await page.evaluate(() => document.activeElement?.blur());
    await page.mouse.move(0, 0);
    const paint = async () => target.evaluate(n => {
      const s = getComputedStyle(n), label = getComputedStyle(n.querySelector('span') || n);
      return [s.color, s.backgroundColor, s.boxShadow, label.textDecorationLine, label.textDecorationThickness, s.outlineStyle, s.outlineWidth];
    });
    if (selector === '.guavajam-passage-cite') {
      assert.equal(await target.locator('svg.guavajam-icon-file-json[aria-hidden=true]').count(), 1);
      if(await target.evaluate(n=>!!n.closest('.guavajam-media-linkline'))){
        assert.match(await target.getAttribute('aria-label'), /^Cite (video|audio|transcript|image|description|code) \(download JSON\)$/);
        assert.equal(await target.textContent(),(await target.getAttribute('aria-label')).replace(' (download JSON)',''));
      }else{
        assert.match(await target.getAttribute('aria-label'), /^Download passage citation \(JSON\): /);
        assert.equal(await target.textContent(), 'Cite');
        assert(await target.evaluate(n => Number(getComputedStyle(n).fontWeight) >= 600));
      }
    }
    const before = await paint();
    if (selector === '.guavajam-disclosure-arrow') {
      const b = await target.boundingBox();
      await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    } else await target.hover();
    const after = await paint();
    // Forced colors belong to the user/UA, which may map link and hover ink
    // to the same system color. Keep its palette and test keyboard focus too.
    if (await page.evaluate(() => matchMedia('(forced-colors: active)').matches)) {
      assert.notEqual(await target.evaluate(n => getComputedStyle(n).getPropertyValue('forced-color-adjust')), 'none',
        'Keep system colors under browser control, including engines without this CSS property');
    } else {
      assert.notEqual(after[0], before[0], `Hover brightens the foreground: ${selector}`);
    }
    assert.deepEqual(after.slice(1), before.slice(1), `Hover changes only the foreground: ${selector}`);
    assert(await target.evaluate(n => {
      const b = n.getBoundingClientRect(), hit = document.elementFromPoint(b.x + b.width / 2, b.y + b.height / 2);
      return hit === n || n.contains(hit) ||
        (n.matches('.guavajam-disclosure-arrow') && hit === n.parentElement);
    }), `Overlapping hit target: ${selector}`);
  }
}

export async function instrumentSearch(page) {
  await page.addInitScript(() => {
    window.guavajamSearchRequests = 0;
    const NativeWorker = window.Worker;
    window.Worker = class extends NativeWorker {
      postMessage(data, ...args) {
        if (data.action === 'search') window.guavajamSearchRequests++;
        return super.postMessage(data, ...args);
      }
    };
  });
}

export async function openSearchFilters(page) {
  const requests = await page.evaluate(() => window.guavajamSearchRequests);
  const toggle = page.locator('.guavajam-search-filters > summary');
  await toggle.focus(); await toggle.press('Enter');
  assert(await page.locator('.guavajam-search-filters').evaluate(n => n.open));
  assert(await toggle.evaluate(n => n === document.activeElement));
  assert.equal(await page.evaluate(() => window.guavajamSearchRequests), requests,
    'opening filters is a native disclosure, never a database query');
  assert(await page.locator('select[name=sort]').isVisible());
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
}

export async function searchFeedbackGeometry(page, initial = false) {
  await page.locator('#guavajam-search-toggle').waitFor({state: 'visible'});
  return page.evaluate(initial => {
    const bounds = n => {
      const r = n.getBoundingClientRect();
      // Compare document coordinates: native keyboard scrolling can change
      // the viewport without moving any layout box or the reserved slot.
      const values = {x: r.x + scrollX, y: r.y + scrollY, width: r.width, height: r.height};
      return Object.fromEntries(Object.entries(values).map(([key, value]) => [key, Math.round(value * 10) / 10]));
    };
    const state = {toggle: bounds(document.querySelector('#guavajam-search-toggle')),
      heading: bounds(document.querySelector('#guavajam-works-heading')),
      total: bounds(document.querySelector('#guavajam-search-status')),
      spinnerSlot: bounds(document.querySelector('#guavajam-search-spinner').parentElement)};
    if (!initial) state.button = bounds(document.querySelector('#guavajam-search button[type=submit]'));
    return state;
  }, initial);
}

// Compare the actual title descendants, not just the heading's CSS. A browser
// may size the text independently of the leading icon. A shared-prefix probe
// compares text geometry across different lengths and highlighted matches.
export async function recordTitleTypography(page, {stress = false} = {}) {
  const list = page.locator('.guavajam-record-list:visible').first();
  if (!await list.count()) return;
  const report = await list.evaluate(async (list, stress) => {
    const headings = () => [...list.querySelectorAll(':scope > li > article > h3')];
    const expected = 1.25 * parseFloat(getComputedStyle(document.documentElement).fontSize);
    const check = () => headings().flatMap(heading => {
      const nodes = [heading, ...heading.querySelectorAll('.guavajam-link-label, .guavajam-link-label mark')];
      return nodes.flatMap(node => {
        const css = getComputedStyle(node);
        return Math.abs(parseFloat(css.fontSize) - expected) > .05 ?
          [{title: heading.textContent.slice(0, 100), tag: node.tagName, size: css.fontSize, expected}] : [];
      });
    });
    const failures = check();
    const template = headings()[0];
    if (!stress || !template?.querySelector('.guavajam-link-label')) return {failures, probes: []};
    const word = 'Environment';
    const probes = [];
    const appended = [];
    try {
      for (const suffix of ['', ' and its reproduction settings', ' ' + 'documentation '.repeat(60)]) {
        for (const marked of [false, true]) {
          const li = document.createElement('li'), article = document.createElement('article');
          const heading = template.cloneNode(true);
          const label = heading.querySelector('.guavajam-link-label');
          const first = document.createTextNode(word);
          if (marked) {
            const mark = document.createElement('mark');
            mark.append(first); label.replaceChildren(mark);
          } else label.replaceChildren(first);
          label.append(document.createTextNode(suffix));
          const link = heading.querySelector('a');
          link.setAttribute('aria-label', word + suffix); link.title = word + suffix;
          article.append(heading); li.append(article); list.append(li); appended.push(li);
          probes.push({first, heading, label, marked, length: (word + suffix).length});
        }
      }
      // Let the engine lay out the new titles before measuring the same word
      // in every label. Computed font-size alone can miss text inflation.
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
      const geometry = probes.map(({first, heading, label, marked, length}) => {
        const range = document.createRange();
        range.selectNodeContents(first);
        const box = range.getBoundingClientRect();
        const icon = heading.querySelector('a svg').getBoundingClientRect();
        return {marked, length, width: box.width, height: box.height,
          fontSize: getComputedStyle(label).fontSize, iconWidth: icon.width, iconHeight: icon.height,
          overflow: heading.scrollWidth > heading.clientWidth,
          wrapped: label.getBoundingClientRect().height > parseFloat(getComputedStyle(label).lineHeight) + 1};
      });
      return {failures: [...failures, ...check()], probes: geometry};
    } finally {
      for (const li of appended) li.remove();
    }
  }, stress);
  assert.deepEqual(report.failures, [], 'all record headings, captions and marked title fragments use the shared 1.25rem size');
  if (report.probes.length) {
    const reference = report.probes[0];
    assert(report.probes.some(probe => probe.overflow || probe.wrapped), 'the typography probe exercises a long title');
    for (const probe of report.probes) {
      for (const dimension of ['width', 'height', 'iconWidth', 'iconHeight'])
        assert(Math.abs(probe[dimension] - reference[dimension]) < 1,
          'title length and match highlighting must not change the same word or link icon geometry: ' + JSON.stringify(report.probes));
    }
  }
}

// A text hit is useful only when the reader can see why it matched. This is
// shared by Works, Versions, Documents and Passages, including historical hits.
export async function searchEvidence(page) {
  await recordTitleTypography(page);
  await textLinkCues(page);
  await iconTextAlignment(page);
  for(const label of await page.locator('.guavajam-excerpt-label:visible').all()) {
    if((await label.textContent()).trim()!=='LinkDocument text match') continue;
    const href=await label.locator('a').getAttribute('href');
    assert(new URL(href,page.url()).hash.length>1,'document-body evidence links to a passage or native text directive');
  }
  for (const row of await page.locator('#guavajam-search-results > li').all()) {
    if (await page.locator('form[data-directory=documents]').count()) {
      assert(await row.locator('h3 mark, .guavajam-abstract mark').count() > 0,
        'document text hits explain themselves in their visible title or abstract');
      assert.equal(await row.locator('.guavajam-search-excerpt, .guavajam-meta').count(), 0);
      continue;
    }
    const evidence = row.locator('.guavajam-search-excerpt');
    assert.equal(await evidence.count(), 1, 'each text result explains its exact winning record');
    assert.match(await evidence.locator('.guavajam-excerpt-label .guavajam-link-label').textContent(),
      /^(Title|Author|Description|Tag or subject|Publication metadata|Document text|Passage|Version name|Commit message) match$/);
    assert(await evidence.locator('.guavajam-passage-excerpt mark').count() > 0,
      'even body-only, historical and provenance-only matches show highlighted evidence');
    assert((await evidence.locator('.guavajam-passage-excerpt').textContent()).length <= 322,
      'match evidence stays bounded near the matched text');
    const destination=evidence.locator('.guavajam-excerpt-label a');
    if (await destination.count()) {
      assert.equal(await destination.locator('svg.guavajam-icon-link').count(),1);
      assert.equal(await destination.getAttribute('aria-label'),
        await evidence.locator('.guavajam-excerpt-label .guavajam-link-label').textContent());
      assert(await destination.getAttribute('href'));
    }
  }
}

export async function recordLinkAlignment(page) {
  for (const row of await page.locator('.guavajam-works:visible > li').all()) {
    assert.equal(await row.locator('h3 .guavajam-record-link').count(), 0);
    const link = row.locator('.guavajam-byline > .guavajam-record-link');
    assert.equal(await link.count(), 1, 'each work retains a leading byline history control');
    assert(await link.evaluate(n => n.parentElement.firstElementChild === n &&
      !n.previousSibling?.textContent.trim()), 'the history icon precedes date and author text');
    assert(await link.evaluate(n => {
      const date=n.parentElement.querySelector(':scope > time');
      return !date || n.nextElementSibling === date;
    }), 'the publication date precedes author text when available');
    assert(await link.evaluate(n => {
      const title=n.closest('article').querySelector('h3 .guavajam-icon-control svg').getBoundingClientRect();
      const artwork=n.querySelector('svg').getBoundingClientRect();
      return Math.abs(artwork.left + n.parentElement.scrollLeft - title.left - n.closest('article').querySelector('h3').scrollLeft) < 1;
    }), 'the leading history artwork aligns with the title edge');
  }
}

export async function listControlLayout(page) {
  await recordTitleTypography(page, {stress: true});
  await recordLinkAlignment(page);
  await iconTextAlignment(page);
  const field = page.locator('form#guavajam-search input[name=q]');
  if (await field.isVisible()) {
    const input = await field.boundingBox();
    const button = await page.locator('form#guavajam-search button[type=submit]').boundingBox();
    const fits=await page.locator('.guavajam-query-row').evaluate(row=>{
      const submit=row.querySelector('.guavajam-search-submit').getBoundingClientRect();
      return row.clientWidth + .5 >= submit.width + parseFloat(getComputedStyle(row).columnGap) +
        8*parseFloat(getComputedStyle(document.documentElement).fontSize);
    });
    if(fits) assert(Math.abs(input.y + input.height / 2 - button.y - button.height / 2) < 1 &&
      button.x > input.x + input.width, 'search input and right-hand submit share one centered row');
    else assert(button.y >= input.y + input.height, 'enlarged controls reflow instead of overlapping');
  }
  for (const pager of await page.locator('.guavajam-pagination:visible').all()) {
    assert(await pager.evaluate(n=>n.children.length===3 &&
      n.firstElementChild.getAttribute('aria-label')==='Previous page' &&
      n.lastElementChild.getAttribute('aria-label')==='Next page' &&
      /^Page \d+ of \d+$/.test(n.children[1].textContent)),
      'static and enhanced lists share Previous / Page N of M / Next');
    const centered = await pager.evaluate(n => {
      const bounds = n.getBoundingClientRect(), rows = new Map();
      for (const child of n.children) {
        const box = child.getBoundingClientRect(), key = Math.round(box.top + box.height / 2);
        const row = rows.get(key) || [];
        row.push(box); rows.set(key, row);
      }
      return [...rows.values()].every(row => Math.abs(
        Math.min(...row.map(b => b.left)) + Math.max(...row.map(b => b.right)) - bounds.left - bounds.right) < 2);
    });
    assert(centered, 'static and searched paging controls are horizontally centered');
  }
  for (const header of await page.locator('.guavajam-list-header:visible').all()) {
    const inline=await header.evaluate(n => {
      const lane=n.querySelector('.guavajam-list-count'), status=n.querySelector('#guavajam-search-status');
      const feed=n.querySelector('.guavajam-feed-link'), a=n.querySelector('h2').getBoundingClientRect();
      const b=lane.getBoundingClientRect(), css=getComputedStyle(n), countCSS=getComputedStyle(lane);
      const range=document.createRange(); range.selectNodeContents(status);
      const end=feed ? feed.getBoundingClientRect().right : b.right;
      const identity=n.querySelector('.guavajam-list-identity'), trailing=n.querySelector('.guavajam-list-status');
      if (lane.parentElement!==trailing || status.parentElement!==lane || identity.parentElement!==n || trailing.parentElement!==n) return false;
      if (getComputedStyle(trailing).display !== 'contents') {
        const lead=identity.getBoundingClientRect(), tail=trailing.getBoundingClientRect();
        return css.overflowX==='visible' && countCSS.overflowX==='visible' &&
          (tail.left >= lead.right-1 || tail.top >= lead.bottom-1) &&
          b.right <= n.getBoundingClientRect().right+1 &&
          Math.abs(end-n.getBoundingClientRect().right)<1.5 &&
          lane.scrollWidth<=lane.clientWidth+1;
      }
      return b.left >= a.right && b.top < a.bottom && a.top < b.bottom &&
        css.overflowX === 'auto' && css.whiteSpace === 'nowrap' &&
        countCSS.overflowX === 'auto' && countCSS.scrollbarWidth === 'none' &&
        countCSS.direction === 'rtl' && getComputedStyle(status).direction === 'ltr' &&
        (n.scrollWidth > n.clientWidth || Math.abs(end - n.getBoundingClientRect().right + parseFloat(css.paddingRight)) < 1.5) &&
        (lane.scrollLeft !== 0 || Math.abs(range.getBoundingClientRect().right - b.right) < 1.5);
    });
    assert(inline, 'list identity and count remain coherent, on one line or grouped reflow');
    assert(await header.evaluate(n=>{
      const heading=n.querySelector('h2'),status=n.querySelector('p');
      return heading.textContent===heading.dataset.staticHeading && /^\d+ total$/.test(status.textContent);
    }),'list identity stays stable; its status reports only the current total');

  }
  for (const control of await page.locator('.guavajam-pagination a[rel], .guavajam-pagination button').all()) {
    const previous=await control.evaluate(n=>n.parentElement.firstElementChild===n);
    assert.equal(await control.getAttribute('aria-label'), previous ? 'Previous page' : 'Next page');
    assert.equal(await control.locator('svg.guavajam-icon-'+(previous ? 'arrow-left' : 'arrow-right')+'[aria-hidden=true][focusable=false]').count(),1);
    if (await control.evaluate(n=>n.matches(':disabled,[aria-disabled=true]'))) {
      assert(await control.evaluate(n=>{
        const p=document.createElement('span');p.style.color='var(--guavajam-muted)';n.parentElement.append(p);
        const muted=getComputedStyle(p).color;p.remove();
        return getComputedStyle(n).color===muted && getComputedStyle(n).opacity==='1';
      }),'disabled paging uses readable muted ink rather than dimmed emphasis');
    }
  }
  const footer=page.locator('footer');
  if (await footer.count() && (await footer.textContent()).includes('a-guavajam-static-website-generator')) {
    const link=footer.getByRole('link',{name:'a-guavajam-static-website-generator',exact:true});
    assert.equal(await link.getAttribute('href'),'https://github.com/nashspence/guavajam');
    assert.equal(await link.locator('svg.guavajam-icon-external-link[aria-hidden=true]').count(),1);
  }
  await versionRowIdentity(page);
}

// A revision is bibliographic metadata, not a programming expression or a
// second control for the reader destination. Static and SQLite rows agree.
export async function versionRowIdentity(page) {
  const rows = await page.locator('.guavajam-editions:visible > li > article > .guavajam-meta[aria-label="Version date and source"]').all();
  for (const meta of rows) {
    const state = await meta.evaluate(n => {
      const code = n.querySelector('code'), date = n.querySelector('time');
      const heading = n.closest('article').querySelector('h3');
      const link = heading.querySelector('a');
      const css = getComputedStyle(code);
      return {revision: code.title, abbreviation: code.textContent,
        date: date.dateTime, dateText: date.textContent, href: link.href,
        headingLinks: heading.querySelectorAll('a').length, metadataLinks: n.querySelectorAll('a').length,
        infoIcons: n.querySelectorAll('.guavajam-icon-info').length,
        background: css.backgroundColor, padding: css.padding, font: css.fontFamily,
        color: css.color, metadataColor: getComputedStyle(n).color};
    });
    assert.match(state.revision, /^(?:[a-f0-9]{40}|[a-f0-9]{64})$/);
    assert.equal(state.abbreviation, state.revision.slice(0, 12));
    assert.equal(state.dateText, state.date);
    assert(new URL(state.href).pathname.endsWith('/editions/' + state.revision + '/read/index.html'));
    assert.equal(state.headingLinks, 1, 'the heading is the reader link');
    assert.equal(state.metadataLinks, 0, 'version date and source are noninteractive metadata');
    assert.equal(state.infoIcons, 0);
    // Forced colors may substitute Canvas RGB while preserving zero opacity.
    assert(state.background === 'transparent' || /^rgba\([^)]*,\s*0\)$/.test(state.background),
      'commit hashes have no inline-code wash: ' + state.background);
    assert.equal(state.padding, '0px', 'no residual badge inset');
    assert.match(state.font, /monospace/);
    assert.equal(state.color, state.metadataColor);
  }
  return rows.length;
}

export async function listHeadingOverflow(page) {
  const nativePan = async (predicate, message) => {
    for (let attempt = 0; attempt < 40; attempt++) {
      if (await predicate()) return;
      await page.waitForTimeout(50);
    }
    assert.fail(message);
  };
  const header=page.locator('.guavajam-list-header'), lane=header.locator('.guavajam-list-count');
  const status=lane.locator('#guavajam-search-status'), feed=header.locator('.guavajam-feed-link');
  const saved=await status.textContent();
  const previous=await page.evaluateHandle(() => document.activeElement);
  const geometry=()=>header.evaluate(n=>{
    const lane=n.querySelector('.guavajam-list-count'), status=lane.querySelector('p');
    const range=document.createRange(); range.selectNodeContents(status);
    const bounds=node=>{
      const r=node.getBoundingClientRect();
      return [r.x+scrollX,r.y+scrollY,r.width,r.height].map(value=>Math.round(value*10)/10);
    };
    const text=range.getBoundingClientRect(), box=lane.getBoundingClientRect();
    return {fixed:[n,...n.querySelectorAll('.guavajam-list-identity > *, .guavajam-list-status > *')].map(bounds), textLeft:text.left, textRight:text.right,
      laneLeft:box.left, laneRight:box.right, outerScroll:n.scrollLeft,
      outerOverflow:n.scrollWidth-n.clientWidth, offset:lane.scrollLeft,
      overflow:lane.scrollWidth-lane.clientWidth, scrollbar:getComputedStyle(lane).scrollbarWidth};
  });
  try {
    // Synthetic counts exercise growth independently of asynchronous search.
    await status.evaluate(n=>n.textContent='12 total');
    await lane.evaluate(n=>n.scrollLeft=0);
    const short=await geometry();
    assert.equal(short.outerOverflow,0);
    if (await lane.evaluate(n => getComputedStyle(n).overflowX === 'visible')) {
      const positions = () => header.evaluate(n => [...n.querySelectorAll('.guavajam-list-identity, .guavajam-list-status, .guavajam-search-toggle-slot, h2, .guavajam-search-progress, .guavajam-search-cancel-slot, .guavajam-feed-link')].map(node => {
        const b=node.getBoundingClientRect(); return [b.x+scrollX,b.width].map(v=>Math.round(v*10)/10);
      }));
      const fixed = await positions();
      await status.evaluate(n=>n.textContent='1234567 total');
      assert.deepEqual(await positions(),fixed,'normal count growth keeps horizontal group geometry');
      await status.evaluate(n=>n.textContent='1234567890'.repeat(32)+' total');
      const wrapped=await geometry();
      assert.equal(wrapped.outerOverflow,0); assert.equal(wrapped.overflow,0);
      assert(await lane.evaluate(n=>getComputedStyle(n).whiteSpace==='normal'));
      await page.emulateMedia({media:'print'});
      assert(await lane.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
      return;
    }
    assert(Math.abs(short.textRight-short.laneRight)<1.5,'a short count starts at the right edge of its lane');
    await status.evaluate(n=>n.textContent='1234567 total');
    const larger=await geometry();
    assert(larger.textLeft<short.textLeft && Math.abs(larger.textRight-short.textRight)<1.5,
      'additional digits grow leftwards');
    assert.deepEqual(larger.fixed,short.fixed,'count growth does not move controls or the feed');
    await status.evaluate(n=>n.textContent='1234567890'.repeat(32)+' total');
    const long=await geometry();
    assert(long.overflow>0 && long.scrollbar==='none' && long.offset===0);
    assert(Math.abs(long.textRight-long.laneRight)<1.5,'overflow starts at the right-hand end');
    assert.equal(long.outerOverflow,0,'only the count overflows at ordinary widths');
    assert.deepEqual(long.fixed,short.fixed);
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
    await lane.focus();
    await lane.press('ArrowLeft');
    await nativePan(() => lane.evaluate(n=>n.scrollLeft<0), 'native left-arrow panning reaches leading count digits');
    // Let the native key-scroll animation finish before moving to its other edge.
    await page.waitForTimeout(300);
    assert.deepEqual((await geometry()).fixed,short.fixed,'keyboard panning moves only the count text');
    await lane.evaluate(n=>n.scrollLeft=-n.scrollWidth);
    const left=await geometry();
    assert(Math.abs(left.textLeft-left.laneLeft)<1.5,'the leading digits are reachable');
    await lane.press('ArrowRight');
    await nativePan(() => lane.evaluate((n,offset)=>n.scrollLeft>offset+1,left.offset), 'native right-arrow panning reaches trailing count digits');
    await page.waitForTimeout(300);
    if(await feed.count()) {
      await page.keyboard.press('Tab');
      assert(await feed.evaluate(n=>n===document.activeElement),'RSS follows the count in the native Tab order');
    }
    assert.deepEqual((await geometry()).fixed,short.fixed,'the feed and reserved feedback slots never pan with the count');
    await status.evaluate(n=>n.textContent='12 total');
    const contracted=await geometry();
    assert.equal(contracted.offset,0,'a short count naturally returns to the right edge');
    assert(Math.abs(contracted.textRight-short.textRight)<1.5);
    assert.deepEqual(contracted.fixed,short.fixed);
    await status.evaluate(n=>n.textContent='9'.repeat(320)+' total');
    await page.emulateMedia({media:'print'});
    assert(await lane.evaluate(n=>getComputedStyle(n).overflowX==='visible' &&
      getComputedStyle(n.firstElementChild).whiteSpace==='normal' && n.scrollWidth<=n.clientWidth+1),
      'printed counts wrap rather than clip their digits');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),
      'long list counts wrap within the printed column');
  } finally {
    await page.emulateMedia({media:'screen'});
    await status.evaluate((n,text)=>n.textContent=text,saved);
    await lane.evaluate(n=>n.scrollLeft=0);
    await header.evaluate(n=>n.scrollLeft=0);
    await previous.evaluate(n=>n?.focus({preventScroll:true}));
    await previous.dispose();
  }
}

export async function fixedPageHorizontalScroll(page, {touch = false, field = page.locator('input[name=q]')} = {}) {
  const prior = await page.evaluateHandle(() => document.activeElement);
  const positions = await page.evaluate(() => ({body: document.body.getBoundingClientRect().x,
    main: document.querySelector('main').getBoundingClientRect().x, viewport: innerWidth,
    scale: visualViewport?.scale || 1}));
  const phases = await field.isVisible() ? ['opened', 'focused', 'blurred'] : ['static'];
  for (const phase of phases) {
    if (phase === 'focused') { if (touch) await field.tap(); else await field.click(); }
    if (phase === 'blurred') await field.evaluate(n => n.blur());
    // Desktop gestures target empty page margins. Touch-mode WebKit exposes
    // taps but no wheel API; it exercises the same focus/blur viewport checks.
    const gestures = touch ? [[0, 0]] : [2, positions.viewport - 2].flatMap(x => [[x, 240], [x, -240]]);
    for (const [x, delta] of gestures) {
      if (!touch) { await page.mouse.move(x, 160); await page.mouse.wheel(delta, 0); }
      const frames = await page.evaluate(() => new Promise(resolve => {
        const samples = [];
        const frame = () => {
          samples.push({scroll: scrollX, body: document.body.getBoundingClientRect().x,
            main: document.querySelector('main').getBoundingClientRect().x, scale: visualViewport?.scale || 1});
          if (samples.length === 6) resolve(samples); else requestAnimationFrame(frame);
        }; requestAnimationFrame(frame);
      }));
      for (const sample of frames) {
        assert.equal(sample.scroll, 0, `no horizontal viewport movement ${phase}`);
        assert.equal(sample.scale, positions.scale, `focus and blur preserve the visual viewport scale ${phase}`);
        assert(Math.abs(sample.body - positions.body) < .5 && Math.abs(sample.main - positions.main) < .5,
          `empty-page horizontal wheel gestures keep the whole column fixed ${phase}`);
      }
    }
  }
  // iOS focus zoom uses the visual viewport, not document scrollWidth.
  // Keep editable text at its non-magnifying size without disabling user zoom.
  const editable = 'input:not([type=hidden], [type=checkbox], [type=radio]), select, textarea, [contenteditable=true]';
  const small = await page.locator(editable).evaluateAll(nodes => nodes
    .filter(n => n.getClientRects().length && getComputedStyle(n).visibility !== 'hidden')
    .filter(n => parseFloat(getComputedStyle(n).fontSize) < 16)
    .map(n => ({tag: n.tagName, name: n.getAttribute('name'), size: getComputedStyle(n).fontSize})));
  assert.deepEqual(small, [], 'every rendered editable control avoids Safari small-text focus zoom');
  const viewport = await page.locator('meta[name=viewport]').getAttribute('content');
  assert(!/user-scalable\s*=\s*no|maximum-scale\s*=/.test(viewport), 'manual pinch zoom stays available');
  if (prior) await prior.evaluate(n => n.focus());
}

export async function searchHighlightContrast(page) {
  const original = await page.evaluate(() => matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  for (const colorScheme of ['light', 'dark']) {
    await page.emulateMedia({colorScheme});
    const ratios = await page.locator('#guavajam-search-results mark').first().evaluate(n => {
      const luminance = rgb => {
        const values = rgb.match(/[\d.]+/g).slice(0,3).map(Number).map(value => {
          const c = value / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
        }); return values[0]*.2126 + values[1]*.7152 + values[2]*.0722;
      };
      const contrast = (a,b) => (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
      const style = getComputedStyle(n), paper = getComputedStyle(document.body).backgroundColor;
      return {text: contrast(luminance(style.color),luminance(style.backgroundColor)),
        cue: contrast(luminance(style.backgroundColor),luminance(paper))};
    });
    assert(ratios.text >= 4.5, `${colorScheme}: all marked text meets 4.5:1 text contrast`);
    assert(ratios.cue >= 3, `${colorScheme}: the match cue is distinct from the reading paper`);
  }
  await page.emulateMedia({colorScheme: original});
}

export async function linkPalette(page) {
  const original = await page.evaluate(() => ({style: document.documentElement.getAttribute('style'),
    x: scrollX, y: scrollY, scheme: matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'}));
  await page.evaluate(() => {
    const link = document.createElement('a');link.href = '#link-color-contract';link.id = 'link-color-contract';
    link.textContent = 'Readable link';document.body.append(link);
  });
  const probe = page.locator('#link-color-contract');
  try {
    const native = await page.evaluate(() => getComputedStyle(document.documentElement)
      .getPropertyValue('--guavajam-accent-source').trim() !== '');
    for (const colorScheme of ['light', 'dark']) {
      await page.emulateMedia({colorScheme});
      for (const accent of native ? [null, '#000', '#fff', '#ff0', '#0f0', '#f00', '#00f', '#f0f'] : [null]) {
        await page.evaluate(accent => {
          if (accent) document.documentElement.style.setProperty('--guavajam-accent-source', accent);
          else document.documentElement.style.removeProperty('--guavajam-accent-source');
        }, accent);
        await page.mouse.move(0, 0);
        const state = () => probe.evaluate(n => {
          // Canvas resolves CSS system/relative colors to display RGB too.
          const canvas = document.createElement('canvas');canvas.width = canvas.height = 1;
          const ctx = canvas.getContext('2d', {willReadFrequently: true});
          const luminance = color => {
            ctx.clearRect(0,0,1,1);ctx.fillStyle = color;ctx.fillRect(0,0,1,1);
            const rgb = [...ctx.getImageData(0,0,1,1).data].slice(0,3).map(v => {
              const c = v / 255;return c <= .04045 ? c / 12.92 : ((c+.055)/1.055)**2.4;
            });return rgb[0]*.2126 + rgb[1]*.7152 + rgb[2]*.0722;
          };
          const style = getComputedStyle(n), fg = luminance(style.color), bg = luminance(getComputedStyle(document.body).backgroundColor);
          return {color: style.color, luminance: fg, contrast: (Math.max(fg,bg)+.05)/(Math.min(fg,bg)+.05),
            weight: Number(style.fontWeight), decoration: style.textDecorationLine,
            background: style.backgroundColor, shadow: style.boxShadow};
        });
        const before = await state();await probe.hover();const after = await state();
        assert(before.weight >= 600 && before.decoration === 'none', 'weight identifies links without underlines');
        assert(before.contrast >= 4.5 && after.contrast >= 4.5,
          `${colorScheme}/${accent || 'browser'}: readable emphasis before/after hover: ${JSON.stringify({before,after})}`);
        assert(after.luminance >= before.luminance - .001, 'hover only brightens foreground ink');
        assert.equal(after.background, before.background);assert.equal(after.shadow, before.shadow);
      }
    }
  } finally {
    await probe.evaluate(n => n.remove());
    await page.evaluate(original => {
      if (original.style === null) document.documentElement.removeAttribute('style');
      else document.documentElement.setAttribute('style',original.style);
      scrollTo(original.x,original.y);
    }, original);
    await page.emulateMedia({colorScheme: original.scheme});
  }
}

export async function sqliteDownload(page, scope) {
  const link=page.locator('#guavajam-search-download');
  await link.waitFor({state:'visible'});
  assert.equal(await link.getAttribute('type'),'application/vnd.sqlite3');
  assert.notEqual(await link.getAttribute('download'),null);
  assert.equal(await link.locator('svg.guavajam-icon-file-down').count(),1);
  const href=new URL(await link.getAttribute('href'),page.url()).href;
  assert(href.endsWith('.sqlite'),'The native link uses the raw SQLite artifact');
  const response=await page.request.get(href);assert.equal(response.status(),200);
  assert.match(response.headers()['content-type'],/^application\/vnd\.sqlite3(?:;|$)/);
  const expected=await response.body(),before=page.url(),waiting=page.waitForEvent('download');
  await link.focus();await link.press('Enter');const saved=await waiting;
  assert.equal(await saved.failure(),null);assert.equal(page.url(),before);
  const file=await saved.path(),bytes=await fs.readFile(file);assert.deepEqual(bytes,expected);
  assert.equal(bytes.subarray(0,16).toString(),'SQLite format 3\0');
  const database=new DatabaseSync(file,{readOnly:true});
  try {
    assert.equal(database.prepare('PRAGMA integrity_check').get().integrity_check,'ok');
    assert.deepEqual(database.prepare('PRAGMA foreign_key_check').all(),[]);
    assert.equal(database.prepare("SELECT value FROM metadata WHERE key='scope'").get().value,scope);
    assert.equal(database.prepare("SELECT value FROM metadata WHERE key='schema'").get().value,'guavajam.search.v1');
  } finally {database.close();}
  return {href,bytes:bytes.length};
}

// The native fragment sets the sequential focus starting point. Making the
// entire main landmark focusable can reset Safari's saved reading position.
export async function skipLinkBypass(page) {
  const main = page.locator('main'), skip = page.locator('.guavajam-skip');
  assert.equal(await main.count(), 1);
  assert.equal(await main.getAttribute('tabindex'), null);
  const fragment = '#' + await main.getAttribute('id');
  assert.equal(await skip.getAttribute('href'), fragment);
  await page.keyboard.press('Tab');
  assert(await skip.evaluate(n => n === document.activeElement), 'skip link is the first keyboard target');
  await page.keyboard.press('Enter');
  assert.equal(new URL(page.url()).hash, fragment, 'native fragment navigates to the main landmark');
  assert(await main.evaluate(n => {
    const r = n.getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0;
  }), 'main content is visible after the bypass');
  await page.keyboard.press('Tab');
  assert(await main.evaluate(n => n.contains(document.activeElement) && n !== document.activeElement),
    'the next Tab continues inside main rather than through preceding navigation');
}
